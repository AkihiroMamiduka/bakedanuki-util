param([Parameter(Mandatory=$true)][string[]]$RunDirectory)
$ErrorActionPreference = 'Stop'
$repo = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$build = Join-Path $repo 'build'

if (-not ('CubeStudy.FaultProcess' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

namespace CubeStudy {
    public static class FaultProcess {
        [DllImport("kernel32.dll", SetLastError=true)]
        private static extern SafeProcessHandle OpenProcess(uint access, bool inherit, int id);
        [DllImport("kernel32.dll", SetLastError=true)]
        private static extern bool GetProcessTimes(SafeProcessHandle handle, out long created, out long ended, out long kernel, out long user);
        [DllImport("kernel32.dll", SetLastError=true)]
        private static extern bool TerminateProcess(SafeProcessHandle handle, uint exitCode);

        public static void CloseRecorded(int id, long expectedCreation) {
            using (var handle = OpenProcess(0x1001, false, id)) {
                if (handle.IsInvalid) throw new Win32Exception(Marshal.GetLastWin32Error());
                long created, ended, kernel, user;
                if (!GetProcessTimes(handle, out created, out ended, out kernel, out user))
                    throw new Win32Exception(Marshal.GetLastWin32Error());
                if (created != expectedCreation) throw new InvalidOperationException("Process creation time differs.");
                if (!TerminateProcess(handle, 1)) throw new Win32Exception(Marshal.GetLastWin32Error());
            }
        }
    }
}
'@
}

foreach ($directory in $RunDirectory) {
    $run = [IO.Path]::GetFullPath($directory).TrimEnd('\')
    if (-not $run.StartsWith($build+'\', [StringComparison]::OrdinalIgnoreCase)) {
        throw "Expected a run directory inside $build."
    }
    for ($parent = [IO.DirectoryInfo]$run; $parent.FullName -ne $repo; $parent = $parent.Parent) {
        if ($parent.Exists -and ($parent.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Refusing a run reached through a reparse point: $($parent.FullName)"
        }
    }
    $recordPath = Join-Path $run 'process.json'
    if (-not (Test-Path -LiteralPath $recordPath -PathType Leaf)) { continue }
    $record = Get-Content -Raw -Encoding UTF8 -LiteralPath $recordPath | ConvertFrom-Json
    $processId = [int]$record.pid
    if ($processId -le 0) { throw "Invalid PID in $recordPath" }
    $filter = "ProcessId = $processId"
    $live = Get-CimInstance Win32_Process -Filter $filter
    if (-not $live) { continue }
    $started = ([datetimeoffset]$record.started_utc).UtcDateTime
    $exe = [IO.Path]::GetFullPath($record.executable)
    $mel = Join-Path $run 'launch.mel'
    $log = Join-Path $run 'maya.log'
    $exePattern = [regex]::Escape($exe)
    $argsPattern = '^(?:"'+$exePattern+'"|'+$exePattern+')\s+-noAutoloadPlugins\s+-script\s+"'+
        [regex]::Escape($mel)+'"\s+-log\s+"'+[regex]::Escape($log)+'"\s*$'
    # Win32_Process の CreationDate は WMI の精度、process.json は FILETIME の精度で記録される。
    $sameStart = [Math]::Abs(($live.CreationDate.ToUniversalTime() - $started).Ticks) -lt 10000
    if ($live.Name -ne 'maya.exe' -or $exe -notmatch '^C:\\Program Files\\Autodesk\\Maya202[5-7]\\bin\\maya\.exe$' -or
        $live.ExecutablePath -ne $exe -or -not $sameStart -or $live.CommandLine -notmatch $argsPattern) {
        throw "Process identity or launch arguments differ from $recordPath. No termination requested."
    }
    $fatal = $false
    foreach ($path in (Join-Path $run 'python_stacks.log'), $log) {
        if ((Test-Path -LiteralPath $path -PathType Leaf) -and
            (Select-String -LiteralPath $path -Pattern 'Fatal Python error:|Windows fatal exception:|Fatal Error\. Attempting to save' -Quiet)) {
            $fatal = $true
            break
        }
    }
    if (-not $fatal) { throw "No native fatal error recorded in $run." }

    # PID の再利用を避けるため、起動時刻が一致するプロセスのハンドルを終了要求の間だけ保持する。
    try {
        [CubeStudy.FaultProcess]::CloseRecorded($processId, $started.ToFileTimeUtc())
    } catch {
        # ログの照合後、ハンドルを取得する前に対象が消える場合もある。
        $current = Get-CimInstance Win32_Process -Filter $filter
        if ($current -and $current.CreationDate -eq $live.CreationDate) { throw }
    }
    $deadline = [datetime]::UtcNow.AddSeconds(15)
    do {
        $remaining = Get-CimInstance Win32_Process -Filter $filter
        if (-not $remaining -or $remaining.CreationDate -ne $live.CreationDate) { break }
        if ([datetime]::UtcNow -ge $deadline) {
            throw "Recorded Maya PID $processId is still present after cleanup of $run."
        }
        Start-Sleep -Milliseconds 250
    } while ($true)
}
