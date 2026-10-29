@echo off
setlocal
cd /d "%~dp0"
python portable_launcher.py
if errorlevel 1 (
    echo.
    echo AstroSage could not start automatically.
    echo Please make sure Python is installed and try again.
    pause
)
