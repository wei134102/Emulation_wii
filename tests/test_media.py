import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adapt_theme import adapt, export
from import_gamelists import compile_catalog, game_details
from texture import COVER, BACKDROP, gx_rgba8


class MediaTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)

    def test_gx_pixel_order(self):
        im = Image.new("RGBA", (4, 4), (22, 33, 44, 55))
        im.putpixel((1, 0), (1, 2, 3, 4))
        packed = gx_rgba8(im)
        self.assertEqual(len(packed), 64)
        self.assertEqual(packed[:6], bytes((55, 22, 4, 1, 55, 22)))
        self.assertEqual(packed[32:38], bytes((33, 44, 2, 3, 33, 44)))

    def test_theme_colors_includes_variables_and_background(self):
        (self.root / "theme.xml").write_text(
            '<theme><variables><accent>FF7044</accent></variables><include>inc.xml</include>'
            '<variant name="skip"/></theme>', encoding="utf-8")
        (self.root / "inc.xml").write_text(
            '<theme><view name="gamelist"><textlist name="list"><selectorColor>${accent}</selectorColor>'
            '</textlist><image name="background"><path>bg.png</path></image></view></theme>', encoding="utf-8")
        Image.new("RGB", (400, 300), (200, 77, 35)).save(self.root / "bg.png")
        file, has_backdrop, notes = export(self.root / "theme.xml", self.root, self.root / "export")
        data = file.read_bytes()
        self.assertTrue(has_backdrop)
        self.assertTrue(notes)
        self.assertEqual(len(data), 28 + BACKDROP[0] * BACKDROP[1] * 4)
        self.assertEqual(data[:4], b"EWT1")
        self.assertGreater(data[12], data[14])

    def test_unsupported_theme_raises_without_export(self):
        (self.root / "theme.xml").write_text(
            "<theme><view name='system'><image name='background'><path>../outside.svg</path>"
            "</image></view></theme>", encoding="utf-8")
        with self.assertRaises(ValueError):
            adapt(self.root / "theme.xml", self.root)

    def test_description_export_is_optional_and_bounded(self):
        chinese = chr(0x6d4b) + chr(0x8bd5)
        node = ET.fromstring("<game><developer>  Studio </developer><publisher>Label</publisher>"
                             "<genre>Action</genre><releasedate>19910623T000000</releasedate>"
                             "<players>1-2</players><desc> Test  text. </desc></game>")
        self.assertEqual(game_details(node), b"EWD1\nStudio\nLabel\nAction\n1991-06-23\n1-2\nTest text.")
        self.assertIsNone(game_details(ET.fromstring("<game><name>Name only</name></game>")))
        node.find("desc").text = chinese * 1600
        info = game_details(node).decode("utf-8").splitlines()
        self.assertLessEqual(len(info[-1].encode("utf-8")), 2400)
        self.assertTrue(info[-1].endswith(chr(0x2026)))

    def test_same_display_name_keeps_independent_details(self):
        paths = [self.root / "nes.xml", self.root / "snes.xml"]
        for i, path in enumerate(paths):
            path.write_text("<gameList><game><name>Same</name><path>Token.rom</path>"
                            f"<desc>Synopsis {i}</desc></game></gameList>", encoding="utf-8")
        info = {}
        rows = compile_catalog(list(zip(("nes","snes"),paths)), detail_sources=info)
        self.assertEqual(len(rows),2)
        self.assertTrue(info["nes/Token.rom"].endswith(b"Synopsis 0"))
        self.assertTrue(info["snes/Token.rom"].endswith(b"Synopsis 1"))

    def test_import_covers_skips_bad_image_without_breaking_catalogue(self):
        Image.new("RGB", (200, 150), (171, 12, 55)).save(self.root / "art.png")
        (self.root / "bad.png").write_bytes(b"wrong format")
        (self.root / "gamelist.xml").write_text(
            "<gameList><game><name>Good</name><path>one/a.gb</path><image>art.png</image></game>"
            "<game><name>Bad</name><path>b.gb</path><image>bad.png</image></game></gameList>", encoding="utf-8")
        run = subprocess.run([sys.executable, str(ROOT / "tools/import_gamelists.py"), "--list",
                              "gba=" + str(self.root / "gamelist.xml"), "--out", str(self.root / "out.tsv"),
                              "--covers", str(self.root / "covers")], check=True, capture_output=True)
        good = self.root / "covers/gba/one/a.gb.gx"
        self.assertEqual(good.stat().st_size, COVER[0] * COVER[1] * 4)
        self.assertFalse((self.root / "covers/gba/b.gb.gx").exists())
        self.assertIn(b"1/2 covers", run.stdout)
        self.assertIn("gba/b.gb", (self.root / "out.tsv").read_text(encoding="utf-8"))
