[CmdletBinding()]
param([switch]$OpenReport, [switch]$CopyReport)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

function Add-Line([System.Collections.Generic.List[string]]$List, [string]$Text) { $List.Add($Text) }
function Test-File([string]$Path) { return (Test-Path -LiteralPath $Path -PathType Leaf) }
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
    $report.Add(('{0}: {1} [{2}]' -f $check.Name, $(if ($ok) {'OK'} else {'MISSING'}), $check.Path))
}
$report.Add("Compiled DXIL shaders: $shaderCount")
$markerOkay = $false
$markerPath = Join-Path $root 'portable-package.txt'
if (Test-File $markerPath) {
    $markerBytes = [IO.File]::ReadAllBytes($markerPath)
    $markerOkay = [Convert]::ToBase64String($markerBytes) -eq [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("KLYSTRAL_PORTABLE_V1`nGENERIC`n"))
}
$report.Add(('Generic portable marker: ' + [string]$markerOkay))
$report.Add('')
$report.Add('[IMPORTANT LIMITS]')
$report.Add('Runtime file checks show package presence only. Hardware support and successful GPU initialization are checked by Klystral when an effect is enabled.')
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
