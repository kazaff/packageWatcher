<#
.SYNOPSIS
    Stop all PackageWatcher E2E environment services.
#>

$ErrorActionPreference = "Continue"

Write-Host "Stopping PackageWatcher E2E environment..." -ForegroundColor Yellow

# Stop backend
Write-Host "  Stopping backend..." -ForegroundColor Gray
Get-Process -Name python -ErrorAction SilentlyContinue | Where-Object {
    $_.CommandLine -like "*uvicorn*"
} | Stop-Process -Force -ErrorAction SilentlyContinue

# Stop ffmpeg streams
Write-Host "  Stopping RTSP streams..." -ForegroundColor Gray
Get-Process -Name ffmpeg -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue

# Stop mediamtx (Docker)
Write-Host "  Stopping mediamtx..." -ForegroundColor Gray
docker stop pwatcher-rtsp 2>&1 | Out-Null

# Stop emulator (optional - keep it if you want to reuse)
$androidHome = "$env:LOCALAPPDATA\Android\Sdk"
$adb = "$androidHome\platform-tools\adb.exe"
if (Test-Path $adb) {
    Write-Host "  Stopping emulator..." -ForegroundColor Gray
    & $adb emu kill 2>&1 | Out-Null
}

Write-Host "Done. All services stopped." -ForegroundColor Green
