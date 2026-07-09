#!/bin/zsh
set -euo pipefail

PLIST="$HOME/Library/LaunchAgents/com.codex.telegram-saved-upload.plist"
UID_VALUE="$(id -u)"

launchctl bootout "gui/${UID_VALUE}" "$PLIST" >/dev/null 2>&1 || true
echo "Telegram Saved Messages uploader is stopped."
