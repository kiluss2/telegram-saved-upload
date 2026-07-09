#!/bin/zsh
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
APP_DIR="$HOME/.telegram_saved_upload"
WATCH_DIR="$HOME/Telegram Upload"
DESKTOP_LINK="$HOME/Desktop/Inbox/Telegram Upload"
PLIST="$HOME/Library/LaunchAgents/com.codex.telegram-saved-upload.plist"
LOG_DIR="$HOME/Library/Logs/telegram_saved_upload"

mkdir -p "$APP_DIR" "$WATCH_DIR" "$LOG_DIR"
mkdir -p "$(dirname "$DESKTOP_LINK")" "$HOME/Library/LaunchAgents"

cp "$PROJECT_DIR/src/telegram_saved_upload.py" "$APP_DIR/telegram_saved_upload.py"
cp "$PROJECT_DIR/src/init_login.py" "$APP_DIR/init_login.py"
cp "$PROJECT_DIR/requirements.txt" "$APP_DIR/requirements.txt"
chmod +x "$APP_DIR/telegram_saved_upload.py" "$APP_DIR/init_login.py"

if [[ ! -f "$APP_DIR/config.env" ]]; then
  cp "$PROJECT_DIR/config.env.example" "$APP_DIR/config.env"
fi

if [[ -e "$DESKTOP_LINK" && ! -L "$DESKTOP_LINK" ]]; then
  echo "Desktop path exists and is not a symlink: $DESKTOP_LINK"
else
  ln -sfn "$WATCH_DIR" "$DESKTOP_LINK"
fi

python3 -m venv "$APP_DIR/venv"
"$APP_DIR/venv/bin/python" -m pip install --upgrade pip
"$APP_DIR/venv/bin/python" -m pip install -r "$APP_DIR/requirements.txt"

cat > "$PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>com.codex.telegram-saved-upload</string>
  <key>ProgramArguments</key>
  <array>
    <string>$APP_DIR/venv/bin/python</string>
    <string>$APP_DIR/telegram_saved_upload.py</string>
  </array>
  <key>RunAtLoad</key>
  <true/>
  <key>KeepAlive</key>
  <true/>
  <key>StandardOutPath</key>
  <string>$LOG_DIR/out.log</string>
  <key>StandardErrorPath</key>
  <string>$LOG_DIR/err.log</string>
</dict>
</plist>
PLIST

echo "Installed Telegram Saved Messages uploader."
echo "Config file: $APP_DIR/config.env"
echo "Login command: $APP_DIR/venv/bin/python $APP_DIR/init_login.py"
echo "Start command: $PROJECT_DIR/scripts/start.sh"
echo "Watch folder: $WATCH_DIR"
