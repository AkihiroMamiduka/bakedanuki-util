param(
    [Parameter(Mandatory=$true)][string]$PluginPath,
    [Parameter(Mandatory=$true)][string]$OutputDirectory,
    [ValidateSet('Geometry','SubScene','Draw')][string]$Backend='Geometry',
    [ValidateSet('Gate','PanelGate','Fixed','Matrix','Edges','Product','ProductMatrix','SimpleGate','SimpleComparison','Visibility','Mixed')][string]$Phase='Gate',
    [ValidateSet('2025','2026','2027')][string]$MayaVersion='2025',
    [int[]]$Counts=@(1,1000),
    [ValidateRange(6,720)][int]$Frames=72,
    [ValidateRange(1,20)][int]$Trials=5,
    [switch]$Matrix,
    [switch]$WireEdges,
    [switch]$ReplaceItem,
    [switch]$WireHistory,
    [switch]$Reverse
)
$ErrorActionPreference='Stop'
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$output=[IO.Path]::GetFullPath($OutputDirectory)
if (-not $output.StartsWith($repo+'\',[StringComparison]::OrdinalIgnoreCase)) {
    throw 'The results must be stored inside this checkout.'
}
$metadataPath=$output+'.json'
if ((Test-Path -LiteralPath $metadataPath) -or (Test-Path -LiteralPath $output)) {
    throw 'Choose a new output directory to preserve previous observations.'
}
$simple=$Phase -in @('SimpleGate','SimpleComparison')
$isProduct=$simple -or $Phase -in @('Product','ProductMatrix')
$matrixEnabled=$simple -or $Phase -eq 'Matrix' -or $Matrix -or ($isProduct -and -not $PSBoundParameters.ContainsKey('Matrix'))
$benchmarkScript=Join-Path $PSScriptRoot 'probe.py'
if ($Phase -eq 'Visibility') {
    if (-not $PSBoundParameters.ContainsKey('Counts')) {$Counts=@(1000)}
    if (-not $PSBoundParameters.ContainsKey('Trials')) {$Trials=6}
}
$types=@('bdCtrlShpF_Cube','bdCtrlShpF_DeformableCube')
if ($Phase -in @('Matrix','ProductMatrix')) {$types=@('bdCtrlShpF_DeformableCube')}
if ($simple) {
    $types=@('bdCtrlShpF_Cube','bdCtrlShpF_SimpleCube','bdCtrlShpF_DeformableCube','bdCtrlShpF_DeformableSimpleCube')
    if (-not $PSBoundParameters.ContainsKey('Counts')) {$Counts=@(1000)}
}
if ($Phase -eq 'Mixed') {
    if (-not $PSBoundParameters.ContainsKey('Backend')) {$Backend='SubScene'}
    if (-not $PSBoundParameters.ContainsKey('Counts')) {$Counts=@(1000)}
    if (-not $PSBoundParameters.ContainsKey('Frames')) {$Frames=36}
    if (-not $PSBoundParameters.ContainsKey('Trials')) {$Trials=3}
    if ($Backend -ne 'SubScene' -or $Matrix -or $ReplaceItem -or $WireHistory -or $Reverse) {
        throw 'Mixed compares SubScene faces and retained wire edges. Select the latter with -WireEdges.'
    }
    if ($Counts.Length -ne 1 -or $Counts[0] -lt 1 -or $Frames % 2 -ne 0) {
        throw 'Mixed uses one positive shape count and an even frame count divided equally between the two draw orders.'
    }
    $types=@('bdCtrlShpF_Cube')
    $benchmarkScript=Join-Path $PSScriptRoot 'mixed_probe.py'
}
if ($Reverse) {[array]::Reverse($types); [array]::Reverse($Counts)}
$meta=[ordered]@{
    backend=if ($isProduct) {'Product'} else {$Backend}
    phase=if ($isProduct) {'Product'} else {$Phase}
    types=$types
    matrix=[bool]$matrixEnabled
    edges=[bool]$WireEdges
    replace_item=[bool]$ReplaceItem
    wire_history=[bool]$WireHistory
    reverse=[bool]$Reverse
    appearance=if ($Phase -eq 'Edges') {'wireframe'} else {'smoothShaded'}
    gate=$Phase -in @('Gate','PanelGate','Product','SimpleGate')
    timing=$Phase -in @('Fixed','Matrix','Edges','ProductMatrix','SimpleComparison')
    simple_comparison=$Phase -eq 'SimpleComparison'
}
if ($Phase -eq 'Mixed') {
    $meta.appearance='mixed'
    $meta.variant=if ($WireEdges) {'Retain'} else {'Faces'}
}
[void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($metadataPath))
[IO.File]::WriteAllText($metadataPath,($meta|ConvertTo-Json -Depth 4),[Text.UTF8Encoding]::new($false))
& (Join-Path $PSScriptRoot '../fixed_cube/launch.ps1') -Mode $Backend.ToLowerInvariant() -MayaVersion $MayaVersion -OutputDirectory $output -PluginPath $PluginPath -Counts $Counts -Frames $Frames -Trials $Trials -BenchmarkScript $benchmarkScript -RunMetadataPath $metadataPath -ForceSelfExit -TimeoutSeconds 3600
exit $LASTEXITCODE
