#!/bin/bash
set -e

PLIST_SRC="/Users/ritvik/antigravity/AstroSage/scripts/com.astrosage.server.plist"
PLIST_DEST="$HOME/Library/LaunchAgents/com.astrosage.server.plist"

mkdir -p "$HOME/Library/LaunchAgents"
cp "$PLIST_SRC" "$PLIST_DEST"

# Unload previous instance if any, then load
launchctl unload "$PLIST_DEST" 2>/dev/null || true
launchctl load "$PLIST_DEST"

echo "============================================================"
echo " AstroSage background auto-start service installed & loaded! "
echo " It will now start automatically whenever your Mac boots up. "
echo " URL: http://localhost:8000                                  "
echo "============================================================"
