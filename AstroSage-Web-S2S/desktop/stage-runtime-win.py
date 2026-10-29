"""Stage relocatable offline runtime assets into the Windows release bundle."""
from pathlib import Path
import shutil, os, json

ROOT = Path(__file__).resolve().parents[1]
WIN_APP = ROOT / 'desktop' / 'release' / 'AstroSage-win32-x64'
RESOURCES = WIN_APP / 'resources'
OUT = RESOURCES / 'runtime'

def link_or_copy(src: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        return
    try:
        os.link(src, dst)
    except Exception:
        shutil.copy2(src, dst)

def link_or_copy_tree(src: Path, dst: Path):
    dst.mkdir(parents=True, exist_ok=True)
    for root, dirs, files in os.walk(src):
        rel_root = Path(root).relative_to(src)
        target_dir = dst / rel_root
        target_dir.mkdir(parents=True, exist_ok=True)
        for f in files:
            if f == '.DS_Store' or f.endswith('.pyc'):
                continue
            s_file = Path(root) / f
            t_file = target_dir / f
            link_or_copy(s_file, t_file)

print('Staging Windows runtime into:', OUT, flush=True)
OUT.mkdir(parents=True, exist_ok=True)

# 1. Backend source & speech synthesis models
backend = OUT / 'backend'
backend.mkdir(exist_ok=True)
for file in (ROOT / 'backend').glob('*.py'):
    shutil.copy2(file, backend / file.name)
for name in ['services', 'visuals', 'models', 'tools', 'trivia']:
    shutil.copytree(ROOT / 'backend' / name, backend / name, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__', '.DS_Store'))
if (ROOT / 'backend' / 'requirements-windows.txt').exists():
    shutil.copy2(ROOT / 'backend' / 'requirements-windows.txt', backend / 'requirements-windows.txt')
for name in ['kokoro-v1.0.onnx', 'voices-v1.0.bin']:
    src_file = ROOT / 'backend' / name
    if src_file.exists():
        link_or_copy(src_file, backend / name)

# 2. Production Frontend
shutil.copytree(ROOT / 'frontend' / 'dist', OUT / 'frontend', dirs_exist_ok=True)

# 3. Local Ollama Models (astrosage:8b)
models = Path.home() / '.ollama' / 'models'
manifest_rel = Path('manifests/registry.ollama.ai/library/astrosage/8b')
if (models / manifest_rel).exists():
    manifest = json.loads((models / manifest_rel).read_text())
    (OUT / 'models' / manifest_rel).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(models / manifest_rel, OUT / 'models' / manifest_rel)
    (OUT / 'models' / 'blobs').mkdir(parents=True, exist_ok=True)
    for item in [manifest['config'], *manifest['layers']]:
        name = item['digest'].replace(':', '-')
        target = OUT / 'models' / 'blobs' / name
        link_or_copy(models / 'blobs' / name, target)

# 4. Whisper Speech Model
runtime_mac_whisper = ROOT / 'desktop' / 'runtime' / 'whisper'
if runtime_mac_whisper.exists():
    link_or_copy_tree(runtime_mac_whisper, OUT / 'whisper')

# 5. Ollama Windows executable
ollama_win_src = ROOT.parent / 'AstroSagePortable' / 'cross_platform_portable' / 'app' / 'runtime' / 'ollama.exe'
if not ollama_win_src.exists():
    ollama_win_src = ROOT / 'desktop' / 'runtime' / 'ollama' / 'ollama.exe'

ollama_dir = OUT / 'ollama'
ollama_dir.mkdir(parents=True, exist_ok=True)
if ollama_win_src.exists():
    link_or_copy(ollama_win_src, ollama_dir / 'ollama.exe')
    print('Bundled Ollama Windows binary:', ollama_dir / 'ollama.exe', flush=True)

# 6. Windows Launchers and Setup Scripts
start_bat = WIN_APP / 'Start-AstroSage.bat'
start_bat.write_text(r"""@echo off
setlocal
cd /d "%~dp0"
title AstroSage - Planetarium & Trivia

echo ===================================================
echo             AstroSage Windows Launcher
echo ===================================================
echo.

set "LOCAL_PYTHON=%~dp0resources\runtime\python\python.exe"
set "LOCAL_VENV_PYTHON=%~dp0resources\runtime\python\venv\Scripts\python.exe"

if exist "%LOCAL_PYTHON%" (
    echo [OK] Using bundled Python runtime.
) else if exist "%LOCAL_VENV_PYTHON%" (
    echo [OK] Using local virtual environment Python.
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo [WARNING] Python was not found in your system PATH.
        echo AstroSage backend requires Python 3.10+ to run local speech and models.
        echo Please run 'Install-Dependencies.bat' or install Python from https://www.python.org/
        echo.
        pause
    ) else (
        echo [OK] Found system Python.
    )
)

if exist "%~dp0resources\runtime\ollama\ollama.exe" (
    echo [OK] Bundled Ollama Windows binary ready.
)

echo Starting AstroSage...
start "" "%~dp0AstroSage.exe"
exit /b 0
""")

install_bat = WIN_APP / 'Install-Dependencies.bat'
install_bat.write_text(r"""@echo off
setlocal
cd /d "%~dp0"
title AstroSage - Windows Dependency Setup

echo ===================================================
echo         AstroSage Windows Dependency Setup
echo ===================================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in your PATH.
    echo Please install Python 3.10 or newer from https://www.python.org/
    echo Make sure to check "Add Python to PATH" during installation.
    echo.
    pause
    exit /b 1
)

echo [1/3] Python found:
python --version

set "BACKEND_DIR=%~dp0resources\runtime\backend"
set "REQ_FILE=%BACKEND_DIR%\requirements-windows.txt"

if not exist "%REQ_FILE%" (
    echo [ERROR] Requirements file not found at %REQ_FILE%
    pause
    exit /b 1
)

echo.
echo [2/3] Installing AstroSage backend Python dependencies...
python -m pip install --upgrade pip
python -m pip install -r "%REQ_FILE%"
if errorlevel 1 (
    echo.
    echo [ERROR] Package installation failed. Please check your internet connection and try again.
    pause
    exit /b 1
)

echo.
echo [3/3] Dependencies installed successfully!
echo You can now launch AstroSage by double-clicking 'Start-AstroSage.bat' or 'AstroSage.exe'.
echo.
pause
exit /b 0
""")

readme_txt = WIN_APP / 'README-Windows.txt'
readme_txt.write_text("""========================================================================
                      AstroSage for Windows (x64)
           Interactive AI Planetarium & Daily Discovery Trivia
========================================================================

Welcome to AstroSage!

REQUIREMENTS:
- Windows 10 or Windows 11 (64-bit)
- Python 3.10 or newer (ensure "Add Python to PATH" is checked during install)
- Microphone access (for spoken voice trivia and conversational AI)

QUICK START:
1. Double-click "Install-Dependencies.bat" to install required Python packages
   (FastAPI, Uvicorn, Kokoro TTS, Faster-Whisper, SoundFile).
2. Double-click "Start-AstroSage.bat" (or "AstroSage.exe") to launch!

FEATURES:
- Interactive Trivia:
  * Timed 15-second questions starting AFTER audio question is read out.
  * Voice recognition: Answer by saying "Option 1", "Option 2", etc.
  * Deep explanations with scientific NASA/arXiv source links.
  * Unique non-repeating questions updated with daily cosmology discoveries.
  * Seamless navigation between Trivia and Interactive AI.
- Interactive AI:
  * Local private astronomy intelligence powered by astrosage:8b.
  * Ultra-realistic speech synthesis powered by Kokoro ONNX.

FILES & STRUCTURE:
- AstroSage.exe           : Main application executable
- Start-AstroSage.bat     : Recommended launcher with pre-flight checks
- Install-Dependencies.bat: One-click Python dependency installer
- resources/runtime/      : Bundled models, Ollama engine, backend and frontend
========================================================================
""")

print('Windows runtime and launch scripts successfully staged!', flush=True)
