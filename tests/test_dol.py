import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DolPlanTest(unittest.TestCase):
    def test_rejects_bad_dol(self):
        cc = os.environ.get("CC") or shutil.which("gcc") or shutil.which("clang")
        self.assertTrue(cc, "Set CC to a native compiler.")
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / ("dol.exe" if os.name == "nt" else "dol")
            subprocess.run([cc, "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", str(ROOT / "source"),
                            str(ROOT / "source/dol_plan.c"), str(ROOT / "tests/dol_plan_test.c"),
                            "-o", str(out)], check=True)
            subprocess.run([str(out)], cwd=directory, check=True)
