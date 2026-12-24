$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$source = Join-Path $root "dist\ClaudeTimerHub"
$dest = Join-Path $env:LOCALAPPDATA "Programs\ClaudeTimerHub"
$exe = Join-Path $dest "ClaudeTimerHub.exe"

if (-not (Test-Path (Join-Path $source "ClaudeTimerHub.exe"))) {
    throw "Nothing to install yet. Run: python tools/build.py"
}

Get-Process -Name ClaudeTimerHub -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 1

if (Test-Path $dest) {
    Remove-Item $dest -Recurse -Force
}
New-Item -ItemType Directory -Path $dest -Force | Out-Null
Copy-Item (Join-Path $source "*") $dest -Recurse

$shell = New-Object -ComObject WScript.Shell
$shortcutPath = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Claude Timer Hub.lnk"
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $exe
$shortcut.WorkingDirectory = $dest
$shortcut.Description = "Claude Timer Hub"
$shortcut.Save()

Write-Host "Installed to $dest"
Write-Host "Start menu entry created: Claude Timer Hub"
Start-Process $exe