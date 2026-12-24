import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adapt_theme import adapt, export, save_preview
from build_curated_themes import build as build_curated_themes
from build_gallery_theme import build_gallery
from export_theme_bundle import build as theme_bundle
from import_gamelists import compile_catalog, game_details
from texture import COVER, BACKDROP, gx_rgba8
from theme_icons import SYSTEM_KEYS, render_logo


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

    def test_nested_theme_pack_preserves_tile_period_and_reports_ignored_logo(self):
        system = self.root / "nes"
        system.mkdir()
        entry = system / "theme.xml"
        entry.write_text('<theme><include>../shared.xml</include><view name="basic">'
                         '<image name="logo"><path>logo.svg</path></image></view></theme>', encoding="utf-8")
        (system / "logo.svg").write_text("<svg/>", encoding="utf-8")
        (self.root / "shared.xml").write_text('<theme><view name="basic"><image name="background">'
                         '<path>tile.png</path><tile>true</tile></image></view></theme>', encoding="utf-8")
        art = Image.new("RGBA", (32,32), (250, 0, 0, 255))
        art.paste((0,0,250,255), (16,0,32,32))
        art.save(self.root / "tile.png")
        data, bg, warnings = adapt(entry, self.root)
        self.assertTrue(bg)
        self.assertIn("logo: nes/logo.svg (not rendered)", warnings)
        preview = self.root / "preview.png"
        save_preview(data, preview)
        with Image.open(preview) as img:
            pts = [img.getpixel((x, 0)) for x in (0, 16, 32, 48, 319)]
        self.assertEqual(pts[0], pts[2])
        self.assertEqual(pts[1], pts[3])
        self.assertEqual(pts[1], pts[4])
        self.assertNotEqual(pts[0], pts[1])

    def test_per_system_bundle_has_shared_style_and_distinct_badges(self):
        for key, color in ((".", "304060"), ("nes", "993322"), ("snes", "226633")):
            folder = self.root / key
            folder.mkdir(exist_ok=True)
            (folder/"theme.xml").write_text(f"""<theme><view name="basic"><rectangle name="background">
                    <color>{color}</color></rectangle></view></theme>""",encoding="utf-8")
        out = self.root/"out"
        theme_bundle(self.root,out)
        pack = out/"apps/emulation_wii/themes/custom"
        self.assertTrue((pack/"base.ewt").is_file())
        self.assertNotEqual((pack/"nes.ewt").read_bytes(), (pack/"snes.ewt").read_bytes())
        self.assertFalse((pack/"gba.ewt").exists())
        self.assertEqual((pack/"gba.gx").stat().st_size,128*48*4)
        self.assertNotEqual((pack/"snes.gx").read_bytes(),(pack/"gba.gx").read_bytes())
        with self.assertRaises(ValueError):
            theme_bundle(self.root,out)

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

    def test_redesigned_icons_are_distinct_and_nonempty(self):
        seen = set()
        for key in SYSTEM_KEYS:
            img = render_logo(key)
            self.assertEqual(img.size, (128, 48))
            self.assertEqual(img.mode, "RGBA")
            alpha_nonzero = sum(1 for a in img.getchannel("A").getdata() if a > 0)
            self.assertGreater(alpha_nonzero, 500, key)
            data = img.tobytes()
            self.assertNotIn(data, seen, key)
            seen.add(data)

    def test_gallery_theme_bundle_deterministic_and_complete(self):
        out1 = self.root / "g1"
        out2 = self.root / "g2"
        build_gallery(out1)
        build_gallery(out2)
        d1 = out1 / "apps/emulation_wii/themes/gallery"
        d2 = out2 / "apps/emulation_wii/themes/gallery"
        ewts = set()
        for key in SYSTEM_KEYS:
            ewt1 = (d1 / f"{key}.ewt").read_bytes()
            gx1 = (d1 / f"{key}.gx").read_bytes()
            self.assertEqual(ewt1[:4], b"EWT1")
            self.assertEqual(len(ewt1), 28 + BACKDROP[0] * BACKDROP[1] * 4)
            self.assertEqual(len(gx1), 128 * 48 * 4)
            self.assertEqual(ewt1, (d2 / f"{key}.ewt").read_bytes())
            self.assertEqual(gx1, (d2 / f"{key}.gx").read_bytes())
            ewts.add(ewt1)
        self.assertEqual(len(ewts), len(SYSTEM_KEYS))

    def test_curated_themes_bundle_has_remastered_ewts_and_themed_icons(self):
        out = self.root / "curated"
        records = build_curated_themes(out)
        self.assertEqual(len(records), 4)
        base_dir = out / "apps/emulation_wii/themes/curated"
        nes_icons = set()
        for rec in records:
            theme = rec["theme"]
            ewt = (base_dir / f"{theme}.ewt").read_bytes()
            self.assertEqual(ewt[:4], b"EWT1")
            self.assertEqual(len(ewt), 28 + BACKDROP[0] * BACKDROP[1] * 4)
            self.assertEqual(rec["icon_count"], len(SYSTEM_KEYS))
            for sk in SYSTEM_KEYS:
                gx = (base_dir / theme / f"{sk}.gx").read_bytes()
                self.assertEqual(len(gx), 128 * 48 * 4)
            nes_icons.add((base_dir / theme / "nes.gx").read_bytes())
        self.assertEqual(len(nes_icons), 4)
