param(
    [string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot),
    [string]$DataDir = "data",
    [string]$PythonExe = "python",
    [string]$LogDir = "output_data_update_logs"
)

$ErrorActionPreference = "Stop"
$resolvedProjectRoot = (Resolve-Path $ProjectRoot).Path
$resolvedLogDir = Join-Path $resolvedProjectRoot $LogDir
New-Item -ItemType Directory -Force -Path $resolvedLogDir | Out-Null

$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$logPath = Join-Path $resolvedLogDir "daily_update_$timestamp.log"

Set-Location $resolvedProjectRoot
& $PythonExe -m quantpilot update-dataset --data-dir $DataDir *>&1 | Out-File -FilePath $logPath -Encoding utf8
exit $LASTEXITCODE
