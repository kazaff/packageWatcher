<#
.SYNOPSIS
    Start all services for PackageWatcher local E2E environment.
.DESCRIPTION
    Starts mediamtx (Docker), ffmpeg RTSP test streams,
    FastAPI backend, and Android emulator.
#>

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot

Write-Host "========================================" -ForegroundColor Cyan
Write-Host " PackageWatcher E2E Environment Starter" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# ── 1. Docker (mediamtx) ──────────────────────────────────────
Write-Host "[1/4] Starting RTSP server (mediamtx)..." -ForegroundColor Yellow

$existing = docker ps -a --filter "name=pwatcher-rtsp" --format "{{.Status}}" 2>$null
if ($existing -match "Up") {
    Write-Host "  mediamtx already running" -ForegroundColor Green
} elseif ($existing) {
    docker start pwatcher-rtsp 2>&1 | Out-Null
    Write-Host "  mediamtx started from existing container" -ForegroundColor Green
} else {
    docker run -d --name pwatcher-rtsp -p 8554:8554 --restart unless-stopped bluenviron/mediamtx:latest 2>&1 | Out-Null
    Write-Host "  mediamtx container created and started" -ForegroundColor Green
}
Start-Sleep 2

# ── 2. ffmpeg RTSP streams ─────────────────────────────────────
Write-Host "[2/4] Starting RTSP test streams..." -ForegroundColor Yellow

# Kill old ffmpeg instances silently
Get-Process -Name ffmpeg -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep 1

cmd /c 'start /B ffmpeg -re -f lavfi -i testsrc2=size=640x360:rate=15 -c:v libx264 -preset ultrafast -tune zerolatency -rtsp_transport tcp -f rtsp rtsp://localhost:8554/station-1 > NUL 2>&1'
cmd /c 'start /B ffmpeg -re -f lavfi -i testsrc2=size=640x360:rate=15 -c:v libx264 -preset ultrafast -tune zerolatency -rtsp_transport tcp -f rtsp rtsp://localhost:8554/station-2 > NUL 2>&1'

Start-Sleep 4
$count = (Get-Process -Name ffmpeg -ErrorAction SilentlyContinue).Count
if ($count -ge 2) {
    Write-Host "  station-1 & station-2 streams started ($count ffmpeg processes)" -ForegroundColor Green
} else {
    Write-Host "  WARNING: only $count ffmpeg processes running" -ForegroundColor DarkYellow
}

# ── 3. FastAPI backend ─────────────────────────────────────────
Write-Host "[3/4] Starting PackageWatcher backend..." -ForegroundColor Yellow

# Kill old server
Get-Process -Name python -ErrorAction SilentlyContinue | Where-Object {
    $_.CommandLine -like "*uvicorn*"
} | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep 1

$env:PW_CONFIG = Join-Path $projectRoot "config.test.yaml"
Start-Process -NoNewWindow -PassThru -FilePath uv -ArgumentList @(
    "run", "uvicorn", "package_watcher.server:app",
    "--host", "0.0.0.0", "--port", "8888"
) | Out-Null

Start-Sleep 3

# Verify backend
try {
    $r = uv run python -c "import httpx; r=httpx.get('http://127.0.0.1:8888/api/stations', timeout=3); print(r.status_code)" 2>$null
    if ($r -eq 200) {
        Write-Host "  Backend running on http://0.0.0.0:8888" -ForegroundColor Green
    } else {
        Write-Host "  Backend started but returned status $r" -ForegroundColor DarkYellow
    }
} catch {
    Write-Host "  WARNING: could not verify backend" -ForegroundColor DarkYellow
}

# ── 4. Android emulator ────────────────────────────────────────
Write-Host "[4/4] Starting Android emulator..." -ForegroundColor Yellow

$androidHome = "$env:LOCALAPPDATA\Android\Sdk"
$emulator = "$androidHome\emulator\emulator.exe"
$adb = "$androidHome\platform-tools\adb.exe"

# Check if emulator already running
$devices = & $adb devices 2>$null
if ($devices -match "emulator.*device") {
    Write-Host "  Emulator already running" -ForegroundColor Green
} else {
    Start-Process -FilePath $emulator -ArgumentList @(
        "-avd", "pwatcher-test",
        "-no-snapshot",
        "-netdelay", "none",
        "-netspeed", "full"
    )
    Write-Host "  Emulator booting... (may take 30-60s on first launch)" -ForegroundColor DarkYellow

    # Wait for boot
    $timeout = 120
    $elapsed = 0
    while ($elapsed -lt $timeout) {
        Start-Sleep 5
        $elapsed += 5
        $d = & $adb devices 2>$null
        if ($d -match "emulator.*device") {
            Write-Host "  Emulator ready (took ${elapsed}s)" -ForegroundColor Green
            break
        }
        Write-Host "  Waiting... ${elapsed}s" -ForegroundColor Gray
    }
}

# ── Summary ────────────────────────────────────────────────────
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host " All services started!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  RTSP   : rtsp://localhost:8554/station-{1,2}"
Write-Host "  Backend: http://localhost:8888"
Write-Host "  Emulator: adb devices"
Write-Host ""
Write-Host " Next: .\scripts\build_and_install_apk.ps1" -ForegroundColor Cyan
Write-Host ""
