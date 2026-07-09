#!/usr/bin/env python3
import asyncio
from pathlib import Path

from telethon import TelegramClient


BASE_DIR = Path.home() / ".telegram_saved_upload"
CONFIG_PATH = BASE_DIR / "config.env"
SESSION_PATH = BASE_DIR / "telegram_user"


def read_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for raw_line in path.read_text().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def write_env(path: Path, values: dict[str, str]) -> None:
    existing = path.read_text().splitlines() if path.exists() else []
    seen: set[str] = set()
    lines: list[str] = []
    for raw_line in existing:
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            lines.append(raw_line)
            continue
        key = stripped.split("=", 1)[0].strip()
        if key in values:
            lines.append(f"{key}={values[key]}")
            seen.add(key)
        else:
            lines.append(raw_line)
    for key, value in values.items():
        if key not in seen:
            lines.append(f"{key}={value}")
    path.write_text("\n".join(lines).rstrip() + "\n")


async def main() -> None:
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    config = read_env(CONFIG_PATH)

    api_id = config.get("API_ID", "").strip()
    api_hash = config.get("API_HASH", "").strip()
    phone = config.get("PHONE", "").strip()

    if not api_id:
        api_id = input("Telegram API_ID: ").strip()
    if not api_hash:
        api_hash = input("Telegram API_HASH: ").strip()
    if not phone:
        phone = input("Phone number with country code, e.g. +8490...: ").strip()

    if not api_id.isdigit() or not api_hash or not phone:
        raise SystemExit("Missing API_ID, API_HASH, or PHONE.")

    write_env(CONFIG_PATH, {"API_ID": api_id, "API_HASH": api_hash, "PHONE": phone})

    client = TelegramClient(str(SESSION_PATH), int(api_id), api_hash)
    await client.start(phone=phone)
    me = await client.get_me()
    await client.disconnect()
    username = f"@{me.username}" if getattr(me, "username", None) else me.id
    print(f"Logged in Telegram user: {username}")
    print("Session is ready for Saved Messages uploads.")


if __name__ == "__main__":
    asyncio.run(main())
