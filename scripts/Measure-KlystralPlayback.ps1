[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Build,
    [Parameter(Mandatory)][string]$Media,
    [Parameter(Mandatory)][string]$SourceRoot,
    [Parameter(Mandatory)][string]$Output,
    [ValidateRange(5,180)][int]$Seconds = 30
)
$ErrorActionPreference = 'Stop'
$clip = (Resolve-Path -LiteralPath $Media).Path
$runner = (Get-Item -LiteralPath (Join-Path $Build 'veyra_presentation_pacing_tests.exe')).FullName
$analyzer = (Get-Item -LiteralPath (Join-Path $SourceRoot 'scripts/acceptance/analyze-frame-pacing.py')).FullName
# A unique directory keeps failed or interrupted runs apart from later measurements.
$run = New-Item -ItemType Directory -Force -Path (Join-Path $Output ([Guid]::NewGuid().ToString('N')))
$receipt = [ordered]@{
    schema = 'org.klystral.pacing-benchmark/1'
    startedUtc = [DateTime]::UtcNow.ToString('o')
    clipSha256 = (Get-FileHash -LiteralPath $clip).Hash
    runnerSha256 = (Get-FileHash -LiteralPath $runner).Hash
    adapters = @(Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion)
    cpu = @(Get-CimInstance Win32_Processor | ForEach-Object Name)
    osBuild = (Get-CimInstance Win32_OperatingSystem).BuildNumber
    seconds = $Seconds
    mode = -1
    sync = 0
    multiplier = 1
    scenario = 'normal'
}
$systemJson = $receipt | ConvertTo-Json -Depth 4
[IO.File]::WriteAllText((Join-Path $run 'system.json'), $systemJson, [Text.UTF8Encoding]::new($false))
$case = New-Item -ItemType Directory -Path (Join-Path $run 'baseline')
$arguments = @($clip,$case.FullName,-1,0,1,$Seconds,'normal') | ForEach-Object { '"'+$_+'"' }
$process = Start-Process -FilePath $runner -WorkingDirectory (Split-Path $runner) -ArgumentList $arguments -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $case 'result.txt') -RedirectStandardError (Join-Path $case 'stderr.txt')
$null = $process.Handle
if (-not $process.WaitForExit(240000)) {
    $process.Kill()
    throw "Pacing benchmark timed out. Evidence: $run"
}
if ($process.ExitCode -ne 0) { throw "Pacing benchmark failed. Evidence: $run" }
& python $analyzer $run.FullName
if ($LASTEXITCODE -ne 0) { throw "Could not summarize the run: $run" }
Write-Host "Benchmark results: $run"
