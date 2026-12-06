[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Stage,
    [string]$WorkRoot = $(if ($env:RUNNER_TEMP) { $env:RUNNER_TEMP } else { $env:TEMP }),
    [int]$ReadyTimeoutSeconds = 45,
    [switch]$KeepCopy
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$source = (Resolve-Path -LiteralPath $Stage).Path
if (-not (Test-Path -LiteralPath (Join-Path $source 'Klystral.exe') -PathType Leaf)) {
    throw "Klystral launcher missing from source stage: $source"
}
$work = [IO.Path]::GetFullPath($WorkRoot).TrimEnd([IO.Path]::DirectorySeparatorChar)
New-Item -ItemType Directory -Force -Path $work | Out-Null
$testRoot = Join-Path $work ('Klystral portable relocation ' + [guid]::NewGuid().ToString('N'))
$target = Join-Path $testRoot 'App with spaces'
$profile = Join-Path $testRoot 'Profile with spaces'
$log = Join-Path $testRoot 'launch.log'
$safeRoot = [IO.Path]::GetFullPath($testRoot)
if (-not $safeRoot.StartsWith($work + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
    throw "Refusing to use relocation root outside work directory: $safeRoot"
}

function Get-LocalRuntimeHashes([string]$PackageRoot) {
    $runtimeRoot = Join-Path $PackageRoot 'runtime_local'
    if (-not (Test-Path -LiteralPath $runtimeRoot -PathType Container)) { throw 'Portable runtime_local folder is missing.' }
    $result = [ordered]@{}
    foreach ($file in @(Get-ChildItem -LiteralPath $runtimeRoot -Recurse -File)) {
        $relative = $file.FullName.Substring($runtimeRoot.Length + 1).Replace('\', '/')
        $result[$relative] = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash
    }
    return ($result | ConvertTo-Json -Compress)
}

$oldPath = $env:PATH
$oldLog = $env:VEYRA_LOG_FILE
$oldQml = $env:VEYRA_TEST_QML_CACHE_ROOT
$process = $null
$passed = $false
try {
    New-Item -ItemType Directory -Force -Path $target, $profile | Out-Null
    Get-ChildItem -LiteralPath $source -Force | Copy-Item -Destination $target -Recurse -Force
    $beforeRuntime = Get-LocalRuntimeHashes $target
    # Keep only Windows system directories on PATH. The portable package must
    # supply its own third-party DLLs; build-runner Qt/vcpkg paths cannot help.
    $env:PATH = "$env:SystemRoot\System32;$env:SystemRoot"
    $env:VEYRA_LOG_FILE = $log
    $env:VEYRA_TEST_QML_CACHE_ROOT = Join-Path $testRoot 'QML cache with spaces'
    $process = Start-Process -FilePath (Join-Path $target 'Klystral.exe') -WorkingDirectory $target `
        -ArgumentList @('--data-dir', $profile, '--exit-after', '7000') -WindowStyle Hidden -PassThru
    $deadline = (Get-Date).AddSeconds($ReadyTimeoutSeconds)
    $logText = ''
    do {
        Start-Sleep -Milliseconds 250
        $process.Refresh()
        if (Test-Path -LiteralPath $log -PathType Leaf) { $logText = Get-Content -LiteralPath $log -Raw }
        if ($logText -match 'No module named|no root object') { throw "QML startup failure: $log" }
        if ($process.HasExited -and $logText -notmatch 'stage=qml-window-ready') {
            throw "Portable launcher exited before UI readiness (exit $($process.ExitCode)); log: $log"
        }
    } while ($logText -notmatch 'stage=qml-window-ready' -and (Get-Date) -lt $deadline)
    if ($logText -notmatch 'stage=qml-window-ready') { throw "No UI-ready event within $ReadyTimeoutSeconds seconds; log: $log" }
    if (-not $process.WaitForExit(15000)) { throw "Portable launcher did not exit after the timed smoke; log: $log" }
    if ($process.ExitCode -ne 0) { throw "Portable launcher exited with code $($process.ExitCode); log: $log" }
    $afterRuntime = Get-LocalRuntimeHashes $target
    if ($beforeRuntime -ne $afterRuntime) { throw 'Launch changed user-owned runtime_local files.' }
    Write-Host "Relocated portable smoke: PASS | UI ready, exit 0, runtime_local unchanged | $target"
    $passed = $true
} finally {
    if ($process) {
        $process.Refresh()
        if (-not $process.HasExited) { Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue }
    }
    $env:PATH = $oldPath
    $env:VEYRA_LOG_FILE = $oldLog
    $env:VEYRA_TEST_QML_CACHE_ROOT = $oldQml
    if ($passed -and -not $KeepCopy -and (Test-Path -LiteralPath $safeRoot)) {
        # Verified before creation and again here: recursive deletion stays
        # strictly within the selected temporary work directory.
        if (-not $safeRoot.StartsWith($work + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
            throw "Refusing cleanup outside work directory: $safeRoot"
        }
        Remove-Item -LiteralPath $safeRoot -Recurse -Force
    } elseif (-not $passed) {
        Write-Warning "Relocation copy and log kept for diagnosis: $safeRoot"
    }
}
