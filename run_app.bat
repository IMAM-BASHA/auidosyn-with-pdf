@echo off
title Audio-PDF Synchronization Tool
echo.
echo ================================================================
echo                Audio-PDF Synchronization Tool
echo ================================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.7+ from https://python.org
    echo.
    pause
    exit /b 1
)

REM Check if main application exists
if not exist "main_app.py" (
    echo ERROR: main_app.py not found in current directory
    echo Please make sure you're running this from the correct folder
    echo.
    pause
    exit /b 1
)

echo Starting application...
echo.

REM Run the application
python main_app.py

REM If application exits with error
if %errorlevel% neq 0 (
    echo.
    echo Application exited with error code %errorlevel%
    echo.
    echo Troubleshooting:
    echo 1. Try running: python setup.py
    echo 2. Check that all dependencies are installed
    echo 3. Make sure you have sufficient permissions
    echo.
)

pause