#!/usr/bin/env bash
# ==============================================================================
# AstroSage — One-Click Launcher (macOS)
# ==============================================================================
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

if [ -d "/Applications/AstroSage.app" ]; then
    echo "▶ Launching native AstroSage desktop application..."
    open -a "/Applications/AstroSage.app"
elif [ -f "$DIR/AstroSage-Web-S2S/backend/venv/bin/python3" ]; then
    echo "▶ Launching AstroSage Web Server..."
    cd "$DIR/AstroSage-Web-S2S/backend"
    (sleep 2 && open "http://127.0.0.1:8000") &
    echo "✦ AstroSage is live at http://127.0.0.1:8000"
    echo "✦ Press [Ctrl+C] in this window to stop the application."
    echo ""
    "$DIR/AstroSage-Web-S2S/backend/venv/bin/python3" -m uvicorn server:app --host 127.0.0.1 --port 8000
else
    echo "▶ First time running? Launching setup..."
    "$DIR/Install-AstroSage.command"
fi
