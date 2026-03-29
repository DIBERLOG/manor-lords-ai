$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $root '.venv\Scripts\python.exe'
$customIcon = Join-Path $root 'assets\custom_icon.ico'
$icon = if (Test-Path $customIcon) { $customIcon } else { Join-Path $root 'assets\manor_ai.ico' }

if (-not (Test-Path $python)) {
    throw 'Create the virtual environment first: python -m venv .venv'
}

& $python -m pip show pyinstaller *> $null
if ($LASTEXITCODE -ne 0) {
    & $python -m pip install pyinstaller
}

$dist = Join-Path $root 'dist'
if (Test-Path $dist) {
    Remove-Item $dist -Recurse -Force
}

& $python -m PyInstaller `
    --noconfirm `
    --clean `
    --windowed `
    --onefile `
    --name ManorLordsAI `
    --paths $root `
    --icon $icon `
    manor_ai_gui.py

Copy-Item (Join-Path $root 'config.json') (Join-Path $dist 'config.json') -Force
Copy-Item (Join-Path $root 'config.example.json') (Join-Path $dist 'config.example.json') -Force
