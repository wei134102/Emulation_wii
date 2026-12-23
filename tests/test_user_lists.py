import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
ROOT = Path(__file__).resolve().parents[1]


class UserListsTests(unittest.TestCase):
    def test_favorites_and_recent_semantics(self):
        gcc = os.environ.get("CC") or shutil.which("gcc") or shutil.which("clang")
        self.assertTrue(gcc)
        with tempfile.TemporaryDirectory() as scratch:
            tmp = Path(scratch)
            target = tmp / ("lists.exe" if os.name == "nt" else "lists")
            subprocess.run([gcc, "-std=gnu11", "-Wall", "-Wextra", "-Werror", "-I", str(ROOT / "source"),
                            str(ROOT / "source/user_lists.c"), str(ROOT / "tests/user_lists_test.c"),
                            "-o", str(target)], check=True)
            subprocess.run([str(target), *(str(tmp / f) for f in ("list.tsv", "list.tmp", "list.bak"))],
                           cwd=tmp, check=True)
