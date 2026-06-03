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

# Stop emulator
$androidHome = "$env:LOCALAPPDATA\Android\Sdk"
$adb = "$androidHome\platform-tools\adb.exe"

# --- Try LDPlayer shutdown first ---
$ldconsole = $null
$ldPaths = @(
    "D:\leidian\LDPlayer9\ldconsole.exe",
    "D:\LDPlayer\LDPlayer9\ldconsole.exe",
    "C:\LDPlayer\LDPlayer9\ldconsole.exe",
    "$env:ProgramFiles\ldplayer9\ldconsole.exe",
    "${env:ProgramFiles(x86)}\ldplayer9\ldconsole.exe"
)
foreach ($p in $ldPaths) {
    if (Test-Path $p) { $ldconsole = $p; break }
}

if ($ldconsole) {
    Write-Host "  Stopping LDPlayer..." -ForegroundColor Gray
    & $ldconsole quitall 2>&1 | Out-Null
    Start-Sleep 2
    Write-Host "  LDPlayer stopped" -ForegroundColor Green
} elseif (Test-Path $adb) {
    Write-Host "  Stopping AVD emulator..." -ForegroundColor Gray
    & $adb emu kill 2>&1 | Out-Null
    Write-Host "  AVD stopped" -ForegroundColor Green
} else {
    Write-Host "  No emulator tools found, skipping" -ForegroundColor Gray
}

Write-Host "Done. All services stopped." -ForegroundColor Green
