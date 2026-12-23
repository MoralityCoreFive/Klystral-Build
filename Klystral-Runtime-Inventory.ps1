[CmdletBinding()]
param(
    [string]$PackageRoot = $PSScriptRoot,
    [string]$OutputPath = '',
    [switch]$Overview,
    [switch]$NoOpen
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $PackageRoot).Path.TrimEnd('\')
if ([string]::IsNullOrWhiteSpace($OutputPath)) {
    $OutputPath = Join-Path $env:LOCALAPPDATA 'Klystral\diagnostics\runtime-inventory.json'
}

$provenance = @{}
$importPath = Join-Path $root 'KLYSTRAL-NVIDIA-RUNTIME-IMPORT.json'
if (Test-Path -LiteralPath $importPath -PathType Leaf) {
    try {
        $manifest = Get-Content -LiteralPath $importPath -Raw | ConvertFrom-Json
        $repository = [string]$manifest.sourceRepository
        $releaseBase = if ($repository -match '^https?://') { $repository.TrimEnd('/') } else { "https://github.com/$repository" }
        foreach ($item in @($manifest.includedFiles)) {
            if ($item.destination -and $item.sha256) {
                $provenance[[string]$item.destination.Replace('\', '/')] = [ordered]@{
                    source = "Upstream package $($manifest.sourceRelease)"
                    sourceUrl = "$releaseBase/releases/tag/$($manifest.sourceRelease)"
                    version = [string]$manifest.sourceRelease
                    sha256 = ([string]$item.sha256).ToLowerInvariant()
                    license = 'See bundled notices; review per-file terms before redistribution'
                }
            }
        }
    } catch { Write-Warning 'Could not read the NVIDIA import manifest; affected files will be marked unverified.' }
}
foreach ($manifestPath in Get-ChildItem -LiteralPath $root -Filter 'RIFE-RUNTIME-MANIFEST.json' -File -Recurse -ErrorAction SilentlyContinue) {
    try {
        $manifest = Get-Content -LiteralPath $manifestPath.FullName -Raw | ConvertFrom-Json
        $sources = @($manifest.sources | ForEach-Object {
            $sourceVersion = if ($_.version) { " $($_.version)" } else { '' }
            "$($_.name)$sourceVersion — $($_.url)"
        })
        foreach ($item in @($manifest.files)) {
            $full = Join-Path $manifestPath.DirectoryName ([string]$item.name)

            $relative = $full.Substring($root.Length).TrimStart('\').Replace('\', '/')
            $provenance[$relative] = [ordered]@{
                source = [string]$manifest.runtime
                sourceUrl = ($sources -join '; ')
                version = [string]$manifest.runtime
                sha256 = ([string]$item.sha256).ToLowerInvariant()
                license = 'See runtime manifest and bundled license files; review component terms'
            }
        }
    } catch { Write-Warning "Could not read runtime manifest: $($manifestPath.Name)" }
}

$roots = [System.Collections.Generic.List[string]]::new()
foreach ($relative in @('runtime_local', 'runtime')) {
    $path = Join-Path $root $relative
    if (Test-Path -LiteralPath $path -PathType Container) { $roots.Add($path) }
}
$versions = Join-Path $root 'versions'
if (Test-Path -LiteralPath $versions -PathType Container) {
    foreach ($versionRoot in Get-ChildItem -LiteralPath $versions -Directory) {
        foreach ($relative in @('runtime_local', 'runtime')) {
            $path = Join-Path $versionRoot.FullName $relative
            if (Test-Path -LiteralPath $path -PathType Container) { $roots.Add($path) }
        }
    }
}

$extensions = @('.dll', '.onnx', '.engine', '.bin', '.weights', '.data', '.param')
$payloads = @{}
foreach ($scanRoot in $roots) {
    foreach ($file in Get-ChildItem -LiteralPath $scanRoot -Recurse -File -ErrorAction SilentlyContinue) {
        if ($extensions -contains $file.Extension.ToLowerInvariant()) {
            $relative = $file.FullName.Substring($root.Length).TrimStart('\').Replace('\', '/')
            $payloads[$relative] = $file
        }
    }
}

$files = @(
    foreach ($relative in ($payloads.Keys | Sort-Object)) {
        $file = $payloads[$relative]
        $hash = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
        $info = if ($file.Extension -ieq '.dll') { [Diagnostics.FileVersionInfo]::GetVersionInfo($file.FullName) } else { $null }
        $version = if ($info -and $info.ProductVersion) { $info.ProductVersion } else { '' }
        $sourceUrl = ''
        $license = 'Not recorded; review before redistribution'
        $status = 'No provenance manifest'
        if ($provenance.ContainsKey($relative)) {
            $record = $provenance[$relative]
            $sourceUrl = [string]$record.sourceUrl
            $version = [string]$record.version
            $license = [string]$record.license
            $status = if ($hash -eq $record.sha256) { 'Hash matches import manifest' } else { 'Hash mismatch with import manifest' }
        } else {
            $sidecarPath = $file.FullName + '.klystral-runtime.json'
            if (Test-Path -LiteralPath $sidecarPath -PathType Leaf) {
                try {
                    $record = Get-Content -LiteralPath $sidecarPath -Raw | ConvertFrom-Json
                    $sourceUrl = [string]$record.sourceUrl
                    if ($record.version) { $version = [string]$record.version }
                    if ($record.license) { $license = [string]$record.license }
                    $status = if (-not $record.sha256) { 'Self-reported; source hash not verified' }
                              elseif ($hash -eq ([string]$record.sha256).ToLowerInvariant()) { 'Hash matches local sidecar' }
                              else { 'Hash mismatch with local sidecar' }
                } catch { $status = 'Invalid provenance sidecar' }
            }
        }
        $vendor = if ($relative -match '(?i)(^|/)(nvidia|nvidia-vfg|nr-original|nr-ampere)(/|$)') { 'NVIDIA' }
                 elseif ($relative -match '(?i)(^|/)(amd|amd-nr|amd-nr-rdna3|fidelityfx)(/|$)') { 'AMD' }
                 elseif ($relative -match '(?i)(^|/)(intel|xess)(/|$)') { 'Intel' }
                 elseif ($relative -match '(?i)(^|/)rife(/|$)') { 'RIFE / DirectML' }
                 else { 'Other / shared' }
        [ordered]@{
            path = $relative
            vendor = $vendor
            sizeBytes = [long]$file.Length
            version = $version
            sha256 = $hash
            provenance = $status
            sourceUrl = $sourceUrl
            license = $license
        }
    }
)

$buildInfoPath = Join-Path $root 'KLYSTRAL-BUILD-INFO.json'
$packageVersion = ''
if (Test-Path -LiteralPath $buildInfoPath -PathType Leaf) {
    try { $packageVersion = [string](Get-Content -LiteralPath $buildInfoPath -Raw | ConvertFrom-Json).version } catch { }
}
$totalBytes = [long](($files | ForEach-Object { $_.sizeBytes } | Measure-Object -Sum).Sum)
$report = [ordered]@{
    schema = 'org.klystral.runtime-inventory/1'
    generatedUtc = [DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ssZ')
    packageVersion = $packageVersion
    fileCount = $files.Count
    totalBytes = $totalBytes
    missingPayloads = @($provenance.Keys | Where-Object { -not $payloads.ContainsKey($_) -and $extensions -contains [IO.Path]::GetExtension($_) } | Sort-Object)
    note = 'Local report with package-relative paths. Nothing is uploaded. Hashes do not establish license or redistribution rights.'
    files = $files
}
$directory = Split-Path -Parent $OutputPath
if ($directory) { New-Item -ItemType Directory -Path $directory -Force | Out-Null }
$json = ConvertTo-Json -InputObject $report -Depth 8
[IO.File]::WriteAllText($OutputPath, $json + [Environment]::NewLine, [Text.UTF8Encoding]::new($false))
Write-Host ("Inventoried {0} runtime files ({1:N1} GiB)." -f $files.Count, ($totalBytes / 1GB))
Write-Host "Local report: $OutputPath"
if ($Overview) {
    function Encode([string]$value) { [Net.WebUtility]::HtmlEncode($value) }
    $html = [Text.StringBuilder]::new()
    [void]$html.AppendLine('<!doctype html><html lang="en"><meta charset="utf-8"><title>Klystral runtime inventory</title><style>body{font:16px Segoe UI,sans-serif;margin:2rem;color:#17283a}table{border-collapse:collapse;width:100%}td,th{padding:.5rem;text-align:left;border-bottom:1px solid #ccd5dd;overflow-wrap:anywhere}summary{cursor:pointer}code{font-size:.85em}</style><h1>Runtime inventory</h1>')
    [void]$html.AppendLine("<p>$($files.Count) files &middot; $totalBytes bytes</p>")
    if ($report.missingPayloads.Count) {
        [void]$html.AppendLine('<h2>Missing files listed in import manifests</h2><ul>')
        foreach ($path in $report.missingPayloads) { [void]$html.AppendLine("<li>$(Encode $path)</li>") }
        [void]$html.AppendLine('</ul>')
    }
    foreach ($vendor in @($files | ForEach-Object { $_.vendor } | Sort-Object -Unique)) {
        [void]$html.AppendLine("<h2>$(Encode $vendor)</h2><table><tr><th>File and provenance</th><th>Version</th><th>Bytes</th><th>Integrity</th></tr>")
        foreach ($file in $files | Where-Object { $_.vendor -eq $vendor }) {
            [void]$html.AppendLine("<tr><td><details><summary>$(Encode $file.path)</summary><p>SHA-256 <code>$(Encode $file.sha256)</code></p><p>$(Encode $file.sourceUrl)</p><p>$(Encode $file.license)</p></details></td><td>$(Encode $file.version)</td><td>$($file.sizeBytes)</td><td>$(Encode $file.provenance)</td></tr>")
        }
        [void]$html.AppendLine('</table>')
    }
    $overviewPath = $OutputPath + '.html'
    [IO.File]::WriteAllText($overviewPath, $html.ToString(), [Text.UTF8Encoding]::new($false))
    Write-Host "Local overview: $overviewPath"
    if (-not $NoOpen) { Start-Process -FilePath $overviewPath }
} elseif (-not $NoOpen) {
    Start-Process notepad.exe -ArgumentList ('"' + $OutputPath + '"')
}
