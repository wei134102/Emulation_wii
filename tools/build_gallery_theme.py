#!/usr/bin/env python3
"""Build the original '经典典藏' (Classic Gallery) Wii theme bundle.

Outputs:
  <out>/apps/emulation_wii/themes/gallery/
      base.ewt, nes.ewt, snes.ewt, gba.ewt, pgm.ewt,
      psikyo.ewt, mame.ewt, cps.ewt, neogeo.ewt
      base.gx, nes.gx, snes.gx, gba.gx, pgm.gx,
      psikyo.gx, mame.gx, cps.gx, neogeo.gx
  <out>/preview/
      <key>.png, <key>-logo.png, gallery-sheet.png
  <out>/gallery-report.json
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import sys
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from texture import BACKDROP, gx_rgba8
from theme_icons import SYSTEM_KEYS, render_logo

# Each entry: (BG, PANEL, FOCUS, EDGE, LIGHT, MUTED, glow_hex, accent2_hex, display_label)
PALETTES = {
    "base":   ("#101724", "#1B2638", "#224658", "#6CEAD0", "#F4F8FF", "#B5C6D8", "#2F7B88", "#1F3B5C", "全部 ALL"),
    "nes":    ("#1B1016", "#2B1922", "#592232", "#FF8B94", "#FFF5F6", "#D9B9BF", "#A32A3E", "#4A1826", "FC / NES"),
    "snes":   ("#141224", "#211E39", "#3B316B", "#B3A7FF", "#F6F5FF", "#C3BEE0", "#5C47AD", "#2B3C78", "SFC / SNES"),
    "gba":    ("#0E1726", "#182740", "#1E4B78", "#6EDBFF", "#F2FAFF", "#B2CBE0", "#2278C4", "#2D3D88", "GBA"),
    "pgm":    ("#1E120E", "#301E17", "#61331F", "#FFC26B", "#FFF7EC", "#D8C0AD", "#B5511F", "#6E3514", "PGM"),
    "psikyo": ("#0D1B19", "#172E2B", "#1B5246", "#73F0B5", "#F2FFF9", "#B2D6C8", "#1E8E6E", "#194C5E", "彩京 PSIKYO"),
    "mame":   ("#0E1526", "#182442", "#22427A", "#FFD466", "#F6F9FF", "#B9C9E3", "#2A60B8", "#7A5218", "MAME 街机"),
    "fbneo":  ("#171627", "#29263D", "#49336B", "#FCA477", "#FFF5EE", "#D6C6E3", "#8552B0", "#C36D4A", "FBNeo 街机"),
    "cps":    ("#0F1528", "#192344", "#273E80", "#7BB6FF", "#F4F8FF", "#BACAE6", "#265CD1", "#9C2F42", "CPS 街机"),
    "neogeo": ("#15141A", "#22202A", "#4A3B22", "#F2CC72", "#FFFBF0", "#CFC6B2", "#A87E29", "#302D3E", "Neo Geo"),
    'md': ('#141822', '#252B38', '#3C4358', '#F48792', '#F5F7FF', '#C6CDDD', '#5C668D', '#AA3548', 'Mega Drive'),
    'pce': ('#171B20', '#2D3239', '#48494B', '#F0C6A0', '#FFF9F1', '#DAD0C4', '#948477', '#B7464B', 'PC Engine'),
    'sms': ('#1C141A', '#30252E', '#54313C', '#FF8E91', '#FFF5F5', '#D9C6CE', '#8F3948', '#3B5264', 'Master System'),
    'gg': ('#121B20', '#26323B', '#315259', '#85D7C4', '#F2FCFA', '#B9D5D0', '#377D7A', '#4C487D', 'Game Gear'),
    'gb': ('#1C2119', '#30392A', '#46553B', '#CFD99A', '#F8F9E6', '#C8D0B4', '#728A4C', '#66536D', 'Game Boy'),
    'gbc': ('#1D162B', '#322444', '#514071', '#C0A7FF', '#FAF4FF', '#D4C5E9', '#7953BC', '#397F83', 'Game Boy Color'),
    's32x': ('#16191F', '#292E37', '#4C4237', '#F2CB7E', '#FFF8EB', '#D9CDAC', '#99743F', '#35576E', 'Sega 32X'),
    'ngp': ('#17202A', '#2B3844', '#344F66', '#9DD7FE', '#F1F8FF', '#C4D7E8', '#457FAD', '#7B6C48', 'Neo Geo Pocket'),
    'lynx': ('#201B17', '#342B24', '#584433', '#F8B77C', '#FFF4E8', '#DDCABB', '#AD693D', '#4D7867', 'Atari Lynx'),
    'ws': ('#152025', '#283943', '#355468', '#A7E4F5', '#F1FCFF', '#C2D8E0', '#427991', '#5956A3', 'WonderSwan'),
    'vb': ('#210F19', '#361D2B', '#612D40', '#FF8C9F', '#FFF1F4', '#E0BFC9', '#AC344F', '#553052', 'Virtual Boy'),
    'fds': ('#221818', '#362927', '#5D3437', '#FFCB79', '#FFF5E9', '#DFC9BC', '#A94D43', '#8B6431', 'Famicom Disk'),
}


def _rgb(hexcode: str) -> tuple[int, int, int]:
    h = hexcode.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _relative_luminance(rgb: tuple[int, int, int]) -> float:
    def ch(v: int) -> float:
        s = v / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def _contrast_ratio(c1: str, c2: str) -> float:
    l1 = _relative_luminance(_rgb(c1))
    l2 = _relative_luminance(_rgb(c2))
    hi, lo = max(l1, l2), min(l1, l2)
    return round((hi + 0.05) / (lo + 0.05), 2)


def render_backdrop(key: str) -> Image.Image:
    """Render a smooth 320x240 atmospheric backdrop with subtle micro-grid."""
    bg_hex, _, _, edge_hex, _, _, glow_hex, accent2_hex, _ = PALETTES[key]
    bg = _rgb(bg_hex)
    glow = _rgb(glow_hex)
    acc2 = _rgb(accent2_hex)
    edge = _rgb(edge_hex)

    w, h = BACKDROP
    img = Image.new("RGBA", (w, h))
    px = img.load()

    # Precompute focal points for dual ambient glow
    gx1, gy1 = w * 0.28, h * 0.16
    gx2, gy2 = w * 0.80, h * 0.72

    for y in range(h):
        top_band = max(0.0, 1.0 - y / 52.0) ** 2.2
        vignette_y = 1.0 - 0.34 * ((y / h) ** 1.8)
        row_scan = 0.03 if (y % 4 == 0) else 0.0
        for x in range(w):
            d1 = math.hypot((x - gx1) / 190.0, (y - gy1) / 140.0)
            d2 = math.hypot((x - gx2) / 180.0, (y - gy2) / 150.0)
            g1 = max(0.0, 1.0 - d1) ** 2.0
            g2 = max(0.0, 1.0 - d2) ** 2.2
            # Subtle diagonal micro-texture (period 8px)
            diag = 0.025 if ((x + y) % 8 == 0) else (-0.015 if ((x - y) % 16 == 0) else 0.0)
            # Soft vertical edge vignette
            edge_x = abs(x - w * 0.5) / (w * 0.5)
            vig = vignette_y * (1.0 - 0.22 * (edge_x ** 2.4))

            r = bg[0] + glow[0] * g1 * 0.30 + acc2[0] * g2 * 0.22 + edge[0] * top_band * 0.14
            g = bg[1] + glow[1] * g1 * 0.30 + acc2[1] * g2 * 0.22 + edge[1] * top_band * 0.14
            b = bg[2] + glow[2] * g1 * 0.30 + acc2[2] * g2 * 0.22 + edge[2] * top_band * 0.14

            factor = max(0.45, vig + diag - row_scan)
            px[x, y] = (
                max(0, min(255, round(r * factor))),
                max(0, min(255, round(g * factor))),
                max(0, min(255, round(b * factor))),
                255,
            )

    # Crisp subtle top horizon line tinted with system accent
    d = ImageDraw.Draw(img)
    d.line((0, 0, w - 1, 0), fill=(*edge, 130), width=1)
    d.line((0, 1, w - 1, 1), fill=(*edge, 55), width=1)
    return img


def build_ewt(key: str) -> tuple[bytes, Image.Image]:
    palette = PALETTES[key][:6]
    colors = b"".join(bytes((*_rgb(c), 255)) for c in palette)
    backdrop = render_backdrop(key)
    payload = b"EWT1" + colors + gx_rgba8(backdrop)
    assert len(payload) == 28 + BACKDROP[0] * BACKDROP[1] * 4
    return payload, backdrop


def _build_sheet(out: Path, cards: list[tuple[str, Image.Image, Image.Image]]) -> Path:
    """Create a multi-row overview contact sheet for quick visual QA."""
    cw, ch = 320, 160
    pad = 16
    sheet = Image.new("RGBA", (cw * 3 + pad * 4, ch * math.ceil(len(cards)/3) + pad * (math.ceil(len(cards)/3)+1) + 44), (10, 14, 22, 255))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 14), f"Emulation Wii  -  Classic Gallery Theme ({len(cards)} Original Platform Icons)", fill=(235, 245, 255, 255))
    for i, (key, bg, logo) in enumerate(cards):
        col, row = i % 3, i // 3
        x0 = pad + col * (cw + pad)
        y0 = 44 + pad + row * (ch + pad)
        tile = bg.resize((cw, ch), Image.Resampling.LANCZOS)
        td = ImageDraw.Draw(tile)
        pal = PALETTES[key][:6]
        # Mini UI frame representation
        td.rounded_rectangle((12, 12, cw - 12, ch - 12), 10, fill=(*_rgb(pal[1]), 210), outline=(*_rgb(pal[3]), 190), width=2)
        # Paste 128x48 icon crisp & centered-left
        tile.alpha_composite(logo, (24, 34))
        # Palette swatches
        for si, hex_c in enumerate(pal):
            sx = 24 + si * 28
            td.rounded_rectangle((sx, 112, sx + 22, 128), 3, fill=(*_rgb(hex_c), 255), outline=(255, 255, 255, 110), width=1)
        # Focus bar sample on right
        td.rounded_rectangle((176, 40, cw - 24, 72), 6, fill=(*_rgb(pal[2]), 255))
        td.rectangle((176, 40, 180, 72), fill=(*_rgb(pal[3]), 255))
        td.text((190, 50), key.upper(), fill=(*_rgb(pal[4]), 255))
        td.text((190, 74), f"BG {pal[0]}", fill=(*_rgb(pal[5]), 255))
        td.text((190, 92), f"EDGE {pal[3]}", fill=(*_rgb(pal[3]), 255))
        sheet.alpha_composite(tile, (x0, y0))
    path = out / "preview" / "gallery-sheet.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path, format="PNG")
    return path


def build_gallery(out: Path, overwrite: bool = False) -> dict:
    dst = out / "apps" / "emulation_wii" / "themes" / "gallery"
    if dst.exists():
        if not overwrite:
            raise ValueError(f"Refusing to overwrite existing gallery bundle: {dst}")
        shutil.rmtree(dst)
    dst.mkdir(parents=True, exist_ok=True)
    preview_dir = out / "preview"
    preview_dir.mkdir(parents=True, exist_ok=True)

    cards = []
    entries = []
    for key in SYSTEM_KEYS:
        ewt_data, backdrop = build_ewt(key)
        logo = render_logo(key)
        gx_data = gx_rgba8(logo)
        (dst / f"{key}.ewt").write_bytes(ewt_data)
        (dst / f"{key}.gx").write_bytes(gx_data)
        backdrop.save(preview_dir / f"{key}.png", format="PNG")
        logo.save(preview_dir / f"{key}-logo.png", format="PNG")
        cards.append((key, backdrop, logo))
        pal = PALETTES[key]
        entries.append({
            "system": key,
            "label": pal[8],
            "ewt_bytes": len(ewt_data),
            "ewt_sha256": sha256(ewt_data).hexdigest(),
            "logo_bytes": len(gx_data),
            "logo_sha256": sha256(gx_data).hexdigest(),
            "palette": list(pal[:6]),
            "contrast_light_panel": _contrast_ratio(pal[4], pal[1]),
            "contrast_light_focus": _contrast_ratio(pal[4], pal[2]),
            "contrast_edge_panel": _contrast_ratio(pal[3], pal[1]),
        })

    sheet_path = _build_sheet(out, cards)
    report = {
        "theme_id": "gallery",
        "theme_name": "经典典藏",
        "systems": entries,
        "sheet": str(sheet_path),
    }
    (out / "gallery-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--overwrite", action="store_true")
    args = p.parse_args()
    info = build_gallery(args.out, overwrite=args.overwrite)
    print(f"Built gallery theme ({len(info['systems'])} systems) -> {args.out}")
    print(f"Preview sheet: {info['sheet']}")
