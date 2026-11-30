[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$OutputRoot
)

$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath($OutputRoot)
$download = Join-Path $root 'downloads'
$ortArchive = Join-Path $download 'microsoft.ml.onnxruntime.directml.1.24.4.nupkg'
$directMlArchive = Join-Path $download 'microsoft.ai.directml.1.15.4.nupkg'
$ortInclude = Join-Path $root 'ort\build\native\include'
$directMlInclude = Join-Path $root 'dml\include'
New-Item -ItemType Directory -Force -Path $download, $ortInclude, $directMlInclude | Out-Null

function Assert-Sha256([string]$Path, [string]$Expected) {
    $actual = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -ne $Expected) { throw "SHA-256 mismatch for $([IO.Path]::GetFileName($Path)): $actual" }
}

function Copy-ZipPrefix([string]$ArchivePath, [string]$Prefix, [string]$DestinationRoot) {
    $archive = [IO.Compression.ZipFile]::OpenRead($ArchivePath)
    try {
        $entries = @($archive.Entries | Where-Object { $_.FullName.StartsWith($Prefix, [StringComparison]::Ordinal) -and -not $_.FullName.EndsWith('/') })
        if ($entries.Count -eq 0) { throw "Package folder is missing: $Prefix" }
        foreach ($entry in $entries) {
            $relative = $entry.FullName.Substring($Prefix.Length).Replace('/', '\')
            if (-not $relative -or $relative.Split('\') -contains '..' -or [IO.Path]::IsPathRooted($relative)) {
                throw "Unsafe path in package: $($entry.FullName)"
            }
            $destination = Join-Path $DestinationRoot $relative
            New-Item -ItemType Directory -Force -Path (Split-Path -Parent $destination) | Out-Null
            $source = $entry.Open()
            try {
                $target = [IO.File]::Create($destination)
                try { $source.CopyTo($target) } finally { $target.Dispose() }
            } finally { $source.Dispose() }
        }
    } finally { $archive.Dispose() }
}

Invoke-WebRequest -Uri 'https://api.nuget.org/v3-flatcontainer/microsoft.ml.onnxruntime.directml/1.24.4/microsoft.ml.onnxruntime.directml.1.24.4.nupkg' -OutFile $ortArchive
Assert-Sha256 $ortArchive '57e9f11b73437bef7a309496135d4c1f96b1a8e9ddba60013fa27bfc1d788681'
Invoke-WebRequest -Uri 'https://api.nuget.org/v3-flatcontainer/microsoft.ai.directml/1.15.4/microsoft.ai.directml.1.15.4.nupkg' -OutFile $directMlArchive
Assert-Sha256 $directMlArchive '4e7cb7ddce8cf837a7a75dc029209b520ca0101470fcdf275c1f49736a3615b9'

Add-Type -AssemblyName System.IO.Compression.FileSystem
Copy-ZipPrefix $ortArchive 'build/native/include/' $ortInclude
Copy-ZipPrefix $directMlArchive 'include/' $directMlInclude
foreach ($required in @(
    (Join-Path $ortInclude 'onnxruntime_c_api.h'),
    (Join-Path $ortInclude 'dml_provider_factory.h'),
    (Join-Path $directMlInclude 'DirectML.h'),
    (Join-Path $directMlInclude 'DirectMLConfig.h')
)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "Required RIFE SDK header is missing: $required" }
}

Write-Host "Staged hash-verified ONNX Runtime/DirectML headers in $root"
