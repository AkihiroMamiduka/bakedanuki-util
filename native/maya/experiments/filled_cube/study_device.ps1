param(
    [Parameter(Mandatory=$true)][ValidateSet('OpenGL','DirectX11')][string]$Device,
    [Parameter(Mandatory=$true)][string]$Cases,
    [Parameter(Mandatory=$true)][string]$OutputDirectory,
    [string]$Phase,
    [string[]]$Only,
    [string]$Pass,
    [string]$MayaVersion,
    [int]$Trials,
    [int]$Frames,
    [int]$TimeoutSeconds,
    [switch]$PlanOnly
)
$ErrorActionPreference = 'Stop'
$study = Join-Path $PSScriptRoot 'study_normal.ps1'
$output = [IO.Path]::GetFullPath($OutputDirectory)
$arguments = @{} + $PSBoundParameters
$arguments.Remove('Device')

# OpenGL は既存の Maya プロファイルで起動し、実際に選ばれた API をログで検証する。
$setting = 'Env:MAYA_VP2_DEVICE_OVERRIDE'
$hadSetting = Test-Path -LiteralPath $setting
$previous = $env:MAYA_VP2_DEVICE_OVERRIDE
try {
    if ($Device -eq 'DirectX11') {
        $env:MAYA_VP2_DEVICE_OVERRIDE = 'VirtualDeviceDx11'
    } elseif ($hadSetting) {
        Remove-Item -LiteralPath $setting
    }
    & $study @arguments
    $studyExit = $LASTEXITCODE
} finally {
    if ($hadSetting) {
        $env:MAYA_VP2_DEVICE_OVERRIDE = $previous
    } elseif (Test-Path -LiteralPath $setting) {
        Remove-Item -LiteralPath $setting
    }
}

$report = [ordered]@{
    device = $Device
    environment_override = if ($Device -eq 'DirectX11') { 'VirtualDeviceDx11' } else { $null }
    plan_only = [bool]$PlanOnly
    study_exit = $studyExit
    runs = @()
}
if (-not $PlanOnly) {
    $expected = if ($Device -eq 'DirectX11') { '^\s*API\s*:\s*DirectX\s*V?\.?\s*11\b' } else { '^\s*API\s*:\s*OpenGL\b' }
    $plan = Get-Content -LiteralPath (Join-Path $output 'plan.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    foreach ($run in $plan.runs) {
        $log = Join-Path $run.directory 'maya.log'
        $lines = @(if (Test-Path -LiteralPath $log) {
            (Select-String -LiteralPath $log -Pattern '^\s*(API|Adapter|Driver)\s*:').Line
        })
        $apis = @($lines -match '^\s*API\s*:')
        $report.runs += [ordered]@{
            run = $run.label
            verified = ($apis.Count -gt 0 -and @($apis -notmatch $expected).Count -eq 0)
            gpu_log = $lines
        }
    }
}
$record = Join-Path $output 'vp2_device.json'
[IO.File]::WriteAllText($record, ($report | ConvertTo-Json -Depth 5), [Text.UTF8Encoding]::new($false))
if ($report.runs | Where-Object { -not $_.verified }) {
    Write-Warning "The Maya renderer log did not confirm $Device for every requested run. See $record"
    exit 1
}
exit $studyExit
