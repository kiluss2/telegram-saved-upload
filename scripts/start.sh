#!/bin/zsh
set -euo pipefail

PLIST="$HOME/Library/LaunchAgents/com.codex.telegram-saved-upload.plist"
UID_VALUE="$(id -u)"

if [[ ! -f "$PLIST" ]]; then
  echo "LaunchAgent is missing. Run scripts/install.sh first."
  exit 1
fi

launchctl bootout "gui/${UID_VALUE}" "$PLIST" >/dev/null 2>&1 || true
launchctl bootstrap "gui/${UID_VALUE}" "$PLIST"
launchctl enable "gui/${UID_VALUE}/com.codex.telegram-saved-upload"
launchctl kickstart -k "gui/${UID_VALUE}/com.codex.telegram-saved-upload"

echo "Telegram Saved Messages uploader is running."
