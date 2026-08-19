@echo off
title MedAssist AI Unified Launcher
cd /d "%~dp0"

echo ====================================================================
echo                MedAssist AI Launcher - Windows
echo ====================================================================
echo:

:: Activate virtual environment if available
if exist "venv\Scripts\activate.bat" (
    echo [INFO] Activating virtual environment...
    call venv\Scripts\activate.bat
    goto :launch
)
if exist ".venv\Scripts\activate.bat" (
    echo [INFO] Activating virtual environment...
    call .venv\Scripts\activate.bat
    goto :launch
)
if exist "env\Scripts\activate.bat" (
    echo [INFO] Activating virtual environment...
    call env\Scripts\activate.bat
    goto :launch
)

echo [WARNING] No virtual environment found.
echo [INFO] Running setup.bat automatically to prepare environment...
echo:
call setup.bat
if %errorlevel% neq 0 (
    echo [ERROR] Environment setup failed.
    pause
    exit /b 1
)
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

:launch
echo [INFO] Launching MedAssist AI Application...
echo:
python run.py

if %errorlevel% neq 0 (
    echo:
    echo [ERROR] MedAssist AI stopped with an error.
)

pause
