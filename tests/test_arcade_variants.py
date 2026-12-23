import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_han_initials import write_initials
from prepare_arcade_variants import plan, apply

class VariantTest(unittest.TestCase):
    def test_paths_titles_and_cache(self):
        cc = os.environ.get("CC") or shutil.which("gcc") or shutil.which("clang")
        self.assertTrue(cc)
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            roms = tmp / "roms"
            for rel in ("pgm/kov.zip", "pgm/hack_a/kov.zip", "pgm/hack_b/kov.zip",
                        "psikyo/variant/gunbird.zip"):
                path = roms / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                with ZipFile(path, "w") as archive:
                    archive.writestr("fixture.txt", "Synthetic test: " + rel)
            write_initials(tmp / "han_initials.h")
            exe = tmp / ("variants.exe" if os.name == "nt" else "variants")
            paths = [ROOT / "source" / name for name in
                     ("catalog.c", "rom_scan.c", "arcade_route.c", "title_initials.c")]
            subprocess.run([cc, "-std=c11", "-Wall", "-Wextra", "-Werror",
                            "-I", str(ROOT / "source"), "-I", str(tmp),
                            *map(str, paths), str(ROOT / "tests/arcade_variants_test.c"),
                            "-o", str(exe)], check=True)
            subprocess.run([str(exe), str(roms)], check=True)

    def test_existing_save_configs_are_untouched(self):
        with tempfile.TemporaryDirectory() as td:
            sd = Path(td)
            for name in ("hack_a", "hack_b"):
                d = sd / "roms/pgm" / name
                d.mkdir(parents=True)
                (d / "fixture.zip").touch()
            cfg = sd / "apps/emulation_wii/cores/fbneo_pgm/config/FinalBurn Neo (pgm subset)"
            cfg.mkdir(parents=True)
            (cfg.parent.parent / "retroarch.cfg").write_text('rgui_config_directory = "sd:/apps/emulation_wii/cores/fbneo_pgm/config"\n')
            (cfg / "fixture.cfg").write_text("custom")
            with self.assertRaises(ValueError):
                plan(sd, "pgm")
            (cfg / "fixture.cfg").unlink()
            rows = plan(sd, "pgm")
            self.assertEqual(len(rows), 2)
            self.assertFalse((cfg / "hack_a.cfg").exists())
            apply(rows)
            self.assertIn('savefiles_in_content_dir = "true"', (cfg / "hack_a.cfg").read_text())
            self.assertIn('savestates_in_content_dir = "true"', (cfg / "hack_b.cfg").read_text())
            self.assertEqual(plan(sd, "pgm"), [])
            self.assertFalse((cfg / "pgm.cfg").exists())

if __name__ == "__main__":
    unittest.main()
