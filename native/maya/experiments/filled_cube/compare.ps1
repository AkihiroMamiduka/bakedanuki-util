param(
    [Parameter(Mandatory=$true)][ValidateSet('Fixed','Matrix','Wire','FinalGate')][string]$Phase,
    [Parameter(Mandatory=$true)][string]$PluginPath,
    [Parameter(Mandatory=$true)][string]$OutputDirectory,
    [ValidateSet('Geometry','SubScene','Draw')][string[]]$Backend,
    [ValidateSet('Fixed','Deformable')][string]$WireFamily='Fixed',
    [ValidateSet('Faces','Retain','Replace')][string[]]$WireVariant=@('Faces','Retain'),
    [ValidateSet('Both','Forward','Reverse')][string]$Pass='Both',
    [ValidateSet('2025','2026','2027')][string]$MayaVersion='2025',
    [int[]]$Counts,
    [ValidateRange(6,720)][int]$Frames=72,
    [ValidateRange(1,20)][int]$Trials=5,
    [ValidateRange(60,86400)][int]$TimeoutSeconds=1800,
    [switch]$ProductMatrix=$true,
    [switch]$ProductWireEdges,
    [switch]$PlanOnly
)
$ErrorActionPreference='Stop'
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$output=[IO.Path]::GetFullPath($OutputDirectory)
if (-not $output.StartsWith($repo+'\',[StringComparison]::OrdinalIgnoreCase)) {
    throw 'OutputDirectory must be inside the repository.'
}
if (Test-Path -LiteralPath $output) {throw 'Choose a new OutputDirectory to preserve previous runs.'}
$plugin=(Resolve-Path -LiteralPath $PluginPath).Path
if ([IO.Path]::GetExtension($plugin) -ne '.mll') {throw 'PluginPath must be a Maya plug-in DLL.'}
$launcher=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../fixed_cube/launch.ps1')).Path
$probe=Join-Path $PSScriptRoot 'probe.py'
$fixedType='bdCtrlShpF_Cube'
$deformType='bdCtrlShpF_DeformableCube'
if (-not $Counts) {
    $Counts=if ($Phase -eq 'Fixed') {1,1000} elseif ($Phase -eq 'FinalGate') {1} else {1000}
}
if (($Counts | Where-Object {$_ -lt 1}) -or (@($Counts | Select-Object -Unique).Count -ne $Counts.Count)) {
    throw 'Counts must be distinct positive integers.'
}
$selectedMethods=@(if ($Phase -eq 'FinalGate') {'Product'} elseif ($Backend) {$Backend} elseif ($Phase -eq 'Fixed') {'Geometry','SubScene','Draw'} elseif ($Phase -eq 'Matrix') {'Geometry','SubScene'} elseif ($WireFamily -eq 'Fixed') {'Geometry'} else {'SubScene'})
if (@($selectedMethods | Select-Object -Unique).Count -ne $selectedMethods.Count -or @($WireVariant | Select-Object -Unique).Count -ne $WireVariant.Count) {
    throw 'Specify each backend and wire variant only once.'
}
if ($Phase -eq 'Wire' -and $WireVariant -contains 'Replace' -and ($selectedMethods | Where-Object {$_ -ne 'SubScene'})) {
    throw 'Replace is a SubScene-only item study.'
}
$inputs=Join-Path $output 'inputs'
[void][IO.Directory]::CreateDirectory($inputs)
$encoding=[Text.UTF8Encoding]::new($false)
function Save-Json($path,$value) {
    [IO.File]::WriteAllText($path,($value | ConvertTo-Json -Depth 12),$encoding)
}
function Hash-File($path) {return (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()}
$hashes=[ordered]@{
    plugin=Hash-File $plugin
    probe=Hash-File $probe
    launcher=Hash-File $launcher
    base=Hash-File (Join-Path $PSScriptRoot '../fixed_cube/benchmark.py')
    cache_probe=Hash-File (Join-Path $PSScriptRoot '../fixed_cube/cached_playback_probe.py')
    compare=Hash-File $PSCommandPath
}
$variants=@(if ($Phase -eq 'Wire') {$WireVariant} else {'Faces'})
$passes=@(if ($Phase -eq 'FinalGate' -or $Pass -eq 'Forward') {'Forward'} elseif ($Pass -eq 'Reverse') {'Reverse'} else {'Forward','Reverse'})
$plan=@()
foreach ($order in $passes) {
    $reverse=$order -eq 'Reverse'
    $methods=@($selectedMethods)
    $styles=@($variants)
    $sizes=@($Counts)
    if ($reverse) {[array]::Reverse($methods); [array]::Reverse($styles); [array]::Reverse($sizes)}
    foreach ($method in $methods) {
        foreach ($style in $styles) {
            $families=@($fixedType,$deformType)
            if ($Phase -eq 'Matrix' -or ($Phase -eq 'Wire' -and $WireFamily -eq 'Deformable')) {
                $families=@($deformType)
            } elseif ($Phase -eq 'Wire') {
                $families=@($fixedType)
            } elseif ($reverse) {
                [array]::Reverse($families)
            }
            $views=@('ShadedFresh','Wireframe','ShadedAfterWire')
            if ($reverse) {[array]::Reverse($views)}
            $metadata=[ordered]@{
                phase=if ($Phase -eq 'FinalGate') {'Product'} else {$Phase}
                backend=$method; types=$families; reverse=$reverse
                matrix=($Phase -eq 'Matrix' -or ($Phase -eq 'Wire' -and $WireFamily -eq 'Deformable') -or ($Phase -eq 'FinalGate' -and $ProductMatrix))
                edges=($style -ne 'Faces' -or ($Phase -eq 'FinalGate' -and $ProductWireEdges))
                replace_item=($style -eq 'Replace'); appearance='smoothShaded'
                gate=($Phase -eq 'FinalGate'); timing=($Phase -ne 'FinalGate')
            }
            if ($Phase -eq 'Wire') {$metadata.wire_views=$views}
            $label=('{0:D2}_{1}_{2}_{3}' -f ($plan.Count+1),$method,$style,$order).ToLowerInvariant()
            $inputFile=Join-Path $inputs ($label+'.json')
            Save-Json $inputFile $metadata
            $plan+=([ordered]@{
                label=$label; mode=if ($method -eq 'Product') {'geometry'} else {$method.ToLowerInvariant()}
                counts=$sizes; metadata=$inputFile; metadata_sha256=Hash-File $inputFile
                directory=Join-Path $output $label
            })
        }
    }
}
$manifest=[ordered]@{
    phase=$Phase; plugin=$plugin; maya_version=$MayaVersion; frames=$Frames; trials=$Trials
    timeout_seconds_per_process=$TimeoutSeconds; inputs_sha256=$hashes; runs=$plan
}
Save-Json (Join-Path $output 'plan.json') $manifest
if ($PlanOnly) {Write-Host ('Prepared '+$plan.Count+' independent launches in '+$output); exit 0}
$observations=@()
foreach ($run in $plan) {
    if ((Hash-File $plugin) -ne $hashes.plugin -or (Hash-File $probe) -ne $hashes.probe -or
        (Hash-File $launcher) -ne $hashes.launcher -or (Hash-File $run.metadata) -ne $run.metadata_sha256 -or
        (Hash-File (Join-Path $PSScriptRoot '../fixed_cube/benchmark.py')) -ne $hashes.base -or
        (Hash-File (Join-Path $PSScriptRoot '../fixed_cube/cached_playback_probe.py')) -ne $hashes.cache_probe) {
        throw 'A benchmark input changed after planning. Start a new comparison.'
    }
    Write-Host ('Starting '+$run.label)
    & $launcher -Mode $run.mode -MayaVersion $MayaVersion -PluginPath $plugin -BenchmarkScript $probe -RunMetadataPath $run.metadata -OutputDirectory $run.directory -Counts $run.counts -Frames $Frames -Trials $Trials -ForceSelfExit -TimeoutSeconds $TimeoutSeconds
    $code=$LASTEXITCODE
    $observations+=([ordered]@{run=$run.label; exit_code=$code})
    Save-Json (Join-Path $output 'completed.json') @{runs=$observations}
}
if ($observations | Where-Object {$_.exit_code -ne 0}) {exit 1}
exit 0
