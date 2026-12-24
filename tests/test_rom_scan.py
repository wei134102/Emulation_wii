import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_han_initials import write_initials

class RomScanTest(unittest.TestCase):
    def test_disk_policy_title_priority_and_search(self):
        cc = os.environ.get("CC") or shutil.which("gcc") or shutil.which("clang")
        self.assertTrue(cc, "set CC to a native C compiler")
        with tempfile.TemporaryDirectory() as scratch:
            tmp = Path(scratch)
            roms = tmp / "roms"
            target = tmp / ("scan.exe" if os.name == "nt" else "scan")
            candidates = ("gba/Mixed Case 42.GBA", "nes/known.NES", "nes/Another Game.nes", "snes/chinese.sfc",
                          "snes/Zelda 2.smc", "snes/zelda-1.SFC", "snes/wrong.gba",
                          "nes/deeper/nested.nes", "nes/deeper/mixed.SFC", "Root Game.nes")
            rejected = ("nes/game.zip", "gba/game.bin",
                        "pgm/unknown.zip", "pgm/pgm.zip", "arcade/kov.zip",
                        "psikyo/unknown.zip", "mame2003/unknown.zip", "pgm/nbbatman.zip",
                        "mame2003/sub/nbbatman.zip", "mame2003/sub/hook.zip", "arcade/inthunt.zip", "nes/.hidden.nes", ".hidden/game.nes", "a/b/c/d/e/f/deep.nes")
            for item in (*candidates, *rejected):
                f = roms / item
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(b"fixture")
            for name in ("nbbatman", "hook", "uccops", "gunforc2", "inthunt", "rtypeleo"):
                with ZipFile(roms / f"mame2003/{name}.zip", "w") as archive:
                    archive.writestr("fixture", b"test content, not a game")
            (roms / "gba/empty.gba").touch()
            (roms / "snes/folder.sfc").mkdir()
            write_initials(tmp / "han_initials.h")
            subprocess.run([cc, "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", str(ROOT/"source"),
                            "-I", str(tmp), str(ROOT/"source/catalog.c"), str(ROOT/"source/rom_scan.c"), str(ROOT/"source/arcade_route.c"), str(ROOT/"source/title_initials.c"),
                            str(ROOT/"tests/rom_scan_test.c"), "-o", str(target)], check=True)
            subprocess.run([str(target), str(roms)], check=True)

if __name__ == "__main__":
    unittest.main()

