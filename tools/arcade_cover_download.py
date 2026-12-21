"""Download an official public MAME screenshot pack for local ROM matching."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path, PurePosixPath
from threading import Event
from zipfile import BadZipFile, ZipFile

URL = "https://www.progettosnaps.net/snapshots/packs/full_sets/pS_snap_fullset_287.zip"
PACK_NAME = "pS_snap_fullset_287.zip"
PACK_BYTES = 522_800_390
MIN_PNGS = 40_000
CHUNK = 8 * 1024**2


class Cancelled(Exception):
    pass


def usable_pack(path: Path) -> bool:
    try:
        if path.stat().st_size != PACK_BYTES:
            return False
        with ZipFile(path) as z:
            entries = z.infolist()
            return (len(entries) <= 100_000
                    and sum(not item.is_dir() and PurePosixPath(item.filename).suffix.casefold() == ".png"
                            for item in entries) >= MIN_PNGS)
    except (OSError, BadZipFile, ValueError, NotImplementedError):
        return False


@contextmanager
def exclusive(cache: Path):
    with (cache / ".download.lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            acquire = lambda: msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            acquire = lambda: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            acquire()
        except OSError as e:
            raise OSError("截图包已在另一个窗口下载，请回到那个窗口") from e
        yield


def fetch_chunk(curl, segment, start, end, cancel, progress):
    count = end - start + 1
    command = [
        str(curl), "--disable", "--proto", "=https", "--fail", "--silent", "--show-error",
        "--connect-timeout", "20", "--max-time", "360", "--speed-limit", "1024", "--speed-time", "35",
        "--max-filesize", str(count), "--user-agent", "EmulationWiiCoverTool/1.0",
        "--range", f"{start}-{end}", "--dump-header", "-", "--output", str(segment), URL,
    ]
    with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as job:
        while job.poll() is None:
            if cancel.wait(0.25):
                job.terminate()
                try:
                    job.wait(5)
                except subprocess.TimeoutExpired:
                    job.kill()
                    job.wait()
                raise Cancelled()
            progress(start + segment.stat().st_size, PACK_BYTES)
        headers, error = job.communicate()
        if job.returncode:
            reason = error.decode("utf-8", "replace").strip()[:180]
            raise OSError(f"图源下载中断（curl {job.returncode}）。已完成的分段可续传。{reason}")
    expected = f"bytes {start}-{end}/{PACK_BYTES}".encode()
    actual = re.findall(rb"(?im)^content-range:[ \t]*(.+?)[ \t]*\r?$", headers)
    if actual[-1:] != [expected] or segment.stat().st_size != count:
        raise ValueError("图源返回的分段不符合预期；也可手动下载 ZIP 后导入")


def download_pack(cache: Path, cancel: Event, progress=lambda _size, _total: None) -> Path:
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / PACK_NAME
    partial = target.with_suffix(".zip.part")
    if cancel.is_set():
        raise Cancelled()
    with exclusive(cache):
        if usable_pack(target):
            return target
        size = partial.stat().st_size if partial.is_file() else 0
        if size > PACK_BYTES or (size < PACK_BYTES and size % CHUNK):
            if size > PACK_BYTES:
                size = 0
            else:
                size -= size % CHUNK
            with partial.open("r+b") as f:
                f.truncate(size)
        if shutil.disk_usage(cache).free < PACK_BYTES - size + CHUNK + 64 * 1024**2:
            raise OSError("缓存盘空间不足；请留出剩余图包大小和约 72 MiB 临时空间")

        # Windows curl uses the OS certificate store. Never disable TLS verification.
        curl = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "curl.exe"
        if not curl.is_file():
            raise OSError("没有找到 Windows 自带的 curl，仍可手动下载 ZIP 然后导入")
        with tempfile.NamedTemporaryFile(prefix=".screenshots-", suffix=".segment", dir=cache, delete=False) as f:
            segment = Path(f.name)
        try:
            with partial.open("ab") as out:
                progress(size, PACK_BYTES)
                while size < PACK_BYTES:
                    if cancel.is_set():
                        raise Cancelled()
                    end = min(size + CHUNK, PACK_BYTES) - 1
                    segment.write_bytes(b"")
                    fetch_chunk(curl, segment, size, end, cancel, progress)
                    if cancel.is_set():
                        raise Cancelled()
                    with segment.open("rb") as chunk:
                        shutil.copyfileobj(chunk, out)
                    out.flush()
                    size = end + 1
                    progress(size, PACK_BYTES)
            if cancel.is_set():
                raise Cancelled()
            if not usable_pack(partial):
                partial.unlink()
                raise ValueError("完整截图包校验失败，请重试或手动导入截图 ZIP")
            partial.replace(target)
            return target
        finally:
            segment.unlink(missing_ok=True)
