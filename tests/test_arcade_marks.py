import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]

class ArcadeMarksTests(unittest.TestCase):
    def test_persistence_independent_paths_and_fallback(self):
        gcc=os.environ.get("CC") or shutil.which("gcc") or shutil.which("clang")
        self.assertTrue(gcc)
        with tempfile.TemporaryDirectory() as scratch:
            tmp=Path(scratch)
            target=tmp/("marks.exe" if os.name=="nt" else "marks")
            subprocess.run([gcc,"-std=c11","-Wall","-Wextra","-Werror",
                            "-I",str(ROOT/"source"),str(ROOT/"source/arcade_marks.c"),
                            str(ROOT/"tests/arcade_marks_test.c"),"-o",str(target)],check=True)
            subprocess.run([str(target),*(str(tmp/f) for f in ("arcade-status.tsv","arcade-status.tmp","arcade-status.bak"))],
                           cwd=tmp,check=True)
