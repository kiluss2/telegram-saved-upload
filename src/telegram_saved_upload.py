#!/usr/bin/env python3
import asyncio
import fcntl
import signal
import time
from datetime import datetime
from pathlib import Path

from telethon import TelegramClient
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer


BASE_DIR = Path.home() / ".telegram_saved_upload"
CONFIG_PATH = BASE_DIR / "config.env"
SESSION_PATH = BASE_DIR / "telegram_user"
LOCK_PATH = BASE_DIR / "watcher.lock"
LOG_PATH = Path.home() / "Library" / "Logs" / "telegram_saved_upload" / "watcher.log"
PARTIAL_SUFFIXES = {".crdownload", ".download", ".part", ".tmp"}

should_stop = False


def log(message: str) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    line = f"{datetime.now().isoformat(timespec='seconds')} {message}"
    print(line, flush=True)
    with LOG_PATH.open("a") as handle:
        handle.write(line + "\n")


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


def is_candidate(path: Path) -> bool:
    if not path.is_file():
        return False
    if path.name.startswith("."):
        return False
    if path.suffix.lower() in PARTIAL_SUFFIXES:
        return False
    return True


async def wait_until_stable(path: Path, stable_seconds: int) -> bool:
    last_signature: tuple[int, int] | None = None
    stable_since: float | None = None
    while not should_stop:
        if not path.exists() or not path.is_file():
            return False
        stat = path.stat()
        signature = (stat.st_size, stat.st_mtime_ns)
        now = time.monotonic()
        if signature == last_signature:
            if stable_since is not None and now - stable_since >= stable_seconds:
                return True
        else:
            last_signature = signature
            stable_since = now
        await asyncio.sleep(1)
    return False


def progress_logger(file_name: str):
    last_percent = -1

    def callback(sent: int, total: int) -> None:
        nonlocal last_percent
        if total <= 0:
            return
        percent = int(sent * 100 / total)
        if percent >= last_percent + 10 or percent == 100:
            last_percent = percent
            log(f"Uploading {file_name}: {percent}%")

    return callback


async def upload_file(client: TelegramClient, path: Path) -> None:
    log(f"Uploading {path}")
    await client.send_file(
        "me",
        str(path),
        caption=path.name,
        force_document=True,
        progress_callback=progress_logger(path.name),
    )
    log(f"Uploaded {path.name} to Saved Messages")


def prune_old_files(watch_dir: Path, max_files: int) -> None:
    if max_files <= 0:
        return
    files = [path for path in watch_dir.iterdir() if is_candidate(path)]
    overflow = len(files) - max_files
    if overflow <= 0:
        return
    for path in sorted(files, key=lambda item: item.stat().st_mtime)[:overflow]:
        try:
            path.unlink()
            log(f"Deleted old upload file: {path}")
        except Exception as exc:
            log(f"Delete failed for {path}: {exc}")


class UploadEventHandler(FileSystemEventHandler):
    def __init__(self, loop: asyncio.AbstractEventLoop, queue: asyncio.Queue[Path]) -> None:
        self.loop = loop
        self.queue = queue

    def enqueue(self, src_path: str) -> None:
        path = Path(src_path)
        if path.name.startswith("."):
            return
        self.loop.call_soon_threadsafe(self.queue.put_nowait, path)

    def on_created(self, event) -> None:
        if not event.is_directory:
            self.enqueue(event.src_path)

    def on_modified(self, event) -> None:
        if not event.is_directory:
            self.enqueue(event.src_path)

    def on_moved(self, event) -> None:
        if not event.is_directory:
            self.enqueue(event.dest_path)


async def process_candidate(
    client: TelegramClient,
    path: Path,
    watch_dir: Path,
    stable_seconds: int,
    max_files: int,
    queued_paths: set[Path],
) -> None:
    try:
        if not is_candidate(path):
            return
        if await wait_until_stable(path, stable_seconds):
            await upload_file(client, path)
            prune_old_files(watch_dir, max_files)
    except Exception as exc:
        log(f"Upload failed for {path}: {exc}")
    finally:
        queued_paths.discard(path)


async def watch_loop() -> None:
    config = read_env(CONFIG_PATH)
    api_id = config.get("API_ID", "").strip()
    api_hash = config.get("API_HASH", "").strip()
    watch_dir = Path(config.get("WATCH_DIR", str(Path.home() / "Telegram Upload"))).expanduser()
    stable_seconds = int(config.get("STABLE_SECONDS", "2"))
    max_files = int(config.get("MAX_FILES", "10"))

    if not api_id.isdigit() or not api_hash:
        log("Missing Telegram API credentials. Run ~/.telegram_saved_upload/init_login.py first.")
        return

    watch_dir.mkdir(parents=True, exist_ok=True)

    client = TelegramClient(str(SESSION_PATH), int(api_id), api_hash)
    await client.connect()
    if not await client.is_user_authorized():
        await client.disconnect()
        log("Telegram session is not authorized. Run ~/.telegram_saved_upload/init_login.py first.")
        return

    loop = asyncio.get_running_loop()
    queue: asyncio.Queue[Path] = asyncio.Queue()
    queued_paths: set[Path] = set()
    observer = Observer()
    observer.schedule(UploadEventHandler(loop, queue), str(watch_dir), recursive=False)
    observer.start()
    prune_old_files(watch_dir, max_files)

    log(f"Watching {watch_dir} with filesystem events")
    try:
        while not should_stop:
            try:
                path = await asyncio.wait_for(queue.get(), timeout=1)
            except asyncio.TimeoutError:
                continue

            path = path.resolve()
            if path in queued_paths:
                continue
            queued_paths.add(path)
            asyncio.create_task(
                process_candidate(client, path, watch_dir, stable_seconds, max_files, queued_paths)
            )
    finally:
        observer.stop()
        observer.join(timeout=3)
        await client.disconnect()
        log("Watcher stopped")


def handle_signal(_signum, _frame) -> None:
    global should_stop
    should_stop = True


def main() -> None:
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    lock_handle = LOCK_PATH.open("w")
    try:
        fcntl.flock(lock_handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log("Watcher already running")
        return

    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)
    asyncio.run(watch_loop())


if __name__ == "__main__":
    main()
