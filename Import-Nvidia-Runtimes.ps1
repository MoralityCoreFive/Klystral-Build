[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$PackageVersionDirectory,

    [Parameter(Mandatory = $true)]
    [string]$KlystralPackageRoot
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$sourceRoot = (Resolve-Path -LiteralPath $PackageVersionDirectory).Path
$packageRoot = (Resolve-Path -LiteralPath $KlystralPackageRoot).Path
$versionFile = Join-Path $packageRoot 'current-version.txt'
if (-not (Test-Path -LiteralPath $versionFile -PathType Leaf)) { throw 'Klystral portable version state is missing.' }
$version = (Get-Content -LiteralPath $versionFile -TotalCount 1).Trim()
if ($version -notmatch '^(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})$') { throw 'Klystral portable version state is invalid.' }
$versionRoot = Join-Path $packageRoot "versions\$version"
$packageManifestPath = Join-Path $sourceRoot 'package-manifest.json'

foreach ($required in @(
    (Join-Path $packageRoot 'Klystral.exe'),
    (Join-Path $versionRoot 'Klystral.Player.exe'),
    $packageManifestPath
)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required Klystral file missing: $required"
    }
}

$manifestHash = (Get-FileHash -LiteralPath $packageManifestPath -Algorithm SHA256).Hash.ToLowerInvariant()
if ($manifestHash -ne '82027c97c5d14fb7a221e530c90f9fd4a6a445683f0f53e3989da11c60abed85') {
    throw 'This importer only accepts the package manifest from the verified upstream package 2.2.2 NVIDIA release.'
}

$manifest = Get-Content -LiteralPath $packageManifestPath -Raw | ConvertFrom-Json
if ($manifest.version -ne '2.2.2' -or
    $manifest.gpuPackage -ne 'NVIDIA' -or
    $manifest.productSourceCommit -ne '52481824847b6ad20c9872af1fa3575ff8b74141' -or
    $manifest.releaseUrl -ne 'https://github.com/Likely7/Veyra-NRVideo/releases/tag/v2.2.2' -or
    -not $manifest.releaseReady -or
    -not $manifest.releaseAuthorized) {
    throw 'The source folder is not the authorized upstream package 2.2.2 NVIDIA package.'
}

$manifestFiles = @{}
$runtimeRecords = @($manifest.files | Where-Object { $_.path -match '^(runtime|runtime_local)/' })
if ($runtimeRecords.Count -ne 54) {
    throw "Unexpected upstream package runtime manifest file count: $($runtimeRecords.Count)"
}
$licenseRecords = @($manifest.files | Where-Object { $_.path -match '^licenses/' })
if ($licenseRecords.Count -ne 103) {
    throw "Unexpected upstream package runtime-license manifest file count: $($licenseRecords.Count)"
}
$vfgManifestRecords = @($manifest.files | Where-Object { $_.path -eq 'vfg-runtime-manifest.json' })
if ($vfgManifestRecords.Count -ne 1) {
    throw 'upstream package VFG runtime manifest is missing from the package manifest.'
}

# Validate every runtime payload before copying any file. The manifest hash above
# pins the records to the official 2.2.2 NVIDIA package rather than trusting a
# mutable folder name or a DLL's embedded version string.
foreach ($record in @($runtimeRecords) + @($licenseRecords) + @($vfgManifestRecords)) {
    $relative = [string]$record.path
    if ($relative -match '(^|/)\.\.(/|$)' -or [IO.Path]::IsPathRooted($relative)) {
        throw "Unsafe path in pinned package manifest: $relative"
    }
    $sourceFile = Join-Path $sourceRoot ($relative -replace '/', '\')
    if (-not (Test-Path -LiteralPath $sourceFile -PathType Leaf)) {
        throw "upstream package runtime payload missing: $relative"
    }
    $item = Get-Item -LiteralPath $sourceFile
    if ($item.Length -ne [long]$record.size) {
        throw "upstream package runtime size mismatch: $relative"
    }
    $actualHash = (Get-FileHash -LiteralPath $sourceFile -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actualHash -ne ([string]$record.sha256).ToLowerInvariant()) {
        throw "upstream package runtime SHA-256 mismatch: $relative"
    }
    $manifestFiles[$relative] = $record
}

$mappings = @(
    [pscustomobject]@{ Source = 'runtime/experimental'; Destination = 'runtime_local/nvidia' },
    [pscustomobject]@{ Source = 'runtime/nvidia-vfg'; Destination = 'runtime_local/nvidia-vfg' },
    [pscustomobject]@{ Source = 'runtime/magewell'; Destination = "versions/$version/runtime/magewell" },
    [pscustomobject]@{ Source = 'runtime/models'; Destination = "versions/$version/runtime/models" },
    [pscustomobject]@{ Source = 'runtime_local/amd'; Destination = "versions/$version/runtime_local/amd" },
    [pscustomobject]@{ Source = 'runtime_local/intel'; Destination = "versions/$version/runtime_local/intel" },
    [pscustomobject]@{ Source = 'licenses'; Destination = "versions/$version/licenses" }
)

$imported = [Collections.Generic.List[object]]::new()
$importedBytes = [long]0
foreach ($mapping in $mappings) {
    $sourceDirectory = Join-Path $sourceRoot ($mapping.Source -replace '/', '\')
    if (-not (Test-Path -LiteralPath $sourceDirectory -PathType Container)) {
        throw "Expected upstream package runtime directory missing: $($mapping.Source)"
    }
    $destinationDirectory = Join-Path $packageRoot ($mapping.Destination -replace '/', '\')
    New-Item -ItemType Directory -Force -Path $destinationDirectory | Out-Null

    $sourcePrefix = $mapping.Source.TrimEnd('/') + '/'
    foreach ($sourceFile in Get-ChildItem -LiteralPath $sourceDirectory -File -Recurse -Force) {
        $sourceRelative = $sourceFile.FullName.Substring($sourceRoot.Length + 1).Replace('\', '/')
        $record = $manifestFiles[$sourceRelative]
        if ($null -eq $record) {
            if ($sourceRelative -eq 'licenses/INNO-SETUP.txt') {
                continue
            }
            throw "Runtime file is not covered by the pinned upstream package manifest: $sourceRelative"
        }
        if (-not $sourceRelative.StartsWith($sourcePrefix, [StringComparison]::OrdinalIgnoreCase)) {
            throw "Runtime file escaped its expected source directory: $sourceRelative"
        }
        $childRelative = $sourceRelative.Substring($sourcePrefix.Length)
        $destinationFile = Join-Path $destinationDirectory ($childRelative -replace '/', '\')
        $destinationParent = Split-Path -Parent $destinationFile
        New-Item -ItemType Directory -Force -Path $destinationParent | Out-Null
        Copy-Item -LiteralPath $sourceFile.FullName -Destination $destinationFile -Force
        $copiedHash = (Get-FileHash -LiteralPath $destinationFile -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($copiedHash -ne ([string]$record.sha256).ToLowerInvariant()) {
            throw "Copied runtime SHA-256 mismatch: $($mapping.Destination)/$childRelative"
        }
        $importedBytes += [long]$record.size
        $imported.Add([ordered]@{
            source = $sourceRelative
            destination = ($mapping.Destination + '/' + $childRelative).Replace('\\', '/')
            size = [long]$record.size
            sha256 = ([string]$record.sha256).ToLowerInvariant()
        })
    }
}

# NGX needs a project identity. It belongs to Klystral, so preserve an existing
# Klystral identity or create one locally; never copy upstream package's app-specific ID.
$ngxConfigDirectory = Join-Path $packageRoot 'runtime_local\config'
$ngxIdentityPath = Join-Path $ngxConfigDirectory 'ngx-local.json'
$sourceIdentityPath = Join-Path $sourceRoot 'runtime\config\ngx-local.json'
$sourceProjectId = ''
if (Test-Path -LiteralPath $sourceIdentityPath -PathType Leaf) {
    $sourceIdentity = Get-Content -LiteralPath $sourceIdentityPath -Raw | ConvertFrom-Json
    $sourceProjectId = [string]$sourceIdentity.ngxProjectId
}
New-Item -ItemType Directory -Force -Path $ngxConfigDirectory | Out-Null
if (Test-Path -LiteralPath $ngxIdentityPath -PathType Leaf) {
    $ngxIdentity = Get-Content -LiteralPath $ngxIdentityPath -Raw | ConvertFrom-Json
    $parsedProjectId = [guid]::Empty
    if (-not [guid]::TryParse([string]$ngxIdentity.ngxProjectId, [ref]$parsedProjectId) -or
        [string]::IsNullOrWhiteSpace([string]$ngxIdentity.engineVersion)) {
        throw 'The existing Klystral NGX identity is invalid; it was left unchanged.'
    }
} else {
    $parsedProjectId = [guid]::Empty
}
$isSourceIdentity = $false
$parsedSourceProjectId = [guid]::Empty
if ($sourceProjectId -and [guid]::TryParse($sourceProjectId, [ref]$parsedSourceProjectId)) {
    $isSourceIdentity = $parsedProjectId -eq $parsedSourceProjectId
}
if (-not (Test-Path -LiteralPath $ngxIdentityPath -PathType Leaf) -or $isSourceIdentity) {
    $ngxIdentity = [ordered]@{
        ngxProjectId = [guid]::NewGuid().ToString()
        engineType = 'custom'
        engineVersion = "Klystral-$version"
    }
    [IO.File]::WriteAllText($ngxIdentityPath, ($ngxIdentity | ConvertTo-Json) + "`n", [Text.UTF8Encoding]::new($false))
}

# Keep upstream package's NVIDIA VFG dependency manifest beside the Klystral package
# manifest. KLYSTRAL-NVIDIA-RUNTIME-IMPORT.json records the mapped file paths.
$vfgManifestSource = Join-Path $sourceRoot 'vfg-runtime-manifest.json'
$vfgManifestDestination = Join-Path $versionRoot 'vfg-runtime-manifest.json'
$vfgManifestRecord = $manifestFiles['vfg-runtime-manifest.json']
Copy-Item -LiteralPath $vfgManifestSource -Destination $vfgManifestDestination -Force
$vfgManifestHash = (Get-FileHash -LiteralPath $vfgManifestDestination -Algorithm SHA256).Hash.ToLowerInvariant()
if ($vfgManifestHash -ne ([string]$vfgManifestRecord.sha256).ToLowerInvariant()) {
    throw 'Copied upstream package VFG runtime manifest did not match its pinned SHA-256.'
}
$importedRuntimeCount = $imported.Count - $licenseRecords.Count
$importedBytes += [long]$vfgManifestRecord.size
$imported.Add([ordered]@{
    source = 'vfg-runtime-manifest.json'
    destination = "versions/$version/vfg-runtime-manifest.json"
    size = [long]$vfgManifestRecord.size
    sha256 = ([string]$vfgManifestRecord.sha256).ToLowerInvariant()
})

# upstream package's NGX identity file is app-specific, not a vendor runtime. Leave it out
# so the Klystral package keeps its own identity and settings.
$buildInfoPath = Join-Path $packageRoot 'KLYSTRAL-BUILD-INFO.json'
if (Test-Path -LiteralPath $buildInfoPath -PathType Leaf) {
    $buildInfo = Get-Content -LiteralPath $buildInfoPath -Raw | ConvertFrom-Json
    $buildInfo.packageFlavor = 'NVIDIA-RUNTIME-2.2.2-OVERLAY'
    $runtimeImportInfo = [ordered]@{
        repository = 'Likely7/upstream package-NRVideo'
        release = 'v2.2.2'
        upstreamCommit = '52481824847b6ad20c9872af1fa3575ff8b74141'
        packageManifestSha256 = $manifestHash
        files = $imported.Count
        runtimeFiles = $importedRuntimeCount
        licenseFiles = $licenseRecords.Count
        supportingManifestFiles = 1
        bytes = $importedBytes
        sourcePath = 'local verified upstream package installation'
    }
    if ($buildInfo.PSObject.Properties['runtimeImport']) {
        $buildInfo.runtimeImport = $runtimeImportInfo
    }
    else {
        $buildInfo | Add-Member -MemberType NoteProperty -Name runtimeImport -Value $runtimeImportInfo
    }
    $buildInfo.omitted = @(
        'upstream package app-specific runtime/config/ngx-local.json identity',
        'AMD-only runtime payloads excluded from upstream package NVIDIA package',
        'RIFE and ANR runtime/model downloads'
    )
    [IO.File]::WriteAllText($buildInfoPath, ($buildInfo | ConvertTo-Json -Depth 24) + "`n", [Text.UTF8Encoding]::new($false))
}

$startHerePath = Join-Path $packageRoot 'KLYSTRAL-START-HERE.txt'
$startHere = @"
KLYSTRAL $version — WINDOWS X64 PORTABLE WITH VERIFIED NVIDIA RUNTIMES

Launch Klystral.exe. Extract this complete ZIP into a normal writable folder
before launching. Klystral does not need upstream package installed after runtime import.
Windows 11 x64 and a compatible DirectX 12 GPU are required.

The verified NVIDIA runtime set was copied locally after its package manifest
and payload hashes were verified. Runtime imports and file hashes are recorded
in KLYSTRAL-NVIDIA-RUNTIME-IMPORT.json. Some NR and frame-generation variants
are experimental. Klystral keeps its own user settings identity.

Use Start-Klystral-Doctor.cmd for a local hardware/package diagnostic report.
Signed stable updates are available from Settings > About > Check for updates.
"@
if (Test-Path -LiteralPath $startHerePath -PathType Leaf) {
    [IO.File]::WriteAllText($startHerePath, $startHere + [Environment]::NewLine, [Text.UTF8Encoding]::new($false))
}

$importManifest = [ordered]@{
    schema = 1
    product = 'Klystral'
    productVersion = $version
    sourceRepository = 'https://github.com/Likely7/Veyra-NRVideo'
    sourceRelease = 'v2.2.2'
    sourceCommit = '52481824847b6ad20c9872af1fa3575ff8b74141'
    sourceGpuPackage = 'NVIDIA'
    sourcePackageManifestSha256 = $manifestHash
    klystralNgxIdentity = 'persistent Klystral identity; upstream package app identity excluded'
    includedFiles = $imported
    includedBytes = $importedBytes
    excluded = @('runtime/config/ngx-local.json: upstream package-specific NGX application identity')
}
$importManifestPath = Join-Path $packageRoot 'KLYSTRAL-NVIDIA-RUNTIME-IMPORT.json'
[IO.File]::WriteAllText($importManifestPath, ($importManifest | ConvertTo-Json -Depth 8) + "`n", [Text.UTF8Encoding]::new($false))

Write-Host ("Imported {0} verified upstream package package files ({1:N0} bytes) into Klystral." -f $imported.Count, $importedBytes)
Write-Host "Runtime roots: runtime_local\nvidia, runtime_local\nvidia-vfg, versions\$version\runtime, versions\$version\runtime_local"
