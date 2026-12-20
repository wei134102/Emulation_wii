"""The portable export must respect the card override format and its precedence."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location(
    "arcade_export", Path(__file__).resolve().parents[1]/"tools/export_arcade_test_results.py")
export = importlib.util.module_from_spec(spec)
spec.loader.exec_module(export)


class ArcadeExportTest(unittest.TestCase):
    def test_card_uses_runtime_enum_and_exact_path(self):
        self.assertEqual(export.parse_marks(
            b"EWARCADE1\n1\tpgm/test.zip\n2\tpgm_batch_test/test.zip\n3\tpsikyo/test.zip\n"),
            {"pgm/test.zip": "playable", "pgm_batch_test/test.zip": "pending",
             "psikyo/test.zip": "problem"})

    def test_malformed_or_unsafe_marks_are_rejected(self):
        for raw in (b"EWARCADE1\n3\tpgm/../x.zip\n", b"EWARCADE1\n1\tpgm/x.zip",
                    b"EWARCADE1\n1\tpgm/x.zip\n3\tpgm/x.zip\n", b"bad\n",
                    b"EWARCADE1\n3\tpgm//x.zip\n"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                export.parse_marks(raw)

    def test_manual_only_wins_if_matched_and_unambiguous(self):
        self.assertEqual(export.resolve_status("pending", ["problem"]),
                         ("problem", "sd_manual_exact_match"))
        self.assertEqual(export.resolve_status("playable", ["pending"]),
                         ("pending", "sd_manual_exact_match"))
        self.assertEqual(export.resolve_status("pending", ["playable", "problem"]),
                         ("pending", "manual_conflict_check_paths"))
        self.assertEqual(export.resolve_status("pending", []), ("pending", "baseline"))

