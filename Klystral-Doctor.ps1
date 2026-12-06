[CmdletBinding()]
param([switch]$OpenReport, [switch]$CopyReport)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

function Add-Line([System.Collections.Generic.List[string]]$List, [string]$Text) { $List.Add($Text) }
function Test-File([string]$Path) { return (Test-Path -LiteralPath $Path -PathType Leaf) }
function Get-PeMachineLabel([string]$Path) {
    if (-not (Test-File $Path)) { return 'missing' }
    $stream = $null
    $reader = $null
    try {
        $stream = [IO.File]::Open($Path, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::ReadWrite)
        if ($stream.Length -lt 0x40) { return 'invalid PE (file too short)' }
        $reader = [IO.BinaryReader]::new($stream, [Text.Encoding]::ASCII, $true)
        if ($reader.ReadUInt16() -ne 0x5A4D) { return 'invalid PE (missing MZ signature)' }
        $stream.Position = 0x3C
        $peOffset = [int64]$reader.ReadUInt32()
        if ($peOffset -lt 0x40 -or $peOffset -gt ($stream.Length - 6)) { return 'invalid PE (header offset)' }
        $stream.Position = $peOffset
        if ($reader.ReadUInt32() -ne 0x00004550) { return 'invalid PE (missing PE signature)' }
        $machine = $reader.ReadUInt16()
        switch ($machine) {
            0x8664 { return 'x64' }
            0x014C { return 'x86' }
            default { return ('machine 0x{0:X4}' -f $machine) }
        }
    } catch {
        return ('unreadable ({0})' -f $_.Exception.GetType().Name)
    } finally {
        if ($reader) { $reader.Dispose() }
        if ($stream) { $stream.Dispose() }
    }
}
function Format-Bytes([object]$Value) {
    if ($null -eq $Value) { return 'Unknown' }
    try { return ('{0:N1} GB' -f ([double]$Value / 1GB)) } catch { return 'Unknown' }
}

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$versionFile = Join-Path $root 'current-version.txt'
if (-not (Test-Path -LiteralPath $versionFile -PathType Leaf)) { throw 'Portable version state is missing.' }
$version = (Get-Content -LiteralPath $versionFile -TotalCount 1).Trim()
if ($version -notmatch '^(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})$') { throw 'Portable version state is invalid.' }
$versionRoot = Join-Path $root "versions\$version"
$report = [System.Collections.Generic.List[string]]::new()
$report.Add('KLYSTRAL DOCTOR — LOCAL SYSTEM REPORT')
$report.Add(('Created UTC: ' + [DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ssZ')))
$report.Add('')

try {
    $os = Get-CimInstance Win32_OperatingSystem
    $cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
    $cs = Get-CimInstance Win32_ComputerSystem
    $gpus = @(Get-CimInstance Win32_VideoController | Sort-Object Name -Unique)
    $report.Add('[SYSTEM]')
    $report.Add("OS: $($os.Caption) ($($os.Version), build $($os.BuildNumber))")
    $report.Add("CPU: $($cpu.Name)")
    $report.Add("Memory: $(Format-Bytes $cs.TotalPhysicalMemory)")
    $report.Add("Architecture: $env:PROCESSOR_ARCHITECTURE")
    $report.Add('')
    $report.Add('[GRAPHICS ADAPTERS]')
    foreach ($gpu in $gpus) {
        $ram = if ($gpu.AdapterRAM) { Format-Bytes $gpu.AdapterRAM } else { 'Unknown (WMI 32-bit limit or unavailable)' }
        $report.Add("GPU: $($gpu.Name)")
        $report.Add("  Driver: $($gpu.DriverVersion) | Date: $($gpu.DriverDate)")
        $report.Add("  Reported VRAM: $ram")
        $report.Add("  Video mode: $($gpu.VideoModeDescription)")
        $report.Add("  PNP: $($gpu.PNPDeviceID)")
    }
} catch {
    $report.Add('[SYSTEM] Could not read all CIM hardware details: ' + $_.Exception.Message)
}

$report.Add('')
$report.Add('[KLYSTRAL PACKAGE CHECK]')
$checks = [System.Collections.Generic.List[object]]::new()
$checks.Add([pscustomobject]@{ Name='Klystral launcher'; Path=(Join-Path $root 'Klystral.exe') })
$checks.Add([pscustomobject]@{ Name='Main player'; Path=(Join-Path $versionRoot 'Klystral.Player.exe') })
$checks.Add([pscustomobject]@{ Name='Qt platform plugin'; Path=(Join-Path $versionRoot 'platforms\qwindows.dll') })
$checks.Add([pscustomobject]@{ Name='FFmpeg avcodec'; Path=(Join-Path $versionRoot 'avcodec-63.dll') })
$checks.Add([pscustomobject]@{ Name='FFmpeg avformat'; Path=(Join-Path $versionRoot 'avformat-63.dll') })
$checks.Add([pscustomobject]@{ Name='FFmpeg avutil'; Path=(Join-Path $versionRoot 'avutil-61.dll') })
$checks.Add([pscustomobject]@{ Name='FFmpeg swscale'; Path=(Join-Path $versionRoot 'swscale-10.dll') })
$checks.Add([pscustomobject]@{ Name='OpenSSL crypto runtime'; Path=(Join-Path $versionRoot 'libcrypto-3-x64.dll') })
$checks.Add([pscustomobject]@{ Name='OpenSSL TLS runtime'; Path=(Join-Path $versionRoot 'libssl-3-x64.dll') })
$checks.Add([pscustomobject]@{ Name='Portable marker'; Path=(Join-Path $root 'portable-package.txt') })
$checks.Add([pscustomobject]@{ Name='Version state'; Path=(Join-Path $root 'current-version.txt') })
$nvidiaRuntime = Join-Path $root 'runtime_local\nvidia'
$nvidiaVfxRuntime = Join-Path $root 'runtime_local\nvidia-vfg'
$rifeRuntime = Join-Path $versionRoot 'runtime\rife'
$checks.Add([pscustomobject]@{ Name='Klystral NGX identity'; Path=(Join-Path $root 'runtime_local\config\ngx-local.json') })
$checks.Add([pscustomobject]@{ Name='DLSS Super Resolution runtime'; Path=(Join-Path $nvidiaRuntime 'nvngx_dlss.dll') })
$checks.Add([pscustomobject]@{ Name='DLSS Frame Generation runtime'; Path=(Join-Path $nvidiaRuntime 'nvngx_dlssg.dll') })
$checks.Add([pscustomobject]@{ Name='RTX Video HDR runtime'; Path=(Join-Path $nvidiaRuntime 'nvngx_truehdr.dll') })
$checks.Add([pscustomobject]@{ Name='RTX Video SR runtime'; Path=(Join-Path $nvidiaRuntime 'nvngx_vsr.dll') })
$checks.Add([pscustomobject]@{ Name='NVIDIA VFG runtime'; Path=(Join-Path $nvidiaVfxRuntime 'nvVFXVideoFrameGeneration.dll') })
$checks.Add([pscustomobject]@{ Name='RIFE DirectML runtime'; Path=(Join-Path $rifeRuntime 'onnxruntime.dll') })
$checks.Add([pscustomobject]@{ Name='RIFE 4.26 model'; Path=(Join-Path $rifeRuntime 'rife_v4.26_fp16.onnx') })
$shaderCount = 0
$shaderRoot = Join-Path $versionRoot 'shaders'
if (Test-Path -LiteralPath $shaderRoot -PathType Container) { $shaderCount = @(Get-ChildItem $shaderRoot -Filter *.dxil -Recurse -File).Count }
foreach ($check in $checks) {
    $ok = Test-File $check.Path
    $relativePath = if ($check.Path.StartsWith($root, [StringComparison]::OrdinalIgnoreCase)) {
        $check.Path.Substring($root.Length).TrimStart('\')
    } else {
        $check.Name
    }
    $report.Add(('{0}: {1} [{2}]' -f $check.Name, $(if ($ok) {'OK'} else {'MISSING'}), $relativePath))
}

$report.Add('')
$report.Add('[CORE BINARY ARCHITECTURE]')
$coreIssues = 0
$coreBinaries = @(
    [pscustomobject]@{ Name='Klystral launcher'; Path=(Join-Path $root 'Klystral.exe') },
    [pscustomobject]@{ Name='Main player'; Path=(Join-Path $versionRoot 'Klystral.Player.exe') },
    [pscustomobject]@{ Name='Qt platform plugin'; Path=(Join-Path $versionRoot 'platforms\qwindows.dll') },
    [pscustomobject]@{ Name='FFmpeg avcodec'; Path=(Join-Path $versionRoot 'avcodec-63.dll') },
    [pscustomobject]@{ Name='FFmpeg avformat'; Path=(Join-Path $versionRoot 'avformat-63.dll') },
    [pscustomobject]@{ Name='FFmpeg avutil'; Path=(Join-Path $versionRoot 'avutil-61.dll') },
    [pscustomobject]@{ Name='FFmpeg swscale'; Path=(Join-Path $versionRoot 'swscale-10.dll') },
    [pscustomobject]@{ Name='OpenSSL crypto'; Path=(Join-Path $versionRoot 'libcrypto-3-x64.dll') },
    [pscustomobject]@{ Name='OpenSSL TLS'; Path=(Join-Path $versionRoot 'libssl-3-x64.dll') }
)
foreach ($binary in $coreBinaries) {
    $machine = Get-PeMachineLabel $binary.Path
    $relativePath = $binary.Path.Substring($root.Length).TrimStart('\')
    $status = if ($machine -eq 'x64') { 'OK' } elseif ($machine -eq 'missing') { 'MISSING' } else { 'INCOMPATIBLE: ' + $machine }
    if ($machine -ne 'x64') { $coreIssues++ }
    $report.Add(('{0}: {1} [{2}]' -f $binary.Name, $status, $relativePath))
}
if ($coreIssues -gt 0) {
    $report.Add('Action: Re-extract the complete official portable ZIP into a fresh folder and keep the shipped DLLs together; do not mix files from different releases.')
}

$report.Add('')
$report.Add('[OPTIONAL NVIDIA RUNTIME ARCHITECTURE]')
$nvidiaRuntimeIssues = 0
$nvidiaRuntimeBinaries = @(
    [pscustomobject]@{ Name='DLSS Super Resolution'; Path=(Join-Path $nvidiaRuntime 'nvngx_dlss.dll') },
    [pscustomobject]@{ Name='DLSS Frame Generation'; Path=(Join-Path $nvidiaRuntime 'nvngx_dlssg.dll') },
    [pscustomobject]@{ Name='NVIDIA NR'; Path=(Join-Path $nvidiaRuntime 'nvngx_dlssnr.dll') },
    [pscustomobject]@{ Name='NVIDIA NR original runtime'; Path=(Join-Path $nvidiaRuntime 'nr-original\nvngx_dlssnr.dll') },
    [pscustomobject]@{ Name='NVIDIA NR Ampere runtime'; Path=(Join-Path $nvidiaRuntime 'nr-ampere\nvngx_dlssnr.dll') },
    [pscustomobject]@{ Name='RTX Video HDR'; Path=(Join-Path $nvidiaRuntime 'nvngx_truehdr.dll') },
    [pscustomobject]@{ Name='RTX Video SR'; Path=(Join-Path $nvidiaRuntime 'nvngx_vsr.dll') },
    [pscustomobject]@{ Name='NVIDIA Video Frame Generation'; Path=(Join-Path $nvidiaVfxRuntime 'nvVFXVideoFrameGeneration.dll') }
)
foreach ($binary in $nvidiaRuntimeBinaries) {
    $machine = Get-PeMachineLabel $binary.Path
    $relativePath = $binary.Path.Substring($root.Length).TrimStart('\')
    $status = if ($machine -eq 'x64') { 'x64; ready for runtime initialization' }
              elseif ($machine -eq 'missing') { 'not installed; this effect remains unavailable' }
              else { 'INCOMPATIBLE: ' + $machine }
    if ($machine -ne 'x64' -and $machine -ne 'missing') { $nvidiaRuntimeIssues++ }
    $report.Add(('{0}: {1} [{2}]' -f $binary.Name, $status, $relativePath))
}
if ($nvidiaRuntimeIssues -gt 0) {
    $report.Add('Action: Replace incompatible runtime files with matching x64 files from an authorized vendor package, keeping companion files together.')
}

$ngxIdentityPath = Join-Path $root 'runtime_local\config\ngx-local.json'
$ngxIdentityStatus = 'MISSING'
if (Test-File $ngxIdentityPath) {
    try {
        $ngxIdentity = Get-Content -LiteralPath $ngxIdentityPath -Raw | ConvertFrom-Json
        $validProject = -not [string]::IsNullOrWhiteSpace([string]$ngxIdentity.ngxProjectId)
        $validEngine = -not [string]::IsNullOrWhiteSpace([string]$ngxIdentity.engineVersion)
        $ngxIdentityStatus = if ($validProject -and $validEngine) { 'VALID' } else { 'INVALID: required identity fields are missing' }
    } catch {
        $ngxIdentityStatus = 'INVALID: could not parse JSON'
    }
}
$report.Add(('Klystral NGX identity: {0} [runtime_local\config\ngx-local.json]' -f $ngxIdentityStatus))

$report.Add("Compiled DXIL shaders: $shaderCount")
$packageFlavor = 'MISSING'
$markerPath = Join-Path $root 'portable-package.txt'
if (Test-File $markerPath) {
    $packageFlavor = 'INVALID'
    try {
        $markerText = [Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes($markerPath))
        $markerMatch = [regex]::Match($markerText, '\AKLYSTRAL_PORTABLE_V1\r?\n(NVIDIA|AMD|GENERIC)\r?\n\z')
        if ($markerMatch.Success) { $packageFlavor = $markerMatch.Groups[1].Value }
    } catch {
        $packageFlavor = 'UNREADABLE'
    }
}
$markerStatus = switch ($packageFlavor) {
    'MISSING' { 'MISSING' }
    'INVALID' { 'INVALID' }
    'UNREADABLE' { 'UNREADABLE' }
    default { 'VALID (' + $packageFlavor + ')' }
}
$report.Add(('Portable package marker: ' + $markerStatus))
$report.Add('')
$report.Add('[IMPORTANT LIMITS]')
$report.Add('PE checks inspect headers and JSON fields only; they do not load vendor DLLs or confirm GPU compatibility. Klystral verifies actual initialization when an effect is enabled.')
$report.Add('AMD-only options still require supported AMD hardware and driver components; Intel XeSS live-capture limits also remain in effect.')
$report.Add('No hardware benchmark or GPU image-quality test is performed by this report.')
$report.Add('This report is generated locally. Klystral Doctor does not upload or transmit it.')

$target = Join-Path $env:LOCALAPPDATA 'Klystral\diagnostics'
try { New-Item -ItemType Directory -Force -Path $target | Out-Null } catch { $target = $env:TEMP }
$reportPath = Join-Path $target ('Klystral-Doctor-' + [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss') + '.txt')
$report | Set-Content -LiteralPath $reportPath -Encoding utf8
Write-Host "Report saved: $reportPath"
if ($CopyReport) {
    try { $report -join [Environment]::NewLine | Set-Clipboard; Write-Host 'Report copied to clipboard.' }
    catch { Write-Warning 'Clipboard is not available in this session.' }
}
if ($OpenReport) { Start-Process notepad.exe -ArgumentList @($reportPath) }
