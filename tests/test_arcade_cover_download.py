import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from threading import Event
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import arcade_cover_download as download


class FinishedCurl:
    returncode = 0

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def poll(self):
        return self.returncode

    def communicate(self):
        return self.headers, b""


class CoverDownloadTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cache = self.root / "cache"
        self.fixture = self.root / "demo.zip"
        with ZipFile(self.fixture, "w") as z:
            z.writestr("snap/game.png", b"data")
        self.cwd = self.root / "System32"
        self.cwd.mkdir()
        (self.cwd / "curl.exe").touch()

    def test_verified_cache_skips_transport(self):
        self.cache.mkdir()
        target = self.cache / download.PACK_NAME
        target.write_bytes(self.fixture.read_bytes())
        with patch.object(download, "PACK_BYTES", self.fixture.stat().st_size), \
             patch.object(download, "MIN_PNGS", 1), patch.object(subprocess, "Popen") as transport:
            self.assertEqual(download.download_pack(self.cache, Event()), target)
            transport.assert_not_called()

    def test_stream_moves_only_a_valid_zip_into_cache(self):
        payload = self.fixture.read_bytes()

        def finished(command, **kwargs):
            self.assertEqual(command[-1], download.URL)
            self.assertNotIn("--insecure", command)
            target = Path(command[command.index("--output") + 1])
            self.assertEqual(target.suffix, ".segment")
            target.write_bytes(payload)
            job = FinishedCurl()
            job.headers = f"HTTP/1.1 206 Partial Content\r\nContent-Range: bytes 0-{len(payload)-1}/{len(payload)}\r\n\r\n".encode()
            return job

        with patch.dict(download.os.environ, {"SystemRoot": str(self.root)}), \
             patch.object(download, "PACK_BYTES", len(payload)), patch.object(download, "MIN_PNGS", 1), \
             patch.object(subprocess, "Popen", side_effect=finished):
            result = download.download_pack(self.cache, Event())
            self.assertEqual(result.read_bytes(), payload)
            result.unlink()
            payload = b"x" * len(payload)
            with self.assertRaises(ValueError):
                download.download_pack(self.cache, Event())
        self.assertFalse((self.cache / download.PACK_NAME).exists())
        self.assertFalse(list(self.cache.glob("*.segment")))

    def test_resume_starts_at_last_complete_chunk_and_checks_content_range(self):
        payload = self.fixture.read_bytes()
        self.cache.mkdir()
        partial = self.cache / (download.PACK_NAME + ".part")
        chunk = 32
        partial.write_bytes(payload[:chunk] + b"bad torn write")
        visited = []

        def finished(command, **kwargs):
            start, end = map(int, command[command.index("--range") + 1].split("-"))
            visited.append(start)
            Path(command[command.index("--output") + 1]).write_bytes(payload[start:end+1])
            job = FinishedCurl()
            job.headers = f"Content-Range: bytes {start}-{end}/{len(payload)}\r\n".encode()
            return job

        with patch.dict(download.os.environ, {"SystemRoot": str(self.root)}), \
             patch.object(download, "CHUNK", chunk), patch.object(download, "PACK_BYTES", len(payload)), \
             patch.object(download, "MIN_PNGS", 1), patch.object(subprocess, "Popen", side_effect=finished):
            result = download.download_pack(self.cache, Event())
        self.assertEqual(visited, list(range(chunk, len(payload), chunk)))
        self.assertEqual(result.read_bytes(), payload)
        self.assertFalse(partial.exists())



    def test_cancel_stops_the_downloader_and_discards_partial(self):
        cancel = Event()

        class PendingCurl(FinishedCurl):
            terminated = False

            def poll(self):
                return 1 if self.terminated else None

            def terminate(self):
                self.terminated = True

            def wait(self, timeout=None):
                return 1

        job = PendingCurl()

        def pending(command, **kwargs):
            Path(command[command.index("--output") + 1]).write_bytes(b"partial")
            cancel.set()
            return job

        with patch.dict(download.os.environ, {"SystemRoot": str(self.root)}), \
             patch.object(subprocess, "Popen", side_effect=pending), self.assertRaises(download.Cancelled):
            download.download_pack(self.cache, cancel)
        self.assertTrue(job.terminated)
        self.assertFalse((self.cache / download.PACK_NAME).exists())
        self.assertFalse(list(self.cache.glob("*.segment")))


if __name__ == "__main__":
    unittest.main()
