[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$PackageRoot,

    [switch]$Replace
)

$ErrorActionPreference = 'Stop'
$package = (Resolve-Path -LiteralPath $PackageRoot).Path
$versionFile = Join-Path $package 'current-version.txt'
if (-not (Test-Path -LiteralPath $versionFile -PathType Leaf)) { throw 'Portable version state is missing.' }
$version = (Get-Content -LiteralPath $versionFile -TotalCount 1).Trim()
if ($version -notmatch '^(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})$') { throw 'Portable version state is invalid.' }
$versionRoot = Join-Path $package "versions\$version"
if (-not (Test-Path -LiteralPath (Join-Path $versionRoot 'Klystral.Player.exe') -PathType Leaf)) {
    throw "PackageRoot must be an extracted Klystral portable package with versions\$version\Klystral.Player.exe."
}

$python = Get-Command python.exe -ErrorAction Stop
$pythonInfo = (& $python.Source -c 'import sys,struct; print(sys.version_info.major, sys.version_info.minor, struct.calcsize("P")*8)').Trim()
if ($pythonInfo -ne '3 12 64') {
    throw "RIFE model conversion requires 64-bit Python 3.12; found '$pythonInfo'."
}

$sevenZip = Get-Command 7z.exe -ErrorAction SilentlyContinue
if ($sevenZip) {
    $sevenZipPath = $sevenZip.Source
} else {
    $sevenZipPath = 'C:\Program Files\7-Zip\7z.exe'
}
if (-not (Test-Path -LiteralPath $sevenZipPath -PathType Leaf)) {
    throw 'RIFE model extraction needs 7-Zip (7z.exe). Install 7-Zip and rerun this script.'
}

$work = Join-Path ([IO.Path]::GetTempPath()) ('Klystral-Rife-' + [guid]::NewGuid().ToString('N'))
$stage = Join-Path $work 'runtime'
$modelRoot = Join-Path $work 'models'
$ortArchive = Join-Path $work 'onnxruntime-directml-1.24.4.nupkg'
$directMlArchive = Join-Path $work 'directml-1.15.4.nupkg'
$rife426Archive = Join-Path $work 'rife_v4.26.7z'
$rife422Archive = Join-Path $work 'rife_v4.22_lite.7z'
$licenseArchive = Join-Path $work 'rife-license.txt'
$target = Join-Path $versionRoot 'runtime\rife'
New-Item -ItemType Directory -Force -Path $work, $stage, $modelRoot | Out-Null

function Get-Sha256([string]$Path) {
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Get-VerifiedFile([string]$Url, [string]$Path, [string]$Sha256) {
    Invoke-WebRequest -Uri $Url -OutFile $Path
    $actual = Get-Sha256 $Path
    if ($actual -ne $Sha256) { throw "SHA-256 mismatch for $([IO.Path]::GetFileName($Path)): $actual" }
}

function Copy-ZipEntry([string]$ArchivePath, [string]$EntryName, [string]$Destination) {
    $archive = [IO.Compression.ZipFile]::OpenRead($ArchivePath)
    try {
        $entry = $archive.GetEntry($EntryName)
        if ($null -eq $entry) { throw "Required package entry is missing: $EntryName" }
        $source = $entry.Open()
        try {
            $destinationStream = [IO.File]::Create($Destination)
            try { $source.CopyTo($destinationStream) } finally { $destinationStream.Dispose() }
        } finally { $source.Dispose() }
    } finally { $archive.Dispose() }
}

try {
    Get-VerifiedFile 'https://api.nuget.org/v3-flatcontainer/microsoft.ml.onnxruntime.directml/1.24.4/microsoft.ml.onnxruntime.directml.1.24.4.nupkg' $ortArchive '57e9f11b73437bef7a309496135d4c1f96b1a8e9ddba60013fa27bfc1d788681'
    Get-VerifiedFile 'https://api.nuget.org/v3-flatcontainer/microsoft.ai.directml/1.15.4/microsoft.ai.directml.1.15.4.nupkg' $directMlArchive '4e7cb7ddce8cf837a7a75dc029209b520ca0101470fcdf275c1f49736a3615b9'
    Get-VerifiedFile 'https://github.com/AmusementClub/vs-mlrt/releases/download/external-models/rife_v4.26.7z' $rife426Archive 'dfdabd84a2a3db773f87604b8cc255e94a6a72f13550d910ccd3b4ee2606cd4f'
    Get-VerifiedFile 'https://github.com/AmusementClub/vs-mlrt/releases/download/external-models/rife_v4.22_lite.7z' $rife422Archive 'e7c3872fd217663911f0b89a5940bdc314f5a061fd5fa8639fd1674d31d2f1cf'
    Get-VerifiedFile 'https://raw.githubusercontent.com/hzwer/Practical-RIFE/master/LICENSE' $licenseArchive '7932fb49341512b959b1744a6d9cbb39e5a1ec89da438a34d0454d5d8df9fecd'

    Add-Type -AssemblyName System.IO.Compression.FileSystem
    Copy-ZipEntry $ortArchive 'runtimes/win-x64/native/onnxruntime.dll' (Join-Path $stage 'onnxruntime.dll')
    Copy-ZipEntry $ortArchive 'runtimes/win-x64/native/onnxruntime_providers_shared.dll' (Join-Path $stage 'onnxruntime_providers_shared.dll')
    Copy-ZipEntry $ortArchive 'LICENSE' (Join-Path $stage 'LICENSE-ONNXRUNTIME-MIT.txt')
    Copy-ZipEntry $directMlArchive 'bin/x64-win/DirectML.dll' (Join-Path $stage 'DirectML.dll')
    Copy-ZipEntry $directMlArchive 'LICENSE.txt' (Join-Path $stage 'LICENSE-DIRECTML.txt')
    Copy-ZipEntry $directMlArchive 'LICENSE-CODE.txt' (Join-Path $stage 'LICENSE-DIRECTML-CODE-MIT.txt')
    Copy-Item -LiteralPath $licenseArchive -Destination (Join-Path $stage 'LICENSE-PRACTICAL-RIFE-MIT.txt')

    $models426 = Join-Path $work 'rife426'
    $models422 = Join-Path $work 'rife422'
    New-Item -ItemType Directory -Force -Path $models426, $models422 | Out-Null
    & $sevenZipPath x $rife426Archive "-o$models426" -y | Out-Null
    if ($LASTEXITCODE -ne 0) { throw '7-Zip failed to extract the RIFE 4.26 model.' }
    & $sevenZipPath x $rife422Archive "-o$models422" -y | Out-Null
    if ($LASTEXITCODE -ne 0) { throw '7-Zip failed to extract the RIFE 4.22 Lite model.' }
    New-Item -ItemType Directory -Force -Path (Join-Path $modelRoot 'rife_v2') | Out-Null
    Copy-Item -LiteralPath (Join-Path $models426 'rife_v2\rife_v4.26.onnx') -Destination (Join-Path $modelRoot 'rife_v2\rife_v4.26.onnx')
    Copy-Item -LiteralPath (Join-Path $models422 'rife_v2\rife_v4.22_lite.onnx') -Destination (Join-Path $modelRoot 'rife_v2\rife_v4.22_lite.onnx')

    $venv = Join-Path $work 'venv'
    & $python.Source -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the temporary RIFE conversion environment.' }
    $venvPython = Join-Path $venv 'Scripts\python.exe'
    & $venvPython -m pip install --disable-pip-version-check --no-input --only-binary=:all: --requirement (Join-Path $PSScriptRoot 'scripts\rife\requirements.txt')
    if ($LASTEXITCODE -ne 0) { throw 'Could not install the pinned temporary RIFE model conversion tools.' }
    & $venvPython (Join-Path $PSScriptRoot 'scripts\rife\make_rife_models.py') $modelRoot $stage
    if ($LASTEXITCODE -ne 0) { throw 'The RIFE FP16 models could not be generated.' }

    $files = @(Get-ChildItem -LiteralPath $stage -File | Sort-Object Name | ForEach-Object {
        [ordered]@{ name = $_.Name; size = $_.Length; sha256 = (Get-Sha256 $_.FullName) }
    })
    $manifest = [ordered]@{
        schema = 1
        runtime = 'RIFE DirectML'
        generatedUtc = [DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ssZ')
        sources = @(
            [ordered]@{ name = 'Microsoft.ML.OnnxRuntime.DirectML'; version = '1.24.4'; url = 'https://www.nuget.org/packages/Microsoft.ML.OnnxRuntime.DirectML/1.24.4'; sha256 = '57e9f11b73437bef7a309496135d4c1f96b1a8e9ddba60013fa27bfc1d788681' },
            [ordered]@{ name = 'Microsoft.AI.DirectML'; version = '1.15.4'; url = 'https://www.nuget.org/packages/Microsoft.AI.DirectML/1.15.4'; sha256 = '4e7cb7ddce8cf837a7a75dc029209b520ca0101470fcdf275c1f49736a3615b9' },
            [ordered]@{ name = 'Practical-RIFE 4.26 model'; url = 'https://github.com/AmusementClub/vs-mlrt/releases/download/external-models/rife_v4.26.7z'; sha256 = 'dfdabd84a2a3db773f87604b8cc255e94a6a72f13550d910ccd3b4ee2606cd4f' },
            [ordered]@{ name = 'Practical-RIFE 4.22 Lite model'; url = 'https://github.com/AmusementClub/vs-mlrt/releases/download/external-models/rife_v4.22_lite.7z'; sha256 = 'e7c3872fd217663911f0b89a5940bdc314f5a061fd5fa8639fd1674d31d2f1cf' },
            [ordered]@{ name = 'Practical-RIFE license'; url = 'https://github.com/hzwer/Practical-RIFE/blob/master/LICENSE'; sha256 = '7932fb49341512b959b1744a6d9cbb39e5a1ec89da438a34d0454d5d8df9fecd' }
        )
        conversion = [ordered]@{ python = '3.12 x64'; onnx = '1.19.1'; onnxruntime = '1.24.4'; precision = 'FP16 weights, FP32 input/output'; sourceRepository = 'Likely7/Veyra-NRVideo'; sourceCommit = '52481824847b6ad20c9872af1fa3575ff8b74141' }
        files = $files
    }
    [IO.File]::WriteAllText((Join-Path $stage 'RIFE-RUNTIME-MANIFEST.json'), ($manifest | ConvertTo-Json -Depth 8) + "`n", [Text.UTF8Encoding]::new($false))

    $existing = @(Get-ChildItem -LiteralPath $stage -File | Where-Object { Test-Path -LiteralPath (Join-Path $target $_.Name) })
    if ($existing.Count -gt 0 -and -not $Replace) {
        throw "RIFE files already exist under '$target'. Re-run with -Replace to replace the installed RIFE runtime."
    }
    New-Item -ItemType Directory -Force -Path $target | Out-Null
    Get-ChildItem -LiteralPath $stage -File | ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $target $_.Name) -Force }
    Write-Host "Installed verified RIFE DirectML runtime into $target"
} finally {
    if (Test-Path -LiteralPath $work) { Remove-Item -LiteralPath $work -Recurse -Force }
}
