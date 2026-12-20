import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from export_library import APP, fresh_export


class ExportTest(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.xml=self.root/"list.xml"
        self.font=self.root/"font.ttf"
        self.license=self.root/"OFL.txt"
        self.font.touch()
        self.license.write_text("test license")
        self.out=self.root/"fresh"
        self.roms=self.root/"roms"
        self.roms.mkdir()
        self.xml.write_text("<gameList><game><path>A.nes</path><desc>Summary</desc>"
                            "<image>missing.png</image></game></gameList>",encoding="utf-8")

    def go(self):
        with patch("export_library.make_font", side_effect=lambda font,catalog,out,details,scan_rom_root=None:out.write_bytes(b"user-font")) as make_font:
            report = fresh_export([("nes",self.xml)],self.out,self.font,self.license,rom_root=self.roms)
            self.assertEqual(make_font.call_args.kwargs["scan_rom_root"], self.roms)
            return report

    def test_export_and_report(self):
        result=self.go()
        self.assertEqual((result["games"],result["covers"],result["details"],result["roms_missing"]),(1,0,1,1))
        self.assertEqual(json.loads((self.out/"Export-Report.json").read_text())["warnings"],
                         [["rom_not_found","nes/A.nes"],["cover_unreadable","nes/A.nes"]])
        self.assertTrue((self.out/APP/"details/nes/A.nes.ewd").read_bytes().endswith(b"Summary"))
        self.assertEqual((self.out/APP/"font.ttf").read_bytes(),b"user-font")
        with self.assertRaises(FileExistsError):
            self.go()

    def test_fat_case_conflicts_fail_without_output(self):
        self.xml.write_text("<gameList><game><path>A.nes</path></game>"
                            "<game><path>a.nes</path></game></gameList>")
        with self.assertRaisesRegex(ValueError,"Paths conflict"):
            self.go()
        self.assertFalse(self.out.exists())

    def test_font_failure_leaves_no_output(self):
        with patch("export_library.make_font",side_effect=ValueError("missing glyph")):
            with self.assertRaisesRegex(ValueError,"missing glyph"):
                fresh_export([("nes",self.xml)],self.out,self.font,self.license)
        self.assertFalse(self.out.exists())
