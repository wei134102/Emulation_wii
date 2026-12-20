#!/usr/bin/env python3
"""Convert EmulationStation gamelists to a small offline Wii search catalogue."""
from __future__ import annotations

import argparse
import csv
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "external" / "pypinyin"
if (VENDOR / "pypinyin" / "__init__.py").is_file():
    sys.path.insert(0, str(VENDOR))
from pypinyin import Style, lazy_pinyin

MAGIC = "EMULATION_WII_V1"
MAX_ROWS = 12000
SYSTEMS = {"nes": "FC", "famicom": "FC", "snes": "SFC", "sfc": "SFC", "gba": "GBA", "pgm": "PGM", "psikyo": "PSIKYO"}


def clean(s: str) -> str:
    return " ".join(s.split())


def ascii_key(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s.lower()) if c.isascii() and c.isalnum())


def keys(s: str) -> tuple[str, str]:
    words = [ascii_key(w) for w in lazy_pinyin(s, style=Style.NORMAL, errors=lambda t: re.findall(r"[A-Za-z0-9]+", t))]
    return "".join(words), "".join(w[0] for w in words if w)


def relative(s: str) -> str:
    p = PurePosixPath(s.replace("\\", "/"))
    if p.is_absolute() or not p.parts or ".." in p.parts or ":" in s or any(ord(c) < 32 for c in s):
        raise ValueError(f"expected safe relative path: {s!r}")
    return p.as_posix()


def read_overrides(path: Path | None) -> dict[tuple[str, str], tuple[str, str, str]]:
    if path is None:
        return {}
    out = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            key = (row["system"].lower(), relative(row["path"]))
            out[key] = tuple(clean(row.get(k) or "") for k in ("title", "aliases", "edition"))
    return out


def compile_catalog(sources: list[tuple[str, Path]], overrides=None, cover_sources=None, detail_sources=None) -> list[tuple[str, ...]]:
    overrides = overrides or {}
    out = {}
    for system, file in sources:
        system = system.lower()
        if not re.fullmatch(r"[a-z0-9_-]{1,24}", system):
            raise ValueError(f"invalid system: {system!r}")
        for game in ET.parse(file).getroot().findall("game"):
            rawpath = (game.findtext("path") or "").strip()
            if not rawpath:
                continue
            path = relative(rawpath)
            if (system, path) in out:
                raise ValueError(f"duplicate catalogue path: {system}/{path}")
            original = clean(game.findtext("name") or PurePosixPath(path).stem)
            custom, aliases, edition = overrides.get((system, path), ("", "", ""))
            title = custom or original
            aliases = clean(aliases or (original if custom and original != custom else ""))
            edition = edition or clean(game.findtext("region") or "")
            pinyin, initials = keys(title)
            alias_keys = " ".join(dict.fromkeys(
                k for alias in re.split(r"[|;,]", aliases)
                for k in (ascii_key(alias), *keys(alias)) if k
            ))
            platform = SYSTEMS.get(system, system.upper())
            row = (platform, title, edition, pinyin, initials, aliases, alias_keys, relative(f"{system}/{path}"))
            # Match the Wii reader's byte caps; never truncate UTF-8 or a ROM path.
            if any(len(x.encode("utf-8")) >= lim for x, lim in zip(row, (24, 192, 96, 192, 96, 256, 256, 512))):
                raise ValueError(f"catalogue field too long: {system}/{path}")
            image = (game.findtext("image") or game.findtext("thumbnail") or "").strip()
            if image and cover_sources is not None:
                cover_sources[row[7]] = (file.parent / image).resolve()
            if detail_sources is not None:
                info = game_details(game)
                if info is not None:
                    detail_sources[row[7]] = info
            out[system, path] = row
    if len(out) > MAX_ROWS:
        raise ValueError(f"catalogue contains {len(out)} rows; limit is {MAX_ROWS}")
    return sorted(out.values(), key=lambda x: (x[0], x[3], x[1], x[2], x[7]))


DETAIL_FIELDS = ("developer", "publisher", "genre", "releasedate", "players", "desc")


def game_details(game: ET.Element) -> bytes | None:
    fields = []
    for tag in DETAIL_FIELDS:
        value = clean("".join(c for c in (game.findtext(tag) or "") if c.isprintable() or c.isspace()))
        if tag == "releasedate" and re.fullmatch(r"[0-9]{8}(?:T[0-9]{6})?", value):
            value = value[:4] + "-" + value[4:6] + "-" + value[6:8]
        limit = 2400 if tag == "desc" else 160
        encoded = value.encode("utf-8")
        if len(encoded) > limit:
            value = encoded[:limit-3].decode("utf-8", errors="ignore") + "\u2026"
        fields.append(value)
    return ("EWD1\n" + "\n".join(fields)).encode("utf-8") if any(fields) else None


def write_catalog(path: Path, rows: list[tuple[str, ...]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(MAGIC + "\n" + "".join("\t".join(row) + "\n" for row in rows), encoding="utf-8", newline="\n")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--list", action="append", required=True, metavar="SYSTEM=GAMELIST.XML")
    p.add_argument("--aliases", type=Path, help="UTF-8 TSV with system/path/title/aliases/edition columns")
    p.add_argument("--covers", type=Path, help="export Wii-ready cover textures into this directory")
    p.add_argument("--details", type=Path, help="export per-ROM Wii description and metadata files")
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    inputs = []
    for value in args.list:
        system, sep, name = value.partition("=")
        if not sep or not name:
            p.error("--list must be SYSTEM=GAMELIST.XML")
        inputs.append((system, Path(name)))
    try:
        covers = {} if args.covers else None
        details = {} if args.details else None
        rows = compile_catalog(inputs, read_overrides(args.aliases), covers, details)
        if not rows:
            p.error("no games found")
        write_catalog(args.out, rows)
    except (OSError, ET.ParseError, ValueError, KeyError) as e:
        p.error(str(e))
    print(f"{len(rows)} rows -> {args.out}")
    if details is not None:
        from texture import write_asset
        for path, data in details.items():
            write_asset(args.details / (path + ".ewd"), data)
        print(f"{len(details)}/{len(rows)} descriptions -> {args.details}")
    if covers is not None:
        from PIL import Image
        from texture import cover_texture, write_asset
        count = 0
        for path, source in covers.items():
            try:
                write_asset(args.covers / (path + ".gx"), cover_texture(source))
                count += 1
            except (OSError, ValueError, Image.DecompressionBombError) as e:
                print(f"No cover for {path}: {e}", file=sys.stderr)
        print(f"{count}/{len(rows)} covers -> {args.covers}")


if __name__ == "__main__":
    main()
