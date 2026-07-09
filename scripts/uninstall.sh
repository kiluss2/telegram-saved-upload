#!/bin/zsh
set -euo pipefail

APP_DIR="$HOME/.telegram_saved_upload"
PLIST="$HOME/Library/LaunchAgents/com.codex.telegram-saved-upload.plist"
UID_VALUE="$(id -u)"

launchctl bootout "gui/${UID_VALUE}" "$PLIST" >/dev/null 2>&1 || true
rm -f "$PLIST"

cat <<EOF
Stopped and removed LaunchAgent.

Runtime files were kept at:
  $APP_DIR

Delete that folder manually only if you also want to remove local config.env and Telegram session data.
EOF
