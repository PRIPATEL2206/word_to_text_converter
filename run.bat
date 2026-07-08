@echo off
echo ================================================
echo    Voice2Cursor - Quick Start
echo ================================================
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found in PATH
    echo Install Python 3.12+ from https://python.org
    pause
    exit /b 1
)

:: Create venv if needed
if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)

:: Activate
call .venv\Scripts\activate.bat

:: Install deps
echo Installing dependencies...
pip install -r requirements.txt -q

:: Create directories
if not exist "logs" mkdir logs
if not exist "data" mkdir data
if not exist "resources" mkdir resources

:: Copy env if needed
if not exist ".env" (
    if exist ".env.example" (
        copy .env.example .env >nul
    )
)

:: Download model
echo.
echo Downloading speech model (base)...
python scripts/install_model.py base

echo.
echo ================================================
echo    Setup Complete! Starting Voice2Cursor...
echo ================================================
echo.
echo Hotkeys:
echo   Ctrl+Alt+S = Start Listening
echo   Ctrl+Alt+X = Stop Listening
echo   Ctrl+Alt+P = Pause
echo   Ctrl+Alt+R = Resume
echo   Ctrl+Alt+M = Toggle Mode
echo.

python -m src.main
pause
