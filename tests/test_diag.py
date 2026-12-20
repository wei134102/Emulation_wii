import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DiagnosticLogTest(unittest.TestCase):
    def test_opt_in_append_and_cap(self):
        cc = os.environ.get("CC") or shutil.which("gcc") or shutil.which("clang")
        self.assertTrue(cc, "Set CC to a native compiler.")
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / ("diag.exe" if os.name == "nt" else "diag")
            subprocess.run([cc, "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", str(ROOT / "source"),
                            str(ROOT / "source/diag.c"), str(ROOT / "tests/diag_test.c"),
                            "-o", str(out)], check=True)
            subprocess.run([str(out)], cwd=directory, check=True)
