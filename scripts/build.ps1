$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot

python -m pip install ".[dev,build]"
python -m pytest
python -m ruff check .
python scripts\build_icon.py
python -m PyInstaller --noconfirm --clean menuman.spec

Write-Host "Build concluído em dist\MenuMan\MenuMan.exe"
