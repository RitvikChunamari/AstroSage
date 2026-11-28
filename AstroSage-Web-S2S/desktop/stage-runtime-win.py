"""Stage a complete, self-contained Windows x64 runtime into AstroSage-win32-x64."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import ssl
import subprocess
import tarfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESKTOP = ROOT / "desktop"
CACHE_DIR = DESKTOP / ".win-cache"
WIN_APP = DESKTOP / "release" / "AstroSage-win32-x64"
RESOURCES = WIN_APP / "resources"
OUT = RESOURCES / "runtime"

PBS_PYTHON_VERSION = "3.12"
PBS_URL = (
    "https://github.com/astral-sh/python-build-standalone/releases/download/20261110/"
    "cpython-3.12.16%2B20261110-x86_64-pc-windows-msvc-install_only_stripped.tar.gz"
)
OLLAMA_WIN_ZIP_URL = (
    "https://github.com/ollama/ollama/releases/download/v0.40.16/ollama-windows-amd64.zip"
)
WHISPER_CT2_REPO = "Systran/faster-whisper-small.en"
WHISPER_CT2_FILES = ("config.json", "model.bin", "tokenizer.json", "vocabulary.txt")


def ssl_context() -> ssl.SSLContext:
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


def link_or_copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        dst.unlink()
    try:
        os.link(src, dst)
    except Exception:
        shutil.copy2(src, dst)


def link_or_copy_tree(src: Path, dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        rel_root = Path(root).relative_to(src)
        target_dir = dst / rel_root
        target_dir.mkdir(parents=True, exist_ok=True)
        for fname in files:
            if fname == ".DS_Store" or fname.endswith(".pyc"):
                continue
            link_or_copy(Path(root) / fname, target_dir / fname)


def clean_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def download_file(url: str, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(dst.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "AstroSage-Builder"})
    with urllib.request.urlopen(req, context=ssl_context(), timeout=120) as resp, open(tmp, "wb") as f:
        shutil.copyfileobj(resp, f, length=1024 * 1024)
    tmp.replace(dst)


class RemoteRangeZipReader:
    """Minimal seekable HTTP Range reader to fetch non-CUDA runners from Ollama's Windows zip."""

    def __init__(self, url: str):
        self.ctx = ssl_context()
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "AstroSage-Builder"})
        with urllib.request.urlopen(req, context=self.ctx, timeout=30) as resp:
            self.url = resp.geturl()
            self.size = int(resp.headers["Content-Length"])
        self.pos = 0

    def seekable(self) -> bool:
        return True

    def seek(self, offset: int, whence: int = 0) -> int:
        if whence == 0:
            self.pos = offset
        elif whence == 1:
            self.pos += offset
        elif whence == 2:
            self.pos = self.size + offset
        return self.pos

    def tell(self) -> int:
        return self.pos

    def read(self, n: int = -1) -> bytes:
        if n == 0 or self.pos >= self.size:
            return b""
        end = self.size - 1 if n < 0 else min(self.size - 1, self.pos + n - 1)
        req = urllib.request.Request(
            self.url,
            headers={"Range": f"bytes={self.pos}-{end}", "User-Agent": "AstroSage-Builder"},
        )
        with urllib.request.urlopen(req, context=self.ctx, timeout=60) as resp:
            data = resp.read()
        self.pos += len(data)
        return data


def ensure_windows_python_cache() -> Path:
    py_cache = CACHE_DIR / "python-win64"
    marker = py_cache / "Lib" / "site-packages" / "espeakng_loader" / "espeak-ng.dll"
    req_file = ROOT / "backend" / "requirements-windows.txt"
    req_hash = hashlib.sha256(req_file.read_bytes()).hexdigest()[:16]
    stamp = py_cache / ".req-sha256"

    if (py_cache / "python.exe").exists() and marker.exists() and stamp.exists() and stamp.read_text(encoding="utf-8").strip() == req_hash:
        return py_cache

    archive = CACHE_DIR / "cpython-3.12-win64.tar.gz"
    if not archive.exists():
        print("Downloading standalone Windows Python 3.12 runtime...", flush=True)
        download_file(PBS_URL, archive)

    clean_dir(py_cache)
    with tarfile.open(archive, "r:gz") as tf:
        members = []
        for m in tf.getmembers():
            parts = Path(m.name).parts
            if len(parts) <= 1:
                continue
            m.name = str(Path(*parts[1:]))
            members.append(m)
        tf.extractall(py_cache, members=members, filter="data")

    uv_bin = shutil.which("uv")
    if not uv_bin:
        raise RuntimeError("'uv' is required to resolve and stage win_amd64 Python wheels on macOS.")

    site_packages = py_cache / "Lib" / "site-packages"
    site_packages.mkdir(parents=True, exist_ok=True)
    print("Installing win_amd64 Python packages via uv...", flush=True)
    subprocess.run(
        [
            uv_bin, "pip", "install",
            "--python-version", PBS_PYTHON_VERSION,
            "--python-platform", "windows",
            "--target", str(site_packages),
            "-r", str(req_file),
        ],
        check=True,
    )
    stamp.write_text(req_hash, encoding="utf-8")
    return py_cache


def ensure_whisper_ct2_cache() -> Path:
    whisper_cache = CACHE_DIR / "whisper-ct2"
    whisper_cache.mkdir(parents=True, exist_ok=True)
    for fname in WHISPER_CT2_FILES:
        target = whisper_cache / fname
        if target.exists() and target.stat().st_size > 0:
            continue
        url = f"https://huggingface.co/{WHISPER_CT2_REPO}/resolve/main/{fname}"
        print(f"Downloading CTranslate2 Whisper asset: {fname}...", flush=True)
        download_file(url, target)
    return whisper_cache


def ensure_ollama_win_cache() -> Path:
    ollama_cache = CACHE_DIR / "ollama-win64"
    exe = ollama_cache / "ollama.exe"
    ggml_base = ollama_cache / "lib" / "ollama" / "ggml-base.dll"
    if exe.exists() and ggml_base.exists():
        return ollama_cache

    clean_dir(ollama_cache)
    print("Downloading Ollama v0.40.16 Windows CPU + Vulkan binaries...", flush=True)
    with zipfile.ZipFile(RemoteRangeZipReader(OLLAMA_WIN_ZIP_URL)) as zf:
        for info in zf.infolist():
            if info.is_dir() or "cuda_" in info.filename:
                continue
            rel = Path(info.filename)
            if rel.is_absolute() or ".." in rel.parts:
                continue
            out_path = ollama_cache / rel
            out_path.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info, "r") as src, open(out_path, "wb") as dst:
                shutil.copyfileobj(src, dst, length=1024 * 1024)
    return ollama_cache


def verify_staged_bundle() -> None:
    required = [
        WIN_APP / "AstroSage.exe",
        RESOURCES / "app.asar",
        OUT / "backend" / "server.py",
        OUT / "backend" / "requirements-windows.txt",
        OUT / "backend" / "kokoro-v1.0.onnx",
        OUT / "backend" / "voices-v1.0.bin",
        OUT / "frontend" / "index.html",
        OUT / "models" / "manifests" / "registry.ollama.ai" / "library" / "astrosage" / "8b",
        OUT / "whisper" / "model.bin",
        OUT / "whisper" / "config.json",
        OUT / "whisper" / "tokenizer.json",
        OUT / "ollama" / "ollama.exe",
        OUT / "ollama" / "lib" / "ollama" / "ggml-base.dll",
        OUT / "python" / "python.exe",
        OUT / "python" / "vcruntime140.dll",
        OUT / "python" / "vcruntime140_1.dll",
        OUT / "python" / "msvcp140.dll",
        OUT / "python" / "msvcp140_1.dll",
        OUT / "python" / "Lib" / "site-packages" / "certifi" / "cacert.pem",
        OUT / "python" / "Lib" / "site-packages" / "espeakng_loader" / "espeak-ng.dll",
        OUT / "python" / "Lib" / "site-packages" / "ctranslate2" / "ctranslate2.dll",
        OUT / "python" / "Lib" / "site-packages" / "onnxruntime" / "capi" / "onnxruntime.dll",
        OUT / "python" / "Lib" / "site-packages" / "reportlab" / "pdfgen" / "canvas.py",
        OUT / "python" / "Lib" / "site-packages" / "qrcode" / "__init__.py",
    ]
    missing = [str(p.relative_to(WIN_APP)) for p in required if not p.exists()]
    if missing:
        raise RuntimeError(f"Windows bundle verification failed; missing: {missing}")

    if (OUT / "whisper" / "weights.npz").exists():
        raise RuntimeError("Invalid macOS MLX weights.npz present inside Windows runtime/whisper.")

    bad_native = [
        str(p)
        for p in (OUT / "python" / "Lib" / "site-packages").rglob("*")
        if p.suffix in {".so", ".dylib"}
    ]
    if bad_native:
        raise RuntimeError(f"Found non-Windows native libraries in bundled python: {bad_native[:5]}")


def write_windows_launchers() -> None:
    start_bat = WIN_APP / "Start-AstroSage.bat"
    start_bat.write_text(
        r"""@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title AstroSage - Planetarium & Trivia

echo ===================================================
echo             AstroSage Windows Launcher
echo ===================================================
echo.

set "LOCAL_PYTHON=%~dp0resources\runtime\python\python.exe"
set "LOCAL_VENV_PYTHON=%~dp0resources\runtime\python\venv\Scripts\python.exe"
set "OLLAMA_EXE=%~dp0resources\runtime\ollama\ollama.exe"
set "WHISPER_BIN=%~dp0resources\runtime\whisper\model.bin"

if exist "%LOCAL_PYTHON%" (
    echo [OK] Bundled standalone Python 3.12 runtime ready.
) else if exist "%LOCAL_VENV_PYTHON%" (
    echo [OK] Local virtual environment Python ready.
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo [WARNING] Bundled Python missing and no system Python found.
        echo Please run 'Install-Dependencies.bat' after installing Python 3.10+.
        pause
    ) else (
        echo [OK] Found system Python fallback.
    )
)

if exist "%OLLAMA_EXE%" (
    echo [OK] Bundled Ollama CPU/Vulkan engine ready.
)
if exist "%WHISPER_BIN%" (
    echo [OK] Offline CTranslate2 Whisper speech model ready.
)

echo Launching AstroSage...
start "" "%~dp0AstroSage.exe"
exit /b 0
""",
        encoding="utf-8",
    )

    install_bat = WIN_APP / "Install-Dependencies.bat"
    install_bat.write_text(
        r"""@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title AstroSage - Windows Dependency Setup

echo ===================================================
echo         AstroSage Windows Dependency Setup
echo ===================================================
echo.

set "BUNDLED_PYTHON=%~dp0resources\runtime\python\python.exe"
if exist "%BUNDLED_PYTHON%" (
    echo [OK] Standalone Windows Python is already bundled inside AstroSage!
    echo      No external Python or pip setup is needed.
    echo      Double-click AstroSage.exe or Start-AstroSage.bat to launch.
    pause
    exit /b 0
)

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in your PATH.
    echo Please install Python 3.10 or newer from https://www.python.org/
    echo Make sure to check "Add Python to PATH" during installation.
    echo.
    pause
    exit /b 1
)

set "BACKEND_DIR=%~dp0resources\runtime\backend"
set "REQ_FILE=%BACKEND_DIR%\requirements-windows.txt"
set "VENV_DIR=%~dp0resources\runtime\python"

echo [1/3] Creating local virtual environment at %VENV_DIR%...
python -m venv "%VENV_DIR%"
if errorlevel 1 (
    echo [ERROR] Failed to create virtual environment.
    pause
    exit /b 1
)

echo [2/3] Installing AstroSage backend Python dependencies...
"%VENV_DIR%\Scripts\python.exe" -m pip install --upgrade pip
"%VENV_DIR%\Scripts\python.exe" -m pip install -r "%REQ_FILE%"
if errorlevel 1 (
    echo [ERROR] Package installation failed. Check internet connection and try again.
    pause
    exit /b 1
)

echo [3/3] Dependencies installed successfully!
echo Double-click Start-AstroSage.bat or AstroSage.exe to launch.
pause
exit /b 0
""",
        encoding="utf-8",
    )

    readme_txt = WIN_APP / "README-Windows.txt"
    readme_txt.write_text(
        """========================================================================
                      AstroSage for Windows (x64)
      Standalone AI Planetarium, Deep Dive Archives & Discovery Trivia
========================================================================

ZERO-SETUP LAUNCH:
  1. Extract the entire archive (keep folders together).
  2. Double-click "AstroSage.exe" (or "Start-AstroSage.bat").

Everything needed for offline local operation is bundled inside
resources/runtime/:
  - Standalone Windows Python 3.12 + FastAPI, Kokoro ONNX, eSpeak NG,
    Faster-Whisper (CTranslate2), SciPy, QR & ReportLab PDF engines
  - Bundled Ollama v0.40.16 CPU + Vulkan runtime + astrosage:8b GGUF model
  - Offline CTranslate2 Whisper (small.en) + Silero VAD + Kokoro-82M voice
  - Built Planetarium SPA (Interactive AI, Deep Dive Archives & Labs,
    Discovery Trivia, Explorer Callsigns, Celestial Sorting, QR/PDF Tokens)

SYSTEM REQUIREMENTS:
  - Windows 10 or Windows 11 (64-bit x64)
  - 16 GB RAM recommended for smooth local 8B astronomy inference
  - Microphone permission for voice conversation & voice trivia
  - Internet only required for live NASA/JWST archive imagery and RSS feeds

NOTE:
  Install-Dependencies.bat is only needed if you intentionally remove
  resources/runtime/python and want to set up a custom system Python venv.
========================================================================
""",
        encoding="utf-8",
    )


def build_zip_archive() -> Path:
    zip_path = DESKTOP / "release" / "AstroSage-1.0.0-Windows-x64.zip"
    if zip_path.exists():
        zip_path.unlink()
    print(f"Creating Windows distribution archive: {zip_path}...", flush=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zf:
        for file_path in sorted(WIN_APP.rglob("*")):
            if file_path.is_dir():
                continue
            arcname = Path("AstroSage-win32-x64") / file_path.relative_to(WIN_APP)
            zf.write(file_path, arcname)

    sha_file = DESKTOP / "release" / "SHA256SUMS.txt"
    entries = []
    for artifact in sorted((DESKTOP / "release").glob("AstroSage-*")):
        if not artifact.is_file():
            continue
        h = hashlib.sha256()
        with open(artifact, "rb") as f:
            for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
                h.update(chunk)
        entries.append(f"{h.hexdigest()}  {artifact.name}")
    sha_file.write_text("\n".join(entries) + "\n", encoding="utf-8")
    return zip_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Stage Windows runtime into AstroSage-win32-x64")
    parser.add_argument("--zip", action="store_true", help="Also build AstroSage-1.0.0-Windows-x64.zip")
    args = parser.parse_args()

    if not (WIN_APP / "AstroSage.exe").exists():
        raise RuntimeError("AstroSage.exe missing. Run `npm run package:win` in desktop/ first.")

    print("Staging Windows runtime into:", OUT, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)

    # 1. Backend source & speech synthesis weights (clean rebuild)
    backend = OUT / "backend"
    clean_dir(backend)
    for file in (ROOT / "backend").glob("*.py"):
        shutil.copy2(file, backend / file.name)
    for name in ["services", "visuals", "models", "tools", "trivia", "voices"]:
        shutil.copytree(
            ROOT / "backend" / name,
            backend / name,
            ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"),
        )
    shutil.copy2(ROOT / "backend" / "requirements-windows.txt", backend / "requirements-windows.txt")
    for name in ["kokoro-v1.0.onnx", "voices-v1.0.bin"]:
        src_file = ROOT / "backend" / name
        if src_file.exists():
            link_or_copy(src_file, backend / name)

    # 2. Fresh production frontend & open-source notices
    frontend_out = OUT / "frontend"
    clean_dir(frontend_out)
    shutil.copytree(ROOT / "frontend" / "dist", frontend_out, dirs_exist_ok=True)

    notices_src = DESKTOP / "runtime" / "notices"
    if notices_src.exists():
        notices_out = OUT / "notices"
        clean_dir(notices_out)
        shutil.copytree(notices_src, notices_out, dirs_exist_ok=True)

    # 3. Local Ollama model (astrosage:8b)
    models_home = Path.home() / ".ollama" / "models"
    manifest_rel = Path("manifests/registry.ollama.ai/library/astrosage/8b")
    manifest_src = models_home / manifest_rel
    if manifest_src.exists():
        manifest = json.loads(manifest_src.read_text(encoding="utf-8"))
        (OUT / "models" / manifest_rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(manifest_src, OUT / "models" / manifest_rel)
        (OUT / "models" / "blobs").mkdir(parents=True, exist_ok=True)
        for item in [manifest["config"], *manifest["layers"]]:
            digest_name = item["digest"].replace(":", "-")
            link_or_copy(models_home / "blobs" / digest_name, OUT / "models" / "blobs" / digest_name)

    # 4. Windows CTranslate2 Whisper model (faster-whisper offline)
    whisper_out = OUT / "whisper"
    clean_dir(whisper_out)
    link_or_copy_tree(ensure_whisper_ct2_cache(), whisper_out)

    # 5. Version-matched Windows Ollama engine + CPU/Vulkan runners
    ollama_out = OUT / "ollama"
    clean_dir(ollama_out)
    link_or_copy_tree(ensure_ollama_win_cache(), ollama_out)

    # 6. Bundled standalone Windows Python 3.12 + win_amd64 dependencies + VC++ runtime DLLs
    python_out = OUT / "python"
    clean_dir(python_out)
    link_or_copy_tree(ensure_windows_python_cache(), python_out)
    req_stamp = python_out / ".req-sha256"
    if req_stamp.exists():
        req_stamp.unlink()

    # Copy Visual C++ 2015-2022 redistributable DLLs (MSVCP140, MSVCP140_1, etc.) beside python.exe
    # so onnxruntime, ctranslate2, and espeak-ng load on clean Windows 10/11 PCs without VC++ redist installed.
    vc_src_dir = ollama_out / "lib" / "ollama" / "vulkan"
    vc_dlls = (
        "msvcp140.dll",
        "msvcp140_1.dll",
        "msvcp140_2.dll",
        "msvcp140_atomic_wait.dll",
        "msvcp140_codecvt_ids.dll",
        "concrt140.dll",
        "vccorlib140.dll",
        "vcruntime140.dll",
        "vcruntime140_1.dll",
        "vcruntime140_threads.dll",
    )
    for dll_name in vc_dlls:
        src_dll = vc_src_dir / dll_name
        if src_dll.is_file():
            link_or_copy(src_dll, python_out / dll_name)

    # 7. Launchers & Verification
    write_windows_launchers()
    verify_staged_bundle()
    print("Windows runtime and launch scripts successfully staged and verified!", flush=True)

    if args.zip:
        zip_path = build_zip_archive()
        print("Windows archive ready:", zip_path, flush=True)


if __name__ == "__main__":
    main()
