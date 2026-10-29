#!/usr/bin/env bash
# ==============================================================================
# AstroSage — One-Click Automated Installer & Launcher (macOS)
# ==============================================================================
set -e

DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

echo "========================================================================"
echo "  ✦ Welcome to AstroSage — Standalone Planetarium & Astronomy AI"
echo "  ✦ Initializing One-Click Setup..."
echo "========================================================================"
echo ""

# 1. Check Python
echo "▶ Checking Python..."
if command -v python3 &>/dev/null; then
    PY_CMD="python3"
elif command -v python &>/dev/null; then
    PY_CMD="python"
elif command -v brew &>/dev/null; then
    echo "▶ Python 3 not found. Installing Python via Homebrew..."
    brew install python
    PY_CMD="python3"
else
    echo "❌ Python 3 is required. Please install Python 3 from https://python.org or via Homebrew (brew install python)."
    read -p "Press [Enter] to exit..."
    exit 1
fi

PY_VERSION=$($PY_CMD -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "  ✓ Found Python $PY_VERSION"

# 2. Setup Virtual Environment
VENV_DIR="$DIR/AstroSage-Web-S2S/backend/venv"
if [ ! -d "$VENV_DIR" ]; then
    echo "▶ Creating isolated Python environment at $VENV_DIR..."
    $PY_CMD -m venv "$VENV_DIR"
fi

PYTHON_EXEC="$VENV_DIR/bin/python3"
PIP_EXEC="$VENV_DIR/bin/pip"

# 3. Install Python Dependencies
echo "▶ Checking & installing dependencies..."
"$PIP_EXEC" install --upgrade pip --quiet

ARCH=$(uname -m)
if [ "$ARCH" = "arm64" ]; then
    echo "  Detected Apple Silicon ($ARCH)..."
    "$PIP_EXEC" install -r "$DIR/AstroSage-Web-S2S/backend/requirements.txt" --quiet || "$PIP_EXEC" install -r "$DIR/AstroSage-Web-S2S/backend/requirements-windows.txt" --quiet
else
    echo "  Detected Intel/x86_64 ($ARCH)..."
    "$PIP_EXEC" install -r "$DIR/AstroSage-Web-S2S/backend/requirements-windows.txt" --quiet
fi

# 4. Check & Download Kokoro-82M Neural TTS Model
KOKORO_DIR="$DIR/AstroSage-Web-S2S/backend"
ONNX_FILE="$KOKORO_DIR/kokoro-v1.0.onnx"
VOICES_FILE="$KOKORO_DIR/voices-v1.0.bin"
VAD_FILE="$KOKORO_DIR/models/silero_vad.onnx"

mkdir -p "$KOKORO_DIR/models"

if [ ! -f "$ONNX_FILE" ]; then
    echo "▶ Downloading Kokoro neural voice model (kokoro-v1.0.onnx, ~325MB)..."
    curl -L "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx" -o "$ONNX_FILE"
    echo "  ✓ Kokoro ONNX model ready."
fi

if [ ! -f "$VOICES_FILE" ]; then
    echo "▶ Downloading Kokoro voices archive (voices-v1.0.bin, ~28MB)..."
    curl -L "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin" -o "$VOICES_FILE"
    echo "  ✓ Kokoro voices archive ready."
fi

if [ ! -f "$VAD_FILE" ]; then
    echo "▶ Downloading Silero VAD voice activity model..."
    curl -L "https://github.com/snakers4/silero-vad/raw/master/src/silero_vad/data/silero_vad.onnx" -o "$VAD_FILE"
    echo "  ✓ Silero VAD model ready."
fi

# 5. Check & Prepare Frontend
if [ ! -d "$DIR/AstroSage-Web-S2S/frontend/dist" ] || [ ! -f "$DIR/AstroSage-Web-S2S/frontend/dist/index.html" ]; then
    echo "▶ Building frontend SPA..."
    cd "$DIR/AstroSage-Web-S2S/frontend"
    if command -v npm &>/dev/null; then
        npm install --quiet
        npm run build
    else
        echo "⚠️ Node.js/npm not found. Please install node to build frontend."
    fi
    cd "$DIR"
fi

# 6. Check Ollama (for conversational AI)
if command -v ollama &>/dev/null; then
    echo "▶ Checking local astronomy LLM via Ollama..."
    if ! pgrep -x "ollama" &>/dev/null; then
        echo "  Starting Ollama background service..."
        ollama serve >/dev/null 2>&1 &
        sleep 3
    fi
    if ! ollama list | grep -q -E "(astrosage:8b|llama3.2|llama3)"; then
        echo "  Preparing astronomy model (llama3.2)..."
        ollama pull llama3.2 || true
    fi
else
    echo "ℹ️ Ollama not found. Trivia and voice speech work 100% offline!"
    echo "  (For offline conversational AI, install Ollama from https://ollama.ai)"
fi

# 7. Launch AstroSage
echo ""
echo "========================================================================"
echo "  ✦ AstroSage setup complete! Launching experience..."
echo "========================================================================"

if [ -d "/Applications/AstroSage.app" ]; then
    echo "▶ Launching native AstroSage desktop application..."
    open -a "/Applications/AstroSage.app"
    exit 0
elif [ -d "$DIR/AstroSage-Web-S2S/desktop/release/AstroSage-darwin-arm64/AstroSage.app" ]; then
    echo "▶ Found pre-built AstroSage.app. Copying to /Applications..."
    cp -R "$DIR/AstroSage-Web-S2S/desktop/release/AstroSage-darwin-arm64/AstroSage.app" /Applications/ || true
    open -a "/Applications/AstroSage.app"
    exit 0
else
    echo "▶ Starting local AstroSage server..."
    cd "$DIR/AstroSage-Web-S2S/backend"
    (sleep 2 && open "http://127.0.0.1:8000") &
    echo "✦ AstroSage is live at http://127.0.0.1:8000"
    echo "✦ Press [Ctrl+C] in this window to stop the application."
    echo ""
    "$PYTHON_EXEC" -m uvicorn server:app --host 127.0.0.1 --port 8000
fi
