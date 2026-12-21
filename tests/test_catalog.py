import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_han_initials import write_initials
from import_gamelists import compile_catalog, read_overrides, relative, write_catalog


class CatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.temp = Path(cls.tmp.name)
        cls.out = cls.temp / "catalog.tsv"
        rows = compile_catalog([("nes", ROOT / "data/fc.xml"), ("snes", ROOT / "data/sfc.xml"),
                                ("gba", ROOT / "data/gba.xml")], read_overrides(ROOT / "data/aliases.tsv"))
        write_catalog(cls.out, rows)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_utf8_and_aliases(self):
        data = self.out.read_text(encoding="utf-8")
        self.assertEqual(len(data.splitlines()), 7)
        self.assertIn("塞尔达传说", data)
        self.assertIn("saierda", data)
        self.assertIn("sedcs", data)
        self.assertIn("Zelda", data)
        self.assertIn("汉化版样例", data)
        self.assertIn("gba/Minish-demo.gba", data)

    def test_reject_non_relative_paths(self):
        for value in ("../outside.nes", "sd:/roms/sample.nes", "/outside.nes", "a\\..\\escape"):
            with self.assertRaises(ValueError):
                relative(value)
        self.assertEqual(relative("./two  spaces.nes"), "two  spaces.nes")

    def test_real_wii_catalogue_code_on_host(self):
        cc = os.environ.get("CC") or shutil.which("gcc") or shutil.which("clang")
        self.assertTrue(cc, "Set CC to a native compiler (not devkitPPC).")
        binary = self.temp / ("catalog_test.exe" if os.name == "nt" else "catalog_test")
        write_initials(self.temp / "han_initials.h")
        subprocess.run([cc, "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", str(ROOT / "source"),
                        "-I", str(self.temp), str(ROOT / "source/catalog.c"), str(ROOT / "source/title_initials.c"), str(ROOT / "tests/catalog_test.c"), "-o", str(binary)], check=True)
        subprocess.run([str(binary), str(self.out)], check=True)

if __name__ == "__main__":
    unittest.main()
