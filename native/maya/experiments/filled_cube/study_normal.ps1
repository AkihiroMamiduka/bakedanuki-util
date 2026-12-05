param(
    [Parameter(Mandatory=$true)][string]$Cases,
    [Parameter(Mandatory=$true)][string]$OutputDirectory,
    [ValidateSet('Timing','Visibility','SameScene','Refresh')][string]$Phase='Timing',
    [string[]]$Only,
    [ValidateSet('Both','Forward','Reverse')][string]$Pass='Both',
    [ValidateSet('2025','2026','2027')][string]$MayaVersion='2025',
    [ValidateRange(1,2147483647)][int]$Count=1000,
    [ValidateRange(1,100)][int]$Trials=5,
    [ValidateRange(6,720)][int]$Frames=72,
    [ValidateRange(60,3600)][int]$TimeoutSeconds=180,
    [switch]$PlanOnly
)
$ErrorActionPreference='Stop'
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$output=[IO.Path]::GetFullPath($OutputDirectory)
if (-not $output.StartsWith($repo+'\',[StringComparison]::OrdinalIgnoreCase) -or (Test-Path -LiteralPath $output)) {
    throw 'Choose a new output directory inside this repository.'
}
$definition=(Resolve-Path -LiteralPath $Cases).Path
$values=@(Get-Content -Raw -Encoding UTF8 -LiteralPath $definition | ConvertFrom-Json)
$names=@($values | ForEach-Object name)
if ($names.Count -ne @($names | Select-Object -Unique).Count -or ($Only | Where-Object {$_ -notin $names})) {
    throw 'Case names must be unique and the requested cases must exist.'
}
$selected=@($values | Where-Object {-not $Only -or $_.name -in $Only})
if (-not $selected.Count) {throw 'No comparison cases selected.'}
$launcher=(Resolve-Path (Join-Path $PSScriptRoot '../fixed_cube/launch.ps1')).Path
$probe=(Resolve-Path (Join-Path $PSScriptRoot 'probe.py')).Path
function Hash-File($path) {return (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()}
function Save-Json($path,$value) {
    [IO.File]::WriteAllText($path,($value | ConvertTo-Json -Depth 12),[Text.UTF8Encoding]::new($false))
}
function Read-Report($path) {
    if (Test-Path -LiteralPath $path) {return Get-Content -LiteralPath $path -Raw -Encoding UTF8 | ConvertFrom-Json}
}
$faultCleanup=Join-Path $PSScriptRoot 'close_study_fault.ps1'
$sources=@($launcher,$probe,$faultCleanup,(Join-Path $PSScriptRoot '../fixed_cube/benchmark.py'),(Join-Path $PSScriptRoot '../fixed_cube/cached_playback_probe.py'),$definition,$PSCommandPath)
if ($Phase -eq 'Refresh') {$sources+=Join-Path $PSScriptRoot 'normal_refresh.py'}
if ($selected | Where-Object {$_.inspect_reveal_frames}) {$sources+=Join-Path $PSScriptRoot 'reveal_frames.py'}
if ($selected | Where-Object {$_.inspect_presented_pixels}) {$sources+=Join-Path $PSScriptRoot 'presented.py'}
$hashes=[ordered]@{}
foreach ($source in $sources) {$hashes[$source]=Hash-File $source}
$casesByName=@{}
foreach ($case in $selected) {
    if ($case.PSObject.Properties['inspect_presented_pixels'] -and $case.inspect_presented_pixels -isnot [bool]) {
        throw 'inspect_presented_pixels must be a JSON boolean.'
    }
    if ($case.inspect_presented_pixels -and ($Phase -ne 'SameScene' -or $case.inspect_reveal_frames -isnot [bool] -or -not $case.inspect_reveal_frames)) {
        throw 'Presented pixel inspection requires SameScene and inspect_reveal_frames.'
    }
    if ($case.name -notmatch '^[a-zA-Z0-9_][a-zA-Z0-9_-]*$' -or $case.node_type -notmatch '^\w+$' -or
        $case.backend -notin @('Native','Geometry','SubScene','Draw') -or
        $case.appearance -notin @('line','fill','axes')) {throw 'Invalid shape or backend in case manifest.'}
    $plugin=$null
    if ($case.backend -eq 'Native') {
        if ($case.plugin -or $case.node_type -notin @('nurbsCurve','locator')) {throw 'Native controls are a built-in cube curve or locator.'}
    } else {
        $plugin=(Resolve-Path -LiteralPath $case.plugin).Path
        if ([IO.Path]::GetExtension($plugin) -ne '.mll') {throw 'Expected a Maya plug-in DLL.'}
        $hashes[$plugin]=Hash-File $plugin
    }
    if ($case.line_reference -and $case.line_reference -notin @('Line','Triangles','Cull')) {throw 'Invalid LineReference mode.'}
    if ($case.cadence -and ($Phase -ne 'SameScene' -or $case.cadence -notin @('rapid','idle','orbit'))) {
        throw 'Visibility cadence cases require SameScene and a supported cadence.'
    }
    $casesByName[$case.name]=@{spec=$case;dll=$plugin}
}
$inputs=Join-Path $output 'inputs'
[void][IO.Directory]::CreateDirectory($inputs)
$plan=@()
$passes=@(if ($Pass -eq 'Both') {'Forward','Reverse'} else {$Pass})
foreach ($passName in $passes) {
    $reverse=$passName -eq 'Reverse'
    $ordered=@($selected)
    if ($reverse) {[array]::Reverse($ordered)}
    foreach ($case in $ordered) {
        $name=('{0:D2}_{1}_{2}' -f ($plan.Count+1),$case.name,$passName.ToLowerInvariant())
        $metadata=[ordered]@{phase=$Phase;backend=$case.backend;types=@($case.node_type);matrix=$false;edges=$false
            appearance='smoothShaded';gate=$false;timing=($Phase -eq 'Timing');reverse=$reverse;normal_case=$case}
        $inputFile=Join-Path $inputs ($name+'.json')
        Save-Json $inputFile $metadata
        $plan+=([ordered]@{label=$name;case_name=$case.name;node_type=$case.node_type;pass=$passName
            mode=if ($case.backend -eq 'Native') {'curve'} else {$case.backend.ToLowerInvariant()}
            plugin=$casesByName[$case.name].dll;metadata=$inputFile;metadata_sha256=Hash-File $inputFile
            directory=Join-Path $output $name})
    }
}
Save-Json (Join-Path $output 'plan.json') @{phase=$Phase;counts=@($Count);frames=$Frames;trials=$Trials;maya=$MayaVersion;timeout=$TimeoutSeconds;hashes=$hashes;runs=$plan}
if ($PlanOnly) {Write-Host ('Prepared '+$plan.Count+' independent launches.');exit 0}
$observations=@()
foreach ($run in $plan) {
    foreach ($file in $hashes.Keys) {if ((Hash-File $file) -ne $hashes[$file]) {throw ('Input changed: '+$file)}}
    if ((Hash-File $run.metadata) -ne $run.metadata_sha256) {throw 'Run metadata changed.'}
    $requested=@{Mode=$run.mode;MayaVersion=$MayaVersion;BenchmarkScript=$probe;RunMetadataPath=$run.metadata
        OutputDirectory=$run.directory;Counts=@($Count);Frames=$Frames;Trials=$Trials;TimeoutSeconds=$TimeoutSeconds;ForceSelfExit=$true}
    if ($run.plugin) {$requested.PluginPath=$run.plugin}
    $record=[ordered]@{run=$run.label;state='launch_requested';start_utc=[DateTime]::UtcNow.ToString('o')}
    $observations+=$record
    Save-Json (Join-Path $output 'completed.json') @{runs=$observations}
    try {& $launcher @requested; $code=$LASTEXITCODE} catch {$code=1;$record.launch_error=$_.Exception.Message}
    $process=Read-Report (Join-Path $run.directory 'process.json')
    $exitReport=Read-Report (Join-Path $run.directory 'process_exit.json')
    $audit=Read-Report (Join-Path $run.directory 'launcher_exit.json')
    $result=Read-Report (Join-Path $run.directory 'results.json')
    $fatal=$false
    foreach ($file in 'python_stacks.log','maya.log') {
        $path=Join-Path $run.directory $file
        if ((Test-Path -LiteralPath $path) -and (Select-String -Path $path -Pattern 'Fatal Python error:|Windows fatal exception:|Fatal Error\. Attempting to save' -Quiet)) {$fatal=$true}
    }
    $trialFile=Join-Path $run.directory 'attempts.jsonl'
    if (Test-Path -LiteralPath $trialFile) {$record.last_attempt=Get-Content -Encoding UTF8 -Tail 1 -LiteralPath $trialFile | ConvertFrom-Json}
    $record.exit_code=$code
    $record.process_exit=$exitReport
    $record.native_fault_observed=$fatal
    $record.state=if (-not $process) {'not_launched'} elseif ($fatal) {'native_fault'} elseif ($exitReport.timed_out) {'timeout'} elseif (-not $result) {'exited_without_results'} elseif ($result.status -eq 'running') {'interrupted'} elseif ($result.status -ne 'passed') {'test_failed'} elseif ($code -ne 0 -or -not $audit -or $audit.exit_code -ne 0 -or -not $exitReport -or $exitReport.actual_exit_code -ne 0) {'audit_failed'} else {'passed'}
    Save-Json (Join-Path $output 'completed.json') @{runs=$observations}
    Write-Host ($run.label+' '+$record.state)
    if ($record.state -eq 'native_fault') {
        try {
            & $faultCleanup -RunDirectory $run.directory
            $record.fault_cleanup='verified_absent'
        } catch {
            $record.fault_cleanup='failed'
            $record.fault_cleanup_error=$_.Exception.Message
        }
        Save-Json (Join-Path $output 'completed.json') @{runs=$observations}
        if ($record.fault_cleanup -eq 'failed') {break}
    }
    if ($record.state -eq 'not_launched') {break}
}
if ($observations | Where-Object {$_.state -ne 'passed'}) {exit 1}
exit 0
