@echo off
chcp 65001 >nul
title Homelander — AI Financial Assistant for Georgia Households

echo ============================================================
echo   Homelander — AI Financial Assistant for Georgia Households
echo   Windows Launcher
echo ============================================================
echo.

:: Check if Python is available
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Python is not found in your PATH.
    echo.
    echo Please install Python 3.9+ first:
    echo   1. Download from: https://python.org
    echo   2. During installation: check "Add Python to PATH"
    echo.
    echo Then run this launcher again.
    echo.
    pause
    exit /b 1
)

echo [1/4] Python found — checking version...
python --version | find "3." >nul
if %errorlevel% neq 0 (
    echo.
    echo [WARNING] Could not determine Python version.
    echo Proceeding anyway, but Python 3.9+ is recommended.
    echo.
)

:: Create virtual environment if it doesn't exist
if not exist ".venv" (
    echo [2/4] Creating virtual environment...
    python -m venv .venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment.
        echo Please make sure Python is installed and try again.
        pause
        exit /b 1
    )
) else (
    echo [2/4] Virtual environment already exists.
)

:: Activate and install dependencies
echo.
echo [3/4] Installing dependencies...
call .venv\Scripts\activate
python -m pip install --upgrade pip >nul 2>&1
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b 1
)

:: Launch the app
echo.
echo [4/4] Starting Homelander...
echo.
echo Opening http://localhost:8508 in your default browser...
echo.
echo Press Ctrl+C to stop the server.
echo ============================================================
streamlit run src\finance_agent\app.py

echo.
echo Homelander stopped.
pause