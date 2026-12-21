import json
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from arcade_cover_adapter import Artwork, export, plan


class ArcadeCoverTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.roms = self.root / "roms"
        for name in ("mame2003plus/a/nbbatman.zip", "psikyo/DRAGNB LZ.zip", "pgm/kov.zip",
                     "pgm/pgm.zip", "nes/not-arcade.zip", "mame2003plus/a/missing.zip"):
            p = self.roms / name
            p.parent.mkdir(exist_ok=True, parents=True)
            p.write_bytes(b"input remains untouched")
        meta = self.root / "apps" / "emulation_wii" / "catalog.tsv"
        meta.parent.mkdir(parents=True)
        meta.write_text("EMULATION_WII_V1\nM92\t棒球小子\t\t\t\t\t\tmame2003plus/a/nbbatman.zip\n", encoding="utf-8")
        self.images = self.root / "media"
        self.images.mkdir()

    def image(self, filename, color="#3f78de"):
        p = self.images / filename
        p.parent.mkdir(exist_ok=True, parents=True)
        Image.new("RGB", (320, 180), color).save(p)
        return p

    def test_folder_exact_precedes_basename_and_ambiguous_never_guesses(self):
        a = self.image("mame2003plus/a/nbbatman.png")
        self.image("other/nbbatman.png")
        self.image("pgm1/kov.png")
        self.image("pgm2/kov.png")
        self.image("dragnb lz.png")
        result = {row.rom: row for row in plan(self.roms, Artwork(self.images))}
        self.assertEqual(len(result), 4)
        self.assertEqual(result["mame2003plus/a/nbbatman.zip"].art, a)
        self.assertEqual(result["mame2003plus/a/nbbatman.zip"].title, "棒球小子")
        self.assertEqual(result["pgm/kov.zip"].state, "ambiguous")
        self.assertEqual(result["psikyo/DRAGNB LZ.zip"].state, "matched")

    def test_zip_export_ignores_traversal_and_writes_only_isolated_gx(self):
        pack = self.root / "previews.zip"
        image = self.image("pic.png")
        with ZipFile(pack, "w") as z:
            z.write(image, "snaps/nbbatman.png")
            z.write(image, "../missing.png")
            z.writestr("kov.png", "not an image")
        art = Artwork(pack)
        out = self.root / "output"
        dest, report = export(plan(self.roms, art), art, out)
        target = dest / "apps/emulation_wii/covers/mame2003plus/a/nbbatman.zip.gx"
        self.assertEqual(target.stat().st_size, 160 * 208 * 4)
        self.assertEqual([r["status"] for r in report].count("exported"), 1)
        self.assertEqual([r["status"] for r in report].count("invalid"), 1)
        self.assertTrue(any(r["rom"].endswith("missing.zip") and r["status"] == "missing" for r in report))
        self.assertEqual(json.loads((dest / "report.json").read_text(encoding="utf-8")), report)
        self.assertEqual((self.roms / "pgm/kov.zip").read_bytes(), b"input remains untouched")
        second, _ = export(plan(self.roms, art), art, out)
        self.assertNotEqual(dest, second)

    def test_xml_matches_exported_names_and_refuses_outside_media(self):
        self.image("arbitrary name.png")
        self.image("small.png")
        (self.root / "outside.png").write_bytes(b"outside")
        gamelist = self.images / "gamelist.xml"
        gamelist.write_text("""<gameList>
          <game><path>./a/nbbatman.zip</path><image>./arbitrary name.png</image></game>
          <game><path>./kov.zip</path><image>../outside.png</image></game>
          <game><path>./DRAGNB LZ.zip</path><image>./not-found.png</image><thumbnail>small.png</thumbnail></game>
          </gameList>""", encoding="utf-8")
        art = Artwork(gamelist)
        rows = {r.rom: r for r in plan(self.roms, art)}
        self.assertEqual(rows["mame2003plus/a/nbbatman.zip"].state, "matched")
        self.assertEqual(rows["pgm/kov.zip"].state, "missing")
        self.assertEqual(rows["psikyo/DRAGNB LZ.zip"].art.name, "small.png")

    def test_cover_preview_preserves_wide_screenshot_aspect(self):
        self.image("kov.png")
        art = Artwork(self.images)
        canvas = art.canvas(art.match("pgm/kov.zip", "x").art)
        self.assertEqual(canvas.getbbox(), (0, 59, 160, 149))
        self.assertEqual(canvas.getpixel((0, 0))[3], 0)


if __name__ == "__main__":
    unittest.main()
