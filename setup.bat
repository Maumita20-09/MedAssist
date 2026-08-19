@echo off
title MedAssist AI Environment Setup
cd /d "%~dp0"

echo ====================================================================
echo             MedAssist AI Environment Setup - Windows
echo ====================================================================
echo:

:: Detect Python 3.12 via py launcher, then fallback to python on PATH
set "PY_CMD="
where py >nul 2>nul
if %errorlevel% equ 0 (
    py -3.12 --version >nul 2>nul
    if %errorlevel% equ 0 (
        set "PY_CMD=py -3.12"
        echo [INFO] Found Python 3.12 via py launcher.
    )
)
if not defined PY_CMD (
    where python >nul 2>nul
    if %errorlevel% equ 0 (
        set "PY_CMD=python"
        echo [INFO] Using python on PATH.
    ) else (
        echo [ERROR] Python is not installed or not added to PATH.
        echo Please install Python 3.11+ from https://www.python.org/
        echo:
        pause
        exit /b 1
    )
)

:: Create virtual environment if it doesn't exist
if not exist "venv\Scripts\activate.bat" (
    echo [INFO] Creating Python virtual environment using %PY_CMD%...
    %PY_CMD% -m venv venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
    echo [SUCCESS] Virtual environment created successfully.
) else (
    echo [INFO] Virtual environment already exists.
)

:: Activate virtual environment
call venv\Scripts\activate.bat

:: Upgrade pip and install dependencies
echo:
echo [INFO] Installing required dependencies from requirements.txt...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

if %errorlevel% neq 0 (
    echo:
    echo [ERROR] Dependency installation failed. Please check error messages above.
    pause
    exit /b 1
)

:: Train ML Triage Model if needed
echo:
echo [INFO] Verifying Triage ML model...
if not exist "ml\triage_model.joblib" (
    echo [INFO] Training ML Triage model...
    python ml\train_triage_model.py
) else (
    echo [SUCCESS] ML model already exists.
)

echo:
echo ====================================================================
echo    Setup Completed Successfully!
echo    You can now launch MedAssist AI by running run.bat
echo ====================================================================
echo:
pause
