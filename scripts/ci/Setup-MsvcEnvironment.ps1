$ErrorActionPreference = 'Stop'

$programFilesX86 = [Environment]::GetFolderPath('ProgramFilesX86')
$vswhere = Join-Path $programFilesX86 'Microsoft Visual Studio\Installer\vswhere.exe'
if (-not (Test-Path -LiteralPath $vswhere -PathType Leaf)) {
    throw "Visual Studio locator not found: $vswhere"
}

$vcvarsCandidates = @()
$nativeErrorPreference = $PSNativeCommandUseErrorActionPreference
$PSNativeCommandUseErrorActionPreference = $false
try {
    $installPaths = @(& $vswhere -products '*' -latest -prerelease -property installationPath 2>$null)
} finally {
    $PSNativeCommandUseErrorActionPreference = $nativeErrorPreference
}
foreach ($line in $installPaths) {
    $installPath = ([string]$line).Trim()
    if ($installPath) {
        $vcvarsCandidates += Join-Path $installPath 'VC\Auxiliary\Build\vcvarsall.bat'
    }
}

$programFiles = [Environment]::GetFolderPath('ProgramFiles')
$vcInstallRoots = @(
    (Join-Path $programFiles 'Microsoft Visual Studio\2022\Enterprise'),
    (Join-Path $programFiles 'Microsoft Visual Studio\2022\Professional'),
    (Join-Path $programFiles 'Microsoft Visual Studio\2022\Community'),
    (Join-Path $programFiles 'Microsoft Visual Studio\2022\BuildTools'),
    (Join-Path $programFilesX86 'Microsoft Visual Studio\2022\Enterprise'),
    (Join-Path $programFilesX86 'Microsoft Visual Studio\2022\Professional'),
    (Join-Path $programFilesX86 'Microsoft Visual Studio\2022\Community'),
    (Join-Path $programFilesX86 'Microsoft Visual Studio\2022\BuildTools')
)
foreach ($installRoot in $vcInstallRoots) {
    $vcvarsCandidates += Join-Path $installRoot 'VC\Auxiliary\Build\vcvarsall.bat'
}
$vcvarsall = $vcvarsCandidates | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
if (-not $vcvarsall) { throw 'Visual Studio C++ environment script was not found by vswhere or the standard VS 2022 paths' }

$tempRoot = if ($env:RUNNER_TEMP) { $env:RUNNER_TEMP } else { [IO.Path]::GetTempPath() }
$cmdPath = Join-Path $tempRoot 'klystral-msvc-environment.cmd'
$environmentPath = Join-Path $tempRoot 'klystral-msvc-environment.txt'
$cmd = "@echo off`r`ncall `"$vcvarsall`" x64`r`nif errorlevel 1 exit /b %errorlevel%`r`nset > `"$environmentPath`"`r`n"
[IO.File]::WriteAllText($cmdPath, $cmd, [Text.Encoding]::ASCII)

$original = @{}
Get-ChildItem Env: | ForEach-Object { $original[$_.Name] = $_.Value }
& $env:ComSpec /d /c "`"$cmdPath`""
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $environmentPath -PathType Leaf)) {
    throw 'vcvarsall.bat failed to initialize the x64 MSVC environment'
}

$configured = @{}
foreach ($line in [IO.File]::ReadAllLines($environmentPath, [Text.Encoding]::Default)) {
    $separator = $line.IndexOf('=')
    if ($separator -gt 0) {
        $name = $line.Substring(0, $separator)
        $configured[$name] = $line.Substring($separator + 1)
    }
}
if (-not $configured.ContainsKey('VCToolsInstallDir')) {
    throw 'vcvarsall.bat did not set VCToolsInstallDir'
}

$environmentFile = [Text.UTF8Encoding]::new($false)
foreach ($name in $configured.Keys) {
    if ($name.StartsWith('GITHUB_', [StringComparison]::OrdinalIgnoreCase) -or
        $name.StartsWith('RUNNER_', [StringComparison]::OrdinalIgnoreCase) -or
        $name.StartsWith('ACTIONS_', [StringComparison]::OrdinalIgnoreCase) -or
        $name.Equals('CI', [StringComparison]::OrdinalIgnoreCase)) {
        continue
    }
    if ($original.ContainsKey($name) -and $original[$name] -ceq $configured[$name]) {
        continue
    }

    $value = $configured[$name]
    if ($name -in @('PATH', 'INCLUDE', 'LIB', 'LIBPATH')) {
        $seen = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
        $parts = foreach ($part in $value.Split(';')) {
            if ($seen.Add($part)) { $part }
        }
        $value = $parts -join ';'
    }
    if ($value.Contains("`n") -or $value.Contains("`r")) {
        throw "MSVC environment variable contains an unsupported newline: $name"
    }
    [IO.File]::AppendAllText($env:GITHUB_ENV, "$name=$value`n", $environmentFile)
    Write-Host "Configured MSVC variable: $name"
}

Remove-Item -LiteralPath $cmdPath, $environmentPath -Force -ErrorAction SilentlyContinue
