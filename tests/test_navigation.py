import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class NavigationTest(unittest.TestCase):
    def test_wii_navigation_on_host(self):
        cc = os.environ.get("CC") or shutil.which("gcc") or shutil.which("clang")
        self.assertTrue(cc, "Set CC to a native compiler (not devkitPPC).")
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / ("navigation.exe" if os.name == "nt" else "navigation")
            subprocess.run([cc, "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", str(ROOT / "source"),
                            str(ROOT / "source/navigation.c"), str(ROOT / "tests/navigation_test.c"),
                            "-o", str(binary)], check=True)
            subprocess.run([str(binary)], check=True)
