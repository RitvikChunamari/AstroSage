#!/bin/bash
set -e

PLIST_DEST="$HOME/Library/LaunchAgents/com.astrosage.server.plist"

if [ -f "$PLIST_DEST" ]; then
    launchctl unload "$PLIST_DEST" 2>/dev/null || true
    rm -f "$PLIST_DEST"
    echo "AstroSage background auto-start service uninstalled."
else
    echo "AstroSage service was not installed."
fi
