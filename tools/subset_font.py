#!/usr/bin/env python3
"""Subset an OFL font for the Wii interface and the specified catalogue."""
import argparse
import os
import re
import sys
from pathlib import Path
from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))

def scan_title_chars(rom_root: Path) -> set[int]:
    formats = {".nes", ".sfc", ".smc", ".gba"}
    names = set()
    for folder, dirs, files in os.walk(rom_root, followlinks=False):
        depth = len(Path(folder).relative_to(rom_root).parts)
        dirs[:] = [d for d in dirs if depth < 5 and not d.startswith(".")]
        for name in files:
            p = Path(name)
            if not name.startswith(".") and p.suffix.lower() in formats:
                names.update(ord(c) for c in p.stem if c.isprintable())
    # GB2312 Level 1 covers common future simplified-Chinese filenames cheaply.
    common = {ord(c) for hi in range(0xB0, 0xD8) for lo in range(0xA1, 0xFF)
              for c in bytes((hi, lo)).decode("gb2312", errors="ignore")}
    return names | common | set(range(0x3000, 0x3100)) | set(range(0xFF01, 0xFF61))


def make_font(source: Path, catalogue: Path, output: Path, details: Path | None = None,
              scan_rom_root: Path | None = None, previous_font: Path | None = None) -> None:
    corpus = (ROOT / "source" / "main.c").read_text(encoding="utf-8")
    corpus += catalogue.read_text(encoding="utf-8")
    corpus += (ROOT / "source" / "m92_game.h").read_text(encoding="utf-8")
    for header in ("pgm_verified.h", "psikyo_verified.h"):
        index = ROOT / "source" / header
        if not index.is_file():
            continue
        for title in re.findall(r'\{\s*"[^"]+"\s*,\s*"((?:\\.|[^"])*)"', index.read_text(encoding="ascii")):
            corpus += title.encode("ascii").decode("unicode_escape").encode("latin-1").decode("utf-8")
    if details is not None:
        chars_found = set()
        for file in details.rglob("*.ewd"):
            chars_found.update(file.read_text(encoding="utf-8"))
        corpus += "".join(sorted(chars_found))
    corpus += "".join(chr(cp) for cp in range(32, 127))
    font = TTFont(source)
    cmap = font.getBestCmap()
    chars = {ord(s) for s in corpus if s.isprintable()}
    absent = sorted(chars - set(cmap))
    if absent:
        raise ValueError("font coverage missing: " + ", ".join(f"U+{n:04X}" for n in absent[:16]))
    if previous_font is not None:
        with TTFont(previous_font) as current:
            chars.update(current.getBestCmap().keys() & cmap.keys())
    if scan_rom_root is not None:
        if not scan_rom_root.is_dir():
            raise ValueError(f"ROM folder not found: {scan_rom_root}")
        optional = scan_title_chars(scan_rom_root)
        chars.update(optional & cmap.keys())
    if 0xFFFD in cmap:
        chars.add(0xFFFD)
    # OFL reserved names must not identify this modified, redistributed subset.
    names = font["name"]
    renamed = {1: "Emulation Wii UI", 2: "Regular", 3: "Emulation Wii UI Regular",
               4: "Emulation Wii UI Regular", 6: "EmulationWiiUI-Regular"}
    names.names = [r for r in names.names if r.nameID not in {*renamed, 16, 17, 18, 20, 21, 22, 25}]
    for name_id, value in renamed.items():
        names.setName(value, name_id, 3, 1, 0x409)
    sub = subset.Subsetter()
    sub.populate(unicodes=chars)
    sub.subset(font)
    output.parent.mkdir(parents=True, exist_ok=True)
    font.save(output)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--font", type=Path, required=True)
    p.add_argument("--catalog", type=Path, required=True)
    p.add_argument("--details", type=Path, help="include text used by the exported detail files")
    p.add_argument("--scan-rom-root", type=Path, help="include SD filenames and common CJK glyphs")
    p.add_argument("--previous-font", type=Path, help="retain glyphs in an existing UI font")
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    make_font(a.font, a.catalog, a.out, a.details, a.scan_rom_root, a.previous_font)
