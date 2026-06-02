<#
.SYNOPSIS
    Build the Android APK and install it to the running emulator.
#>

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot

# ── Environment ────────────────────────────────────────────────
$env:JAVA_HOME = "C:\Program Files\Android\Android Studio\jbr"
$env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk"

$gradle = "C:\Gradle\gradle-8.7\bin\gradle.bat"
$adb = "$env:ANDROID_HOME\platform-tools\adb.exe"

if (-not (Test-Path $gradle)) {
    # Try to find gradle in PATH
    $gradle = (Get-Command gradle -ErrorAction SilentlyContinue).Source
}
if (-not $gradle) {
    Write-Host "ERROR: Gradle not found. Install to C:\Gradle\gradle-8.7" -ForegroundColor Red
    exit 1
}

# ── Check emulator ─────────────────────────────────────────────
$devices = & $adb devices 2>$null
if ($devices -notmatch "emulator.*device") {
    Write-Host "ERROR: No emulator running. Start with: .\scripts\start_e2e_env.ps1" -ForegroundColor Red
    exit 1
}

# ── Build APK ──────────────────────────────────────────────────
Write-Host "Building APK..." -ForegroundColor Yellow
Set-Location (Join-Path $projectRoot "android")

$build = & $gradle assembleDebug 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "BUILD FAILED:" -ForegroundColor Red
    $build | Select-String "error:|Error|FAILED" | ForEach-Object { Write-Host "  $_" -ForegroundColor Red }
    exit 1
}
Write-Host "  Build successful" -ForegroundColor Green

# ── Install APK ────────────────────────────────────────────────
$apk = Get-ChildItem "app\build\outputs\apk\debug\app-debug.apk" -ErrorAction SilentlyContinue
if (-not $apk) {
    Write-Host "ERROR: APK not found" -ForegroundColor Red
    exit 1
}

Write-Host "Installing APK ($([math]::Round($apk.Length/1MB, 1)) MB)..." -ForegroundColor Yellow
$install = & $adb install -r $apk.FullName 2>&1
if ($install -match "Success") {
    Write-Host "  Install successful" -ForegroundColor Green
} else {
    Write-Host "  Install failed: $install" -ForegroundColor Red
    exit 1
}

# ── Launch app ─────────────────────────────────────────────────
Write-Host "Launching app..." -ForegroundColor Yellow
& $adb shell am start -n com.packagewatcher.app/.MainActivity 2>&1 | Out-Null
Write-Host "  App launched" -ForegroundColor Green

Write-Host ""
Write-Host "Done. PackageWatcher is running on the emulator." -ForegroundColor Cyan
