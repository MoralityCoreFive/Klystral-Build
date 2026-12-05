[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string]$PackageRoot,
    [Parameter(Mandatory = $true)] [string]$OutputRoot,
    [string]$CscPath = '',
    [ValidateRange(15, 180)] [int]$TimeoutSeconds = 45
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$sourceRoot = [IO.Path]::GetFullPath($PackageRoot)
$output = [IO.Path]::GetFullPath($OutputRoot)
if (-not (Test-Path -LiteralPath $sourceRoot -PathType Container)) { throw "Package root missing: $sourceRoot" }
if (Test-Path -LiteralPath $output) { throw "Rollback test output already exists: $output" }
$marker = [IO.File]::ReadAllText((Join-Path $sourceRoot 'portable-package.txt'))
if ($marker -notmatch '^KLYSTRAL_PORTABLE_V1\r?\n(NVIDIA|AMD|GENERIC)\r?\n$') { throw 'Portable marker is invalid' }
$statePath = Join-Path $sourceRoot 'current-version.txt'
$stateLines = [IO.File]::ReadAllText($statePath).Split("`n")
if ($stateLines.Count -lt 2 -or $stateLines[0] -notmatch '^\d+\.\d+\.\d+$') { throw 'Portable version state is invalid' }
$previousVersion = $stateLines[0].TrimEnd("`r")
$parts = $previousVersion.Split('.') | ForEach-Object { [int]$_ }
if ($parts.Count -ne 3 -or $parts[2] -ge 65535) { throw 'Could not choose a valid synthetic test version' }
$brokenVersion = '{0}.{1}.{2}' -f $parts[0], $parts[1], ($parts[2] + 1)
$launcher = Join-Path $sourceRoot 'Klystral.exe'
$previousPlayer = Join-Path $sourceRoot "versions\$previousVersion\Klystral.Player.exe"
if (-not (Test-Path -LiteralPath $launcher -PathType Leaf) -or -not (Test-Path -LiteralPath $previousPlayer -PathType Leaf)) {
    throw 'Launcher or previous-version player is missing'
}
if (-not $CscPath) {
    $compiler = Get-Command csc.exe -ErrorAction SilentlyContinue
    if ($compiler) { $CscPath = $compiler.Source }
    else { $CscPath = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe' }
}
if (-not (Test-Path -LiteralPath $CscPath -PathType Leaf)) { throw "C# compiler not found: $CscPath" }

New-Item -ItemType Directory -Path $output | Out-Null
$testRoot = Join-Path $output 'portable-copy'
New-Item -ItemType Directory -Path $testRoot | Out-Null
Get-ChildItem -LiteralPath $sourceRoot -Force | Copy-Item -Destination $testRoot -Recurse -Force
$versionRoot = Join-Path $testRoot "versions\$brokenVersion"
New-Item -ItemType Directory -Path $versionRoot | Out-Null
$fixtureSource = Join-Path $output 'RollbackFailureFixture.cs'
$fixtureExe = Join-Path $versionRoot 'Klystral.Player.exe'
[IO.File]::WriteAllText($fixtureSource,
    'public static class RollbackFailureFixture { [System.STAThread] public static int Main() { return 1; } }',
    [Text.Encoding]::ASCII)
& $CscPath /nologo /target:winexe /optimize+ "/out:$fixtureExe" $fixtureSource
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $fixtureExe -PathType Leaf)) { throw 'Could not build the rollback fault fixture' }
[IO.File]::WriteAllText((Join-Path $testRoot 'current-version.txt'), "$brokenVersion`n$previousVersion`n", [Text.Encoding]::ASCII)
$updateRoot = Join-Path $testRoot '.klystral-update'
New-Item -ItemType Directory -Path $updateRoot -Force | Out-Null
$engineLog = Join-Path $output 'engine.log'
$oldLog = $env:VEYRA_LOG_FILE
$process = $null
try {
    $env:VEYRA_LOG_FILE = $engineLog
    $process = Start-Process -FilePath (Join-Path $testRoot 'Klystral.exe') `
        -ArgumentList @('--page', 'set', '--size', '800x600', '--exit-after', '7000') `
        -WorkingDirectory $testRoot -WindowStyle Hidden -PassThru
    if (-not $process.WaitForExit($TimeoutSeconds * 1000)) {
        & taskkill.exe /PID $process.Id /T /F | Out-Null
        throw "Rollback smoke exceeded $TimeoutSeconds seconds"
    }
} finally {
    $env:VEYRA_LOG_FILE = $oldLog
}

$finalState = [IO.File]::ReadAllText((Join-Path $testRoot 'current-version.txt'))
$rollbackMarkerPath = Join-Path $updateRoot 'result.txt'
$rollbackMarker = if (Test-Path -LiteralPath $rollbackMarkerPath -PathType Leaf) {
    [IO.File]::ReadAllText($rollbackMarkerPath).Trim()
} else { '' }
$logText = if (Test-Path -LiteralPath $engineLog -PathType Leaf) { [IO.File]::ReadAllText($engineLog) } else { '' }
$windowReady = $logText.Contains('stage=qml-window-ready')
$rollbackResultLogged = $logText.Contains('[portable-update-result] rolled-back')
$rollbackConfirmed = $rollbackMarker -ceq 'rolled-back' -or $rollbackResultLogged
$rollbackEvidence = if ($rollbackMarker -ceq 'rolled-back') { 'result.txt' }
                    elseif ($rollbackResultLogged) { 'startup log; app consumed result.txt' }
                    else { 'missing' }
$expectedState = "$previousVersion`n`n"
if ($process.ExitCode -ne 0 -or $finalState -cne $expectedState -or -not $rollbackConfirmed -or -not $windowReady) {
    throw "Rollback failed: exit=$($process.ExitCode), state=$($finalState.Replace("`n", '|')), marker=$rollbackMarker, rollbackResultLogged=$rollbackResultLogged, qmlWindowReady=$windowReady"
}
$evidence = [ordered]@{
    result = 'PASS'
    scenario = 'Synthetic installed version exits 1 before QML startup; portable launcher restores and launches previous version.'
    testedPackage = $marker.Trim().Replace("`n", '/')
    failedVersion = $brokenVersion
    restoredVersion = $previousVersion
    rollbackMarker = 'rolled-back'
    rollbackEvidence = $rollbackEvidence
    launcherExitCode = $process.ExitCode
    qmlWindowReady = $windowReady
    runtimePayloadModified = $false
}
$evidencePath = Join-Path $output 'rollback-evidence.json'
[IO.File]::WriteAllText($evidencePath, ($evidence | ConvertTo-Json -Depth 4) + "`n", [Text.UTF8Encoding]::new($false))
$evidence | ConvertTo-Json -Depth 4
