#!/usr/bin/env pwsh
# Homelander — AI Financial Assistant for Georgia Households
# PowerShell Launcher (Windows)

Write-Host "============================================================"
Write-Host "  Homelander — AI Financial Assistant for Georgia Households"
Write-Host "  PowerShell Launcher"
Write-Host "============================================================"
Write-Host ""

# Check if Python is available
try {
    $pythonVersion = python --version 2>$null
    if (-not $pythonVersion) { throw }
    Write-Host "[1/4] Python found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "[ERROR] Python not found in PATH." -ForegroundColor Red
    Write-Host "Please install Python 3.9+ from https://python.org"
    Write-Host "Make sure to check 'Add Python to PATH' during installation."
    Read-Host "Press Enter to exit"
    exit 1
}

# Create virtual environment if it doesn't exist
$venvPath = Join-Path $PSScriptRoot ".venv"
if (-not (Test-Path $venvPath)) {
    Write-Host ""
    Write-Host "[2/4] Creating virtual environment..." -ForegroundColor Cyan
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[ERROR] Failed to create virtual environment." -ForegroundColor Red
        Read-Host "Press Enter to exit"
        exit 1
    }
} else {
    Write-Host ""
    Write-Host "[2/4] Virtual environment already exists." -ForegroundColor Green
}

# Activate and install dependencies
Write-Host ""
Write-Host "[3/4] Installing dependencies..." -ForegroundColor Cyan
& "$venvPath\Scripts\Activate.ps1"
python -m pip install --upgrade pip >$null 2>&1
pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] Failed to install dependencies." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

# Launch the app
Write-Host ""
Write-Host "[4/4] Starting Homelander..." -ForegroundColor Cyan
Write-Host ""
Write-Host "Opening http://localhost:8508 in your default browser..." -ForegroundColor Green
Write-Host "Press Ctrl+C to stop the server."
Write-Host "============================================================"
streamlit run src\finance_agent\app.py

Write-Host ""
Write-Host "Homelander stopped." -ForegroundColor Yellow
Read-Host "Press Enter to exit"