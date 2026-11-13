@echo off
chcp 65001 >nul
REM ==============================================================================
REM AstroSage — One-Click Launcher (Windows)
REM ==============================================================================
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%"

set "PY_EXEC=%SCRIPT_DIR%AstroSage-Web-S2S\backend\venv\Scripts\python.exe"
if exist "%PY_EXEC%" (
    cd /d "%SCRIPT_DIR%AstroSage-Web-S2S\backend"
    start "" "%PY_EXEC%" -m uvicorn server:app --host 127.0.0.1 --port 8000
    timeout /t 2 >nul
    start http://127.0.0.1:8000
) else (
    call "%SCRIPT_DIR%Install-AstroSage.bat"
)
