# Telegram Saved Upload

Tiny macOS folder watcher that uploads files to your Telegram Saved Messages.

Drop or copy a file into the watch folder and the script uploads it using your
Telegram user session. The folder keeps only the newest 10 files by default and
deletes older files after successful uploads.

## Security

This repository intentionally does not contain any Telegram API credentials,
phone number, or session file.

Never commit these files:

- `~/.telegram_saved_upload/config.env`
- `~/.telegram_saved_upload/*.session`
- `~/.telegram_saved_upload/state.json`
- `~/.telegram_saved_upload/venv`

The `.gitignore` file blocks these names for local development, but you should
still avoid copying runtime files into this repository.

## Requirements

- macOS
- Python 3
- A Telegram API app from <https://my.telegram.org/apps>

## Install

```zsh
git clone git@github.com:kiluss2/telegram-saved-upload.git
cd telegram-saved-upload
chmod +x scripts/install.sh scripts/uninstall.sh
scripts/install.sh
```

The installer creates:

- Runtime folder: `~/.telegram_saved_upload`
- Watch folder: `~/Telegram Upload`
- Desktop shortcut: `~/Desktop/Inbox/Telegram Upload`
- LaunchAgent: `~/Library/LaunchAgents/com.codex.telegram-saved-upload.plist`
- Logs: `~/Library/Logs/telegram_saved_upload`

## Configure Telegram

Open `~/.telegram_saved_upload/config.env` and fill:

```env
API_ID=your_api_id
API_HASH=your_api_hash
PHONE=your_phone_number_with_country_code
```

Get `API_ID` and `API_HASH` from <https://my.telegram.org/apps>. The app type can
be `Desktop` or `Other`; the URL field can be any valid placeholder URL for a
private utility.

Then login once:

```zsh
~/.telegram_saved_upload/venv/bin/python ~/.telegram_saved_upload/init_login.py
```

Telegram may ask for OTP and 2FA password. That creates a local user session at
`~/.telegram_saved_upload/telegram_user.session`.

Start the background watcher after login:

```zsh
scripts/start.sh
```

## Use

Copy or drag files into:

```text
~/Telegram Upload
```

The watcher uses filesystem events, not periodic folder scanning. For each new
or moved file it waits until the file is stable, uploads it to Saved Messages,
then prunes the folder to `MAX_FILES`.

Default config:

```env
WATCH_DIR=~/Telegram Upload
STABLE_SECONDS=2
MAX_FILES=10
```

## Manage Service

Restart:

```zsh
scripts/start.sh
```

Stop:

```zsh
scripts/stop.sh
```

Uninstall LaunchAgent only:

```zsh
scripts/uninstall.sh
```

## Logs

```zsh
tail -f ~/Library/Logs/telegram_saved_upload/watcher.log
tail -f ~/Library/Logs/telegram_saved_upload/err.log
```

## Notes

- Files are sent as documents with the filename as caption.
- Existing files in the folder are not uploaded on startup.
- Hidden files and temporary partial download suffixes are ignored.
- Subfolders are not watched recursively.
