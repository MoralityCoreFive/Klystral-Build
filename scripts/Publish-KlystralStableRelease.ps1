[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})$')]
    [string]$Version,

    [Parameter(Mandatory = $true)]
    [string]$ArtifactDirectory,

    [Parameter(Mandatory = $true)]
    [string]$PackageTool,

    [Parameter(Mandatory = $true)]
    [string]$PrivateKeyPath,

    [string]$Repository = 'MoralityCoreFive/Klystral-Build',
    [string]$OpenSslPath = '',
    [string]$PublicKeyPath = (Join-Path $PSScriptRoot '..\KLYSTRAL-UPDATE-PUBLIC-KEY.txt')
)

$ErrorActionPreference = 'Stop'

function Resolve-ExistingFile([string]$Path, [string]$Label) {
    $resolved = (Resolve-Path -LiteralPath $Path -ErrorAction Stop).Path
    if (-not (Test-Path -LiteralPath $resolved -PathType Leaf)) { throw "$Label is not a file: $resolved" }
    return $resolved
}

$artifactRoot = (Resolve-Path -LiteralPath $ArtifactDirectory -ErrorAction Stop).Path
$packageToolPath = Resolve-ExistingFile $PackageTool 'Portable update packager'
$keyPath = Resolve-ExistingFile $PrivateKeyPath 'Offline Ed25519 private key'
if ([string]::IsNullOrWhiteSpace($OpenSslPath)) {
    $opensslCandidates = @(
        'C:\Program Files\OpenSSL\bin\openssl.exe',
        'C:\Program Files\Git\mingw64\bin\openssl.exe',
        'C:\Program Files\Git\usr\bin\openssl.exe'
    )
    $OpenSslPath = $opensslCandidates | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
    if (-not $OpenSslPath) {
        $opensslCommand = Get-Command openssl.exe -ErrorAction SilentlyContinue
        if ($opensslCommand) { $OpenSslPath = $opensslCommand.Source }
    }
    if (-not $OpenSslPath) { throw 'OpenSSL is required. Install it or pass -OpenSslPath explicitly.' }
}
$openssl = Resolve-ExistingFile $OpenSslPath 'OpenSSL executable'
$publicKeyFile = Resolve-ExistingFile $PublicKeyPath 'Klystral public key'
$updateRoot = Join-Path $artifactRoot 'update-candidates'
$updateZip = Join-Path $updateRoot "Klystral-$Version-NVIDIA-win64-portable.zip"
$manifest = Join-Path $updateRoot 'Klystral-portable-update-v1.json'
$checksums = Join-Path $artifactRoot 'SHA256SUMS.txt'
$tag = "v$Version"

if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
    throw 'GitHub CLI is required for the final upload and publish step. Install gh and complete gh auth login.'
}

if (-not (Test-Path -LiteralPath $updateZip -PathType Leaf)) { throw "Missing NVIDIA update archive: $updateZip" }
if (-not (Test-Path -LiteralPath $checksums -PathType Leaf)) { throw "Missing package checksums: $checksums" }
$expectedHash = (Get-FileHash -LiteralPath $updateZip -Algorithm SHA256).Hash.ToLowerInvariant()
$checksumText = [IO.File]::ReadAllText($checksums)
if ($checksumText -notmatch ("(?m)^" + [regex]::Escape($expectedHash) + "\s+" + [regex]::Escape([IO.Path]::GetFileName($updateZip)) + "\s*$")) {
    throw 'The NVIDIA update archive is not covered by SHA256SUMS.txt'
}

$expectedPublicKey = ([IO.File]::ReadAllText($publicKeyFile)).Trim()
if ($expectedPublicKey -notmatch '^[0-9a-f]{64}$') { throw 'The embedded Klystral public key is invalid' }
$scratch = Join-Path ([IO.Path]::GetTempPath()) ("klystral-update-sign-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $scratch | Out-Null
try {
    $publicDerPath = Join-Path $scratch 'update-public.der'
    & $openssl pkey -in $keyPath -pubout -outform DER -out $publicDerPath
    if ($LASTEXITCODE -ne 0) { throw 'OpenSSL could not read the offline signing key' }
    $publicDer = [IO.File]::ReadAllBytes($publicDerPath)
    if ($publicDer.Length -ne 44 -or [Convert]::ToHexString([byte[]]$publicDer[0..11]).ToLowerInvariant() -cne '302a300506032b6570032100') {
        throw 'The offline key must be an Ed25519 private key'
    }
    $derivedPublicKey = [Convert]::ToHexString([byte[]]$publicDer[12..43]).ToLowerInvariant()
    if ($derivedPublicKey -cne $expectedPublicKey) {
        throw 'The offline private key does not match KLYSTRAL-UPDATE-PUBLIC-KEY.txt'
    }

    $signedOutput = Join-Path $scratch 'signed-feed'
    New-Item -ItemType Directory -Path $signedOutput | Out-Null
    python $packageToolPath sign --version $Version --package "NVIDIA=$updateZip" --key $keyPath --openssl $openssl --output $signedOutput
    $generatedManifest = Join-Path $signedOutput 'Klystral-portable-update-v1.json'
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $generatedManifest -PathType Leaf)) {
        throw 'Could not create the signed Klystral update manifest'
    }

    $envelope = Get-Content -LiteralPath $generatedManifest -Raw | ConvertFrom-Json
    $payloadPath = Join-Path $scratch 'update-payload.json'
    $signaturePath = Join-Path $scratch 'update-signature.bin'
    $publicPemPath = Join-Path $scratch 'update-public.pem'
    [IO.File]::WriteAllBytes($payloadPath, [Convert]::FromBase64String($envelope.payload))
    [IO.File]::WriteAllBytes($signaturePath, [Convert]::FromBase64String($envelope.signature))
    & $openssl pkey -in $keyPath -pubout -out $publicPemPath
    if ($LASTEXITCODE -ne 0) { throw 'OpenSSL could not export the matching public key' }
    & $openssl pkeyutl -verify -rawin -pubin -inkey $publicPemPath -in $payloadPath -sigfile $signaturePath
    if ($LASTEXITCODE -ne 0) { throw 'The signed update manifest failed local Ed25519 verification' }
    $feed = [IO.File]::ReadAllText($payloadPath, [Text.Encoding]::UTF8) | ConvertFrom-Json
    if ($feed.product -cne 'Klystral-portable' -or $feed.arch -cne 'windows-x64' -or
        $feed.channel -cne 'stable' -or $feed.version -cne $Version -or
        @($feed.packages).Count -ne 1 -or $feed.packages[0].flavor -cne 'NVIDIA' -or
        $feed.packages[0].asset -cne [IO.Path]::GetFileName($updateZip) -or
        $feed.packages[0].sha256 -cne $expectedHash -or
        $feed.packages[0].size -ne (Get-Item -LiteralPath $updateZip).Length) {
        throw 'Signed feed metadata does not match the NVIDIA update archive'
    }
    if (Test-Path -LiteralPath $manifest -PathType Leaf) {
        $existingManifest = [IO.File]::ReadAllBytes($manifest)
        $newManifest = [IO.File]::ReadAllBytes($generatedManifest)
        if ([Convert]::ToHexString($existingManifest) -cne [Convert]::ToHexString($newManifest)) {
            throw 'A different update manifest already exists in the artifact folder; refusing to overwrite it'
        }
    } else {
        Copy-Item -LiteralPath $generatedManifest -Destination $manifest
    }

    $releaseJson = & gh release view $tag --repo $Repository --json isDraft,isPrerelease,assets
    if ($LASTEXITCODE -ne 0) { throw "Could not read the prepared GitHub draft $tag" }
    $release = $releaseJson | ConvertFrom-Json
    if (-not $release.isDraft -or $release.isPrerelease) {
        throw 'The release must still be an unpublished, non-prerelease draft before signing'
    }
    $releaseAssets = @($release.assets | ForEach-Object { $_.name })
    foreach ($requiredAsset in @("Klystral-$Version-Windows-Standalone-NVIDIA.zip", "Klystral-$Version-NVIDIA-win64-portable.zip")) {
        if ($releaseAssets -notcontains $requiredAsset) { throw "Draft is missing expected asset: $requiredAsset" }
    }

    & gh release upload $tag $manifest --repo $Repository --clobber
    if ($LASTEXITCODE -ne 0) { throw 'Could not upload the signed update manifest' }
    $releaseJson = & gh release view $tag --repo $Repository --json isDraft,isPrerelease,assets
    if ($LASTEXITCODE -ne 0) { throw 'Could not verify release assets after manifest upload' }
    $release = $releaseJson | ConvertFrom-Json
    $releaseAssets = @($release.assets | ForEach-Object { $_.name })
    if (-not $release.isDraft -or $releaseAssets -notcontains 'Klystral-portable-update-v1.json') {
        throw 'The signed manifest is not present on the unpublished draft release'
    }

    & gh release edit $tag --repo $Repository --draft=false --prerelease=false --latest
    if ($LASTEXITCODE -ne 0) { throw 'The signed release assets were uploaded, but GitHub could not publish the draft' }
    $latestTag = & gh api "repos/$Repository/releases/latest" --jq '.tag_name'
    if ($LASTEXITCODE -ne 0 -or $latestTag.Trim() -ne $tag) { throw "GitHub latest release is not $tag" }
    Write-Host "Published $tag with its signed NVIDIA update archive and manifest."
}
finally {
    if (Test-Path -LiteralPath $scratch) { Remove-Item -LiteralPath $scratch -Recurse -Force }
}
