@echo off
chcp 65001 >nul
REM ==============================================================================
REM AstroSage — One-Click Automated Installer & Launcher (Windows)
REM ==============================================================================
setlocal enabledelayedexpansion

echo ========================================================================
echo   ✦ Welcome to AstroSage — Standalone Planetarium & Astronomy AI
echo   ✦ Initializing One-Click Setup (Windows)...
echo ========================================================================
echo.

set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%"

where python >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Python 3 was not found in PATH.
    echo Please install Python from https://python.org (make sure to check "Add Python to PATH").
    pause
    exit /b 1
)

set "VENV_DIR=%SCRIPT_DIR%AstroSage-Web-S2S\backend\venv"
if not exist "%VENV_DIR%" (
    echo ▶ Creating virtual environment at %VENV_DIR%...
    python -m venv "%VENV_DIR%"
)

set "PY_EXEC=%VENV_DIR%\Scripts\python.exe"
set "PIP_EXEC=%VENV_DIR%\Scripts\pip.exe"

echo ▶ Installing Python dependencies...
"%PIP_EXEC%" install --upgrade pip --quiet
"%PIP_EXEC%" install -r "%SCRIPT_DIR%AstroSage-Web-S2S\backend\requirements-windows.txt" --quiet

set "KOKORO_DIR=%SCRIPT_DIR%AstroSage-Web-S2S\backend"
set "ONNX_FILE=%KOKORO_DIR%\kokoro-v1.0.onnx"
set "VOICES_FILE=%KOKORO_DIR%\voices-v1.0.bin"
set "VAD_FILE=%KOKORO_DIR%\models\silero_vad.onnx"

if not exist "%KOKORO_DIR%\models" mkdir "%KOKORO_DIR%\models"

if not exist "%ONNX_FILE%" (
    echo ▶ Downloading Kokoro neural voice model (kokoro-v1.0.onnx, ~325MB)...
    curl -L "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx" -o "%ONNX_FILE%"
)

if not exist "%VOICES_FILE%" (
    echo ▶ Downloading Kokoro voices archive (voices-v1.0.bin, ~28MB)...
    curl -L "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin" -o "%VOICES_FILE%"
)

if not exist "%VAD_FILE%" (
    echo ▶ Downloading Silero VAD voice activity model...
    curl -L "https://github.com/snakers4/silero-vad/raw/master/src/silero_vad/data/silero_vad.onnx" -o "%VAD_FILE%"
)

if not exist "%SCRIPT_DIR%AstroSage-Web-S2S\frontend\dist\index.html" (
    echo ▶ Building frontend SPA...
    cd /d "%SCRIPT_DIR%AstroSage-Web-S2S\frontend"
    where npm >nul 2>&1
    if %ERRORLEVEL% EQU 0 (
        call npm install --quiet
        call npm run build
    )
    cd /d "%SCRIPT_DIR%"
)

echo.
echo ========================================================================
echo   ✦ AstroSage setup complete! Launching experience...
echo ========================================================================
echo.

cd /d "%SCRIPT_DIR%AstroSage-Web-S2S\backend"
start "" "%PY_EXEC%" -m uvicorn server:app --host 127.0.0.1 --port 8000
timeout /t 3 >nul
start http://127.0.0.1:8000

echo AstroSage is running at http://127.0.0.1:8000
pause
