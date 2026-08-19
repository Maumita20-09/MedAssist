@echo off
title MedAssist AI Integration Test Suite
cd /d "%~dp0"

echo ====================================================================
echo          MedAssist AI E2E Integration Test Suite - Windows
echo ====================================================================
echo:

if exist "venv\Scripts\activate.bat" (
    echo [INFO] Activating virtual environment...
    call venv\Scripts\activate.bat
) else if exist ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
)

python test_all.py
set "TEST_EXIT=%errorlevel%"

echo:
if %TEST_EXIT% neq 0 (
    echo Tests completed with errors.
) else (
    echo All integration tests passed successfully!
)

echo:
pause
