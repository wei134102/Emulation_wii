#!/usr/bin/env python3
"""Remastered original artwork, per-theme retro icons, and low-memory Wii EWT bundle.

Generates for each of the 4 curated themes (arcade, dragon, ink, wuxia):
  - apps/emulation_wii/themes/curated/<theme>.ewt         (307,228 B EWT1)
  - apps/emulation_wii/themes/curated/<theme>/<sys>.gx    (24,576 B GX RGBA8 x 22 systems)
  - preview/<theme>.png                                   (640x480 artwork preview)
  - preview/<theme>-icons.png                             (contact sheet of 22 themed retro icons)
  - theme-report.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from build_gallery_theme import _contrast_ratio
from texture import BACKDROP, gx_rgba8
from theme_icons import SYSTEM_KEYS, render_logo

# 640x480 logical design -> 2x supersampled 1280x960 -> native 320x240 EWT.
W, H = 640, 480
S = 2

# Preserved palette focus colors for regression compatibility while enhancing harmony.
PALETTES = {
    "arcade": ("#0A1024", "#121E36", "#243F62", "#6DFFDD", "#F5FCFF", "#C1D5E8"),
    "dragon": ("#200A0F", "#36121A", "#65262A", "#FFC96A", "#FFF2DC", "#EAD4BA"),
    "ink":    ("#0F1D21", "#1E3336", "#31575A", "#A5F0CE", "#F2F9ED", "#C4D9CF"),
    "wuxia":  ("#1E150F", "#2F261E", "#583C29", "#F2C783", "#FFF4DE", "#E0CFB6"),
}
NAMES = {
    "arcade": "霓虹街机",
    "dragon": "金龙贺岁",
    "ink":    "水墨山河",
    "wuxia":  "江湖武侠",
}


def rgb(c: str) -> tuple[int, int, int]:
    return tuple(bytes.fromhex(c.lstrip("#")))  # type: ignore[return-value]


def color(c: str, a: int = 255) -> tuple[int, int, int, int]:
    return (*rgb(c), a)


def scale(p: tuple[float, ...]) -> tuple[int, ...]:
    return tuple(round(v * S) for v in p)


def mix(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))  # type: ignore[return-value]


def smooth_base(
    top_hex: str,
    bot_hex: str,
    spots: list[tuple[float, float, float, str, float]],
    vignette: float = 0.22,
) -> Image.Image:
    """Smooth low-frequency background gradient with radial glows (480i flicker-free)."""
    im = Image.new("RGB", (W, H))
    px = im.load()
    hi, lo = rgb(top_hex), rgb(bot_hex)
    spot_data = [(cx, cy, r, rgb(sh), amt) for cx, cy, r, sh, amt in spots]
    for y in range(H):
        ty = y / (H - 1)
        row_base = mix(hi, lo, ty)
        dy_v = (y - 225.0) / 340.0
        for x in range(W):
            r, g, b = row_base
            for cx, cy, rad, sh, amt in spot_data:
                d = math.hypot(x - cx, y - cy)
                if d < rad:
                    t = ((1.0 - d / rad) ** 2.2) * amt
                    r = round(r + (sh[0] - r) * t)
                    g = round(g + (sh[1] - g) * t)
                    b = round(b + (sh[2] - b) * t)
            vig = (1.0 - vignette) + vignette * max(0.0, 1.0 - math.hypot((x - 320.0) / 460.0, dy_v))
            px[x, y] = (
                max(0, min(255, round(r * vig))),
                max(0, min(255, round(g * vig))),
                max(0, min(255, round(b * vig))),
            )
    return im.resize((W * S, H * S), Image.Resampling.BICUBIC).convert("RGBA")


class Canvas:
    def __init__(self, im: Image.Image):
        self.im = im
        self.d = ImageDraw.Draw(im)
        self.offset = (0.0, 0.0)

    def coords(self, p: tuple[float, ...]) -> tuple[int, ...]:
        return scale(tuple(v + self.offset[i % 2] for i, v in enumerate(p)))

    def poly(self, pts, fill, outline=None, width: float = 1.0):
        self.d.polygon([self.coords(x) for x in pts], fill=fill)
        if outline:
            self.line(list(pts) + [pts[0]], outline, width)

    def line(self, pts, fill, w: float = 1.0):
        self.d.line([self.coords(x) for x in pts], fill=fill, width=max(1, round(w * S)), joint="curve")

    def rect(self, box, fill=None, outline=None, w: float = 1.0, r: float = 0.0):
        kw = {"fill": fill, "outline": outline, "width": max(1, round(w * S))}
        if r > 0:
            self.d.rounded_rectangle(self.coords(box), radius=round(r * S), **kw)
        else:
            self.d.rectangle(self.coords(box), **kw)

    def ellipse(self, box, fill=None, outline=None, w: float = 1.0):
        self.d.ellipse(self.coords(box), fill=fill, outline=outline, width=max(1, round(w * S)))

    def arc(self, box, start: float, end: float, fill, w: float = 1.0):
        self.d.arc(self.coords(box), start, end, fill=fill, width=max(1, round(w * S)))


def bez(p0, p1, p2, p3, n: int = 36):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1.0 - t
        out.append((
            u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0],
            u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1],
        ))
    return out


def add_layer(im: Image.Image, fn, blur: float = 0.0) -> Image.Image:
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    fn(Canvas(ov))
    if blur > 0:
        ov = ov.filter(ImageFilter.GaussianBlur(radius=blur * S))
    return Image.alpha_composite(im, ov)


def outer_frame(c: Canvas, col: tuple[int, int, int, int], inner_col=None):
    c.line([(16, 62), (16, 16), (62, 16)], col, 2.0)
    c.line([(578, 16), (624, 16), (624, 62)], col, 2.0)
    c.line([(16, 418), (16, 464), (62, 464)], col, 2.0)
    c.line([(578, 464), (624, 464), (624, 418)], col, 2.0)
    if inner_col:
        c.line([(22, 54), (22, 22), (54, 22)], inner_col, 1.0)
        c.line([(586, 22), (618, 22), (618, 54)], inner_col, 1.0)
        c.line([(22, 426), (22, 458), (54, 458)], inner_col, 1.0)
        c.line([(586, 458), (618, 458), (618, 426)], inner_col, 1.0)


# ---------------------------------------------------------------------------
# 1. NEON ARCADE (霓虹街机) — Synthwave Horizon + Glowing CRT / PCB Traces
# ---------------------------------------------------------------------------
def art_arcade() -> Image.Image:
    im = smooth_base(
        "#0E1636", "#070B19",
        [
            (320, 265, 360, "#246B9C", 0.55),
            (530, 120, 320, "#6E1F78", 0.45),
            (115, 385, 300, "#128588", 0.42),
        ],
        vignette=0.20,
    )

    def sun_glow(c: Canvas):
        c.ellipse((230, 148, 410, 328), fill=color("#FF4FA6", 65))
        c.ellipse((256, 174, 384, 302), fill=color("#FFB454", 75))
    im = add_layer(im, sun_glow, blur=16.0)

    def mid_layer(c: Canvas):
        sun_cx, sun_cy, sun_r = 320, 238, 66
        for sy in range(sun_cy - sun_r, sun_cy + sun_r, 4):
            dy = sy - sun_cy
            if abs(dy) >= sun_r:
                continue
            if dy > 6 and ((sy - sun_cy) % 12) < 4:
                continue
            dx = math.sqrt(sun_r * sun_r - dy * dy)
            t = (dy + sun_r) / (2 * sun_r)
            col = mix(rgb("#FFE07D"), rgb("#FF4A9E"), t)
            c.line([(sun_cx - dx, sy), (sun_cx + dx, sy)], (*col, 105), 2.2)

        skyline = [
            (0, 290), (24, 290), (24, 262), (52, 262), (52, 278), (74, 278), (74, 245),
            (108, 245), (108, 282), (140, 282), (140, 256), (176, 256), (176, 284),
            (464, 284), (464, 254), (496, 254), (496, 274), (524, 274), (524, 240),
            (562, 240), (562, 268), (596, 268), (596, 250), (640, 250),
            (640, 296), (0, 296),
        ]
        c.poly(skyline, color("#091124", 195), color("#4CE8D6", 65), 1.0)
        c.line([(0, 296), (W, 296)], color("#6DFFDD", 160), 2.2)

        for i in range(-7, 8):
            bx = 320 + i * 76
            tx = 320 + i * 18
            c.line([(tx, 296), (bx, 480)], color("#48D9E8", 52), 1.2)
        for gy in (304, 316, 332, 352, 378, 412, 454):
            c.line([(0, gy), (W, gy)], color("#C463F2", 42), 1.1)

        for i in range(5):
            x = 18 + i * 20
            c.line([(x, 12), (x, 42 + i * 8), (x + 28, 70 + i * 8), (x + 76, 70 + i * 8)], color("#4EF5D8", 58), 1.5)
            c.ellipse((x + 73, 67 + i * 8, x + 79, 73 + i * 8), fill=color("#6DFFDD", 125))
        for i in range(4):
            y = 355 + i * 22
            c.line([(624, y), (586, y), (564, y + 22), (522, y + 22)], color("#F26AD8", 55), 1.5)
            c.ellipse((519, y + 19, 525, y + 25), fill=color("#FF85E4", 115))

        c.rect((272, 166, 374, 244), color("#0C1830", 95), color("#6DFFDD", 90), 1.6, 12)
        c.ellipse((292, 184, 322, 214), color("#FF5286", 90), color("#FFA3C2", 140), 1.4)
        for bx, by, bc in ((336, 198, "#6DFFDD"), (354, 188, "#FFD166"), (356, 210, "#FF69B4")):
            c.ellipse((bx - 7, by - 7, bx + 7, by + 7), color(bc, 110), color(bc, 175), 1.2)

        for sx, sy, col in ((96, 48, "#6DFFDD"), (190, 26, "#FFB4F0"), (442, 34, "#7BE8FF"),
                            (546, 52, "#FFD57A"), (606, 98, "#6DFFDD"), (32, 126, "#FF85E4")):
            c.line([(sx - 4, sy), (sx + 4, sy)], color(col, 130), 1.1)
            c.line([(sx, sy - 4), (sx, sy + 4)], color(col, 130), 1.1)

        outer_frame(c, color("#6DFFDD", 145), color("#E866D8", 95))

    return add_layer(im, mid_layer)


# ---------------------------------------------------------------------------
# 2. GOLDEN DRAGON (金龙贺岁) — Imperial Vermilion + Sculpted Golden Dragon
# ---------------------------------------------------------------------------
def art_dragon() -> Image.Image:
    im = smooth_base(
        "#48121B", "#19060B",
        [
            (315, 225, 360, "#A83B22", 0.58),
            (545, 105, 280, "#C46B24", 0.35),
            (95, 410, 280, "#751D22", 0.45),
        ],
        vignette=0.24,
    )

    def halo(c: Canvas):
        c.ellipse((190, 95, 430, 335), fill=color("#FFAE42", 52))
    im = add_layer(im, halo, blur=18.0)

    def art(c: Canvas):
        gold = color("#F5C36A", 145)
        dim = color("#C9823A", 82)
        bright = color("#FFE299", 195)
        deep = color("#52171B", 165)

        for x in range(-40, 680, 44):
            c.line([(x, 0), (x + 44, 44)], color("#D49042", 20), 1.0)
            c.line([(x + 44, 0), (x, 44)], color("#D49042", 20), 1.0)
            c.line([(x, 436), (x + 44, 480)], color("#D49042", 20), 1.0)
            c.line([(x + 44, 436), (x, 480)], color("#D49042", 20), 1.0)

        for cx, cy, sc in (
            (72, 74, 1.0), (146, 48, 0.85), (558, 62, 1.05), (602, 106, 0.85),
            (76, 412, 1.0), (172, 434, 0.9), (446, 424, 0.95), (566, 418, 1.05),
        ):
            r1, r2 = 22 * sc, 15 * sc
            c.arc((cx - r1, cy - r2, cx + r1, cy + r2), 180, 360, gold, 2.2)
            c.arc((cx - r2 * 0.4, cy - r1 * 1.1, cx + r1 * 1.4, cy + r2), 180, 355, bright, 2.0)
            c.line([(cx - r1 * 1.15, cy + r2 * 0.5), (cx + r1 * 1.8, cy + r2 * 0.5)], dim, 1.6)

        c.ellipse((194, 108, 418, 332), color("#8F3224", 46), gold, 2.2)
        c.ellipse((204, 118, 408, 322), None, color("#FFE08F", 95), 1.1)

        path = (
            bez((348, 168), (214, 114), (218, 250), (326, 246), 44)
            + bez((326, 246), (428, 250), (350, 370), (264, 340), 44)[1:]
            + bez((264, 340), (196, 316), (156, 362), (132, 398), 32)[1:]
        )
        c.line(path, deep, 28)
        c.line(path, color("#AE5B2E", 165), 23)
        c.line(path, color("#E4A54B", 155), 17)
        c.line(path, color("#FFD882", 120), 10)
        for i in range(4, len(path) - 5, 4):
            x, y = path[i]
            dx = path[i + 1][0] - path[i - 1][0]
            dy = path[i + 1][1] - path[i - 1][1]
            ang = math.atan2(dy, dx)
            c.line(
                [
                    (x + math.sin(ang) * 7.5, y - math.cos(ang) * 7.5),
                    (x + math.cos(ang) * 4.5, y + math.sin(ang) * 4.5),
                    (x - math.sin(ang) * 7.5, y + math.cos(ang) * 7.5),
                ],
                color("#6E2818", 135),
                1.5,
            )

        c.poly(
            [(344, 162), (350, 144), (364, 136), (380, 144), (394, 154), (390, 164),
             (406, 170), (400, 182), (384, 188), (368, 178), (354, 186)],
            color("#C7843D", 215), bright, 1.8,
        )
        c.poly(
            [(348, 148), (334, 145), (326, 130), (325, 152), (336, 170), (318, 170), (338, 186), (354, 176)],
            color("#E6AC52", 165), gold, 1.2,
        )
        c.ellipse((368, 150, 378, 159), color("#FFF1B8", 240))
        c.ellipse((372, 153, 376, 157), color("#4D1018", 240))
        c.line([(356, 144), (352, 122), (340, 114), (350, 128), (364, 130)], bright, 2.6)
        c.line([(366, 138), (370, 116), (386, 102), (378, 120), (384, 134)], bright, 2.6)
        c.line(bez((390, 178), (412, 198), (390, 214), (396, 228)), bright, 2.0)
        c.line(bez((398, 166), (418, 156), (416, 138), (404, 128)), bright, 1.8)
        c.ellipse((424, 134, 444, 154), color("#FFE9A3", 180), bright, 1.6)
        c.line([(286, 242), (270, 258), (254, 252), (242, 258)], gold, 4.0)
        c.line([(270, 258), (262, 270), (250, 275)], bright, 2.0)
        c.line([(318, 332), (330, 350), (348, 350), (356, 362)], gold, 4.0)
        c.line([(348, 350), (346, 364), (332, 370)], bright, 2.0)
        c.poly([(132, 398), (124, 376), (118, 396), (96, 410), (120, 410), (128, 426), (136, 406), (154, 400)], color("#E2A44D", 165), gold, 1.2)

        for fx, fy, sx, sy in ((18, 18, 1, 1), (622, 18, -1, 1), (18, 462, 1, -1), (622, 462, -1, -1)):
            pts = [
                (fx, fy + 30 * sy), (fx, fy), (fx + 30 * sx, fy),
                (fx + 30 * sx, fy + 22 * sy), (fx + 10 * sx, fy + 22 * sy),
                (fx + 10 * sx, fy + 9 * sy), (fx + 21 * sx, fy + 9 * sy),
                (fx + 21 * sx, fy + 15 * sy),
            ]
            c.line(pts, bright, 1.6)
        outer_frame(c, color("#F5C36A", 145), color("#A64C2A", 110))

    return add_layer(im, art)


# ---------------------------------------------------------------------------
# 3. INK LANDSCAPE (水墨山河) — Song Blue-Green Shan-Shui + Diffused Mist
# ---------------------------------------------------------------------------
def art_ink() -> Image.Image:
    im = smooth_base(
        "#29403F", "#0D1A1E",
        [
            (496, 84, 310, "#8FBFA8", 0.56),
            (180, 290, 390, "#2E5B58", 0.50),
            (520, 390, 300, "#19393B", 0.50),
        ],
        vignette=0.18,
    )

    def moon_glow(c: Canvas):
        c.ellipse((460, 36, 566, 142), fill=color("#E2F2DA", 75))
    im = add_layer(im, moon_glow, blur=16.0)

    def mountains(c: Canvas):
        c.ellipse((486, 54, 542, 110), fill=color("#EAF5E0", 155))
        c.ellipse((492, 60, 536, 104), fill=color("#F6FCEB", 130))

        ranges = [
            ([(0, 240), (74, 152), (132, 198), (204, 114), (272, 224), (332, 168), (398, 206), (464, 128), (522, 182), (576, 98), (640, 174)], "#8BB0A3", 78),
            ([(0, 280), (54, 230), (118, 258), (182, 168), (222, 212), (278, 160), (332, 254), (396, 194), (470, 242), (532, 174), (594, 212), (640, 150)], "#638D85", 125),
            ([(0, 336), (68, 286), (134, 212), (182, 288), (226, 260), (284, 326), (340, 274), (388, 324), (446, 268), (498, 304), (558, 206), (604, 258), (640, 240)], "#385E5B", 178),
            ([(0, 384), (48, 340), (96, 316), (136, 366), (206, 340), (264, 396), (336, 378), (416, 344), (492, 374), (548, 318), (600, 352), (640, 312)], "#1C3F40", 222),
            ([(0, 424), (62, 392), (126, 412), (210, 404), (296, 428), (402, 410), (512, 420), (586, 384), (640, 396)], "#10272A", 238),
        ]
        for pts, hue, alpha in ranges:
            c.poly(pts + [(640, 480), (0, 480)], color(hue, alpha))
            for j in range(1, len(pts) - 1, 2):
                p, q = pts[j], pts[j + 1]
                c.line([p, ((p[0] + q[0]) * 0.5, p[1] + 22), (q[0], q[1] + 16)], color("#C4DFCE", 38), 1.4)

    im = add_layer(im, mountains)

    def mist(c: Canvas):
        for y, x, w, a in (
            (236, 16, 310, 48), (258, 210, 290, 52), (296, 330, 290, 46),
            (342, 54, 380, 44), (378, 230, 360, 46), (412, 110, 420, 40),
        ):
            c.ellipse((x, y - 10, x + w, y + 12), fill=color("#CFE5D6", a))
    im = add_layer(im, mist, blur=8.0)

    def foreground(c: Canvas):
        c.line([(632, 424), (602, 372), (590, 312), (576, 266)], color("#0C2022", 235), 4.5)
        for bx, by, span in ((596, 356, 32), (586, 316, 36), (578, 282, 30), (608, 336, 28)):
            for i in range(-3, 4):
                c.line([(bx, by), (bx + i * (span / 4), by - 10 + abs(i) * 1.8)], color("#2C4F4A", 190), 2.6)
                c.line([(bx, by - 2), (bx + i * (span / 5), by - 13 + abs(i) * 1.5)], color("#507B70", 130), 1.6)

        for gx, gy in ((428, 86), (446, 76), (464, 92)):
            c.line([(gx - 7, gy + 2), (gx, gy - 2), (gx + 7, gy + 2)], color("#D8ECDC", 125), 1.4)

        c.poly([(256, 406), (292, 417), (334, 405), (324, 416), (266, 416)], color("#0D2428", 238))
        c.line([(294, 408), (289, 372), (286, 362)], color("#A8C2B4", 145), 2.0)
        c.poly([(287, 367), (268, 398), (289, 400)], color("#C6DAC2", 105))
        for ry, rw in ((422, 48), (428, 34), (434, 22)):
            c.line([(294 - rw, ry), (294 + rw, ry)], color("#98B8AC", 46), 1.2)

        c.rect((24, 414, 42, 444), color("#9E3428", 165), color("#E06B58", 200), 1.4, 2)
        c.line([(28, 420), (38, 420), (28, 429), (38, 429), (29, 438), (38, 438)], color("#FFE6DC", 175), 1.6)
        outer_frame(c, color("#A5F0CE", 105), color("#5D9B8B", 75))

    return add_layer(im, foreground)


# ---------------------------------------------------------------------------
# 4. JIANGHU WUXIA (江湖武侠) — Golden Dusk + Bamboo Grove + Lone Swordsman
# ---------------------------------------------------------------------------
def art_wuxia() -> Image.Image:
    im = smooth_base(
        "#3E2C1E", "#150E0A",
        [
            (325, 195, 350, "#9E7347", 0.65),
            (535, 145, 290, "#7A5434", 0.44),
            (110, 410, 290, "#4B3524", 0.48),
        ],
        vignette=0.24,
    )

    def sun_halo(c: Canvas):
        c.ellipse((205, 62, 445, 302), fill=color("#E8AF6B", 68))
    im = add_layer(im, sun_halo, blur=18.0)

    def art(c: Canvas):
        c.ellipse((238, 92, 412, 266), color("#D4995D", 105), color("#F5CC8E", 120), 1.6)

        c.poly(
            [(0, 336), (86, 240), (148, 272), (212, 218), (278, 302), (370, 232),
             (462, 292), (546, 214), (640, 294), (640, 480), (0, 480)],
            color("#2E231B", 162),
        )
        c.poly(
            [(0, 388), (82, 332), (138, 356), (214, 290), (282, 376), (382, 330),
             (468, 362), (544, 298), (640, 352), (640, 480), (0, 480)],
            color("#1D1712", 185),
        )

        for x, tilt, alpha in ((16, 26, 210), (46, -8, 195), (86, -22, 165), (620, -14, 210), (590, 26, 185)):
            c.line([(x, 480), (x + tilt, 190), (x + tilt * 1.35, 0)], color("#171812", alpha), 5.0)
            for y in range(36, 456, 42):
                xx = x + tilt * (1.0 - y / 480.0)
                c.line([(xx - 4, y), (xx + 5, y)], color("#9E8052", 95), 1.6)
                sign = -1 if (y // 42) % 2 else 1
                c.poly([(xx, y), (xx + sign * 42, y - 16), (xx + sign * 22, y - 1)], color("#7D754A", 86))
                c.poly([(xx, y + 4), (xx - sign * 34, y + 14), (xx - sign * 12, y + 5)], color("#585F47", 112))

        c.offset = (-190, 10)
        c.poly(
            [(528, 206), (508, 214), (488, 254), (474, 296), (448, 338), (480, 331),
             (468, 386), (508, 372), (516, 414), (546, 400), (554, 360), (578, 382),
             (568, 320), (580, 298), (552, 250), (550, 216)],
            color("#151310", 238), color("#9B7550", 135), 1.7,
        )
        c.poly(
            [(520, 222), (521, 270), (506, 314), (486, 366), (518, 350),
             (530, 394), (536, 322), (552, 348), (545, 280), (548, 225)],
            color("#684F37", 175),
        )
        c.line([(528, 228), (535, 270), (525, 302), (516, 334)], color("#DFB078", 120), 2.4)
        c.poly([(506, 212), (531, 180), (554, 206), (574, 218), (476, 218)], color("#191511", 248), color("#C49664", 185), 1.6)
        c.ellipse((520, 206, 546, 230), color("#221C16", 240))
        c.line([(490, 278), (468, 296), (430, 272)], color("#422D21", 195), 11.5)
        c.line([(540, 281), (562, 284), (590, 314)], color("#443223", 185), 9.0)
        c.line([(471, 297), (414, 232)], color("#EFE4C6", 195), 3.2)
        c.line([(414, 232), (404, 219)], color("#FFF8E0", 220), 1.6)
        c.line([(460, 290), (479, 284)], color("#C99A58", 195), 4.0)
        c.line([(471, 297), (484, 312)], color("#39291E", 215), 5.0)
        c.line([(565, 328), (600, 406)], color("#171310", 245), 6.0)
        c.line([(567, 327), (602, 404)], color("#D4A772", 130), 1.5)
        c.offset = (0, 0)

        for lx, ly, ang in ((148, 128, -22), (218, 92, -16), (434, 114, -26), (506, 168, -18), (478, 344, -20)):
            rad = math.radians(ang)
            dx, dy = math.cos(rad) * 14, math.sin(rad) * 14
            c.poly([(lx - dx, ly - dy), (lx, ly - 3), (lx + dx, ly + dy), (lx, ly + 3)], color("#B58E5C", 115))

        for y in (20, 460):
            c.line([(92, y), (548, y)], color("#C8A06C", 88), 1.1)
        outer_frame(c, color("#E0B87C", 138), color("#8A643E", 95))

    return add_layer(im, art)


# ---------------------------------------------------------------------------
# Per-theme 4x-supersampled retro platform icon styling (22 systems x 4 themes)
# ---------------------------------------------------------------------------
def _tint_icon(base_img: Image.Image, dark_hex: str, mid_hex: str, bright_hex: str, blend: float) -> Image.Image:
    """Blend original 128x48 icon with a curated theme color grade while preserving alpha & crispness."""
    alpha = base_img.getchannel("A")
    gray = ImageOps.grayscale(base_img.convert("RGB"))
    graded = ImageOps.colorize(gray, black=dark_hex, mid=mid_hex, white=bright_hex).convert("RGB")
    mixed = Image.blend(base_img.convert("RGB"), graded, blend)
    mixed = ImageEnhance.Contrast(mixed).enhance(1.12)
    out = mixed.convert("RGBA")
    out.putalpha(alpha)
    return out


def render_curated_logo(theme_key: str, sys_key: str) -> Image.Image:
    """Create a 128x48 retro icon customized for the specific curated theme."""
    base_icon = render_logo(sys_key)
    fw, fh = 256, 96
    frame = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    d = ImageDraw.Draw(frame)

    if theme_key == "arcade":
        d.rounded_rectangle((6, 4, fw - 7, fh - 5), 14, fill=color("#0C162E", 232), outline=color("#6DFFDD", 225), width=3)
        d.rounded_rectangle((12, 10, fw - 13, fh - 11), 10, outline=color("#E866D8", 135), width=2)
        for sy in range(16, fh - 14, 8):
            d.line([(16, sy), (fw - 16, sy)], fill=color("#4FE8D4", 26), width=1)
        for px, py in ((16, 14), (fw - 20, 14), (16, fh - 18), (fw - 20, fh - 18)):
            d.rectangle((px, py, px + 4, py + 4), fill=color("#6DFFDD", 230))
        styled = _tint_icon(base_icon, "#0E2042", "#4AE0D8", "#F4FFFF", 0.36)
        inner = styled.resize((216, 81), Image.Resampling.LANCZOS)
        glow_a = inner.getchannel("A").filter(ImageFilter.GaussianBlur(radius=4))
        glow = Image.new("RGBA", inner.size, color("#6DFFDD", 160))
        glow.putalpha(glow_a.point(lambda v: int(v * 0.55)))
        frame.alpha_composite(glow, ((fw - inner.width) // 2, (fh - inner.height) // 2))
        frame.alpha_composite(inner, ((fw - inner.width) // 2, (fh - inner.height) // 2))

    elif theme_key == "dragon":
        d.rounded_rectangle((6, 4, fw - 7, fh - 5), 12, fill=color("#3D1119", 238), outline=color("#FFD278", 235), width=3)
        d.rounded_rectangle((13, 11, fw - 14, fh - 12), 7, outline=color("#C98338", 185), width=2)
        for cx, cy in ((18, 16), (fw - 19, 16), (18, fh - 17), (fw - 19, fh - 17)):
            d.polygon([(cx, cy - 5), (cx + 5, cy), (cx, cy + 5), (cx - 5, cy)], fill=color("#FFE091", 230))
        styled = _tint_icon(base_icon, "#381016", "#D99442", "#FFF3D2", 0.42)
        inner = styled.resize((212, 79), Image.Resampling.LANCZOS)
        frame.alpha_composite(inner, ((fw - inner.width) // 2, (fh - inner.height) // 2))

    elif theme_key == "ink":
        d.rounded_rectangle((8, 5, fw - 9, fh - 6), 10, fill=color("#172C2E", 226), outline=color("#A5F0CE", 195), width=2)
        d.rectangle((4, 14, 10, fh - 15), fill=color("#7CBBA6", 200))
        d.rectangle((fw - 11, 14, fw - 5, fh - 15), fill=color("#7CBBA6", 200))
        d.rounded_rectangle((16, 12, fw - 17, fh - 13), 6, outline=color("#5D8E84", 115), width=1)
        styled = _tint_icon(base_icon, "#14272A", "#78B8A2", "#F0FAEE", 0.48)
        inner = styled.resize((210, 79), Image.Resampling.LANCZOS)
        frame.alpha_composite(inner, ((fw - inner.width) // 2 - 4, (fh - inner.height) // 2))
        d.rounded_rectangle((fw - 28, fh - 26, fw - 16, fh - 14), 2, fill=color("#B83B2E", 230), outline=color("#F08A78", 210), width=1)
        d.line([(fw - 25, fh - 22), (fw - 19, fh - 22), (fw - 25, fh - 18), (fw - 19, fh - 18)], fill=color("#FFE8DE", 220), width=1)

    elif theme_key == "wuxia":
        d.rounded_rectangle((6, 4, fw - 7, fh - 5), 10, fill=color("#2A2018", 238), outline=color("#E8BE7A", 225), width=3)
        d.rounded_rectangle((13, 11, fw - 14, fh - 12), 6, outline=color("#8F6A42", 180), width=2)
        for rx, ry in ((20, 18), (fw - 21, 18), (20, fh - 19), (fw - 21, fh - 19)):
            d.ellipse((rx - 4, ry - 4, rx + 4, ry + 4), fill=color("#F2CA84", 235), outline=color("#4D351D", 235), width=1)
        styled = _tint_icon(base_icon, "#261B12", "#C99658", "#FFF0D4", 0.44)
        inner = styled.resize((210, 79), Image.Resampling.LANCZOS)
        frame.alpha_composite(inner, ((fw - inner.width) // 2, (fh - inner.height) // 2))
    else:
        raise KeyError(f"Unknown curated theme: {theme_key}")

    return frame.resize((128, 48), Image.Resampling.LANCZOS)


def _save_icon_sheet(theme_key: str, icons: list[tuple[str, Image.Image]], out_path: Path) -> None:
    cols = 4
    rows = math.ceil(len(icons) / cols)
    cw, ch, pad = 152, 74, 12
    pal = PALETTES[theme_key]
    sheet = Image.new("RGB", (cols * cw + (cols + 1) * pad, rows * ch + (rows + 1) * pad + 32), rgb(pal[0]))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 10), f"{theme_key.upper()} - 22 Themed Retro Icons", fill=rgb(pal[3]))
    for idx, (sk, im) in enumerate(icons):
        c, r = idx % cols, idx // cols
        x0 = pad + c * (cw + pad)
        y0 = 32 + pad + r * (ch + pad)
        d.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), 6, fill=rgb(pal[1]), outline=rgb(pal[3]), width=1)
        sheet.paste(im, (x0 + (cw - 128) // 2, y0 + 6), im)
        d.text((x0 + 8, y0 + 56), sk.upper(), fill=rgb(pal[5]))
    sheet.save(out_path, optimize=True)


def build(out: Path) -> list[dict]:
    art_fns = {
        "arcade": art_arcade,
        "dragon": art_dragon,
        "ink":    art_ink,
        "wuxia":  art_wuxia,
    }
    dest = out / "apps" / "emulation_wii" / "themes" / "curated"
    dest.mkdir(parents=True, exist_ok=True)
    preview = out / "preview"
    preview.mkdir(parents=True, exist_ok=True)
    records = []
    for key, fn in art_fns.items():
        cols = PALETTES[key]
        assert _contrast_ratio(cols[4], cols[2]) >= 4.5, (key, "light/focus")
        assert _contrast_ratio(cols[4], cols[1]) >= 4.5, (key, "light/panel")
        assert _contrast_ratio(cols[5], cols[1]) >= 4.5, (key, "muted/panel")
        im = fn()
        im.resize((640, 480), Image.Resampling.LANCZOS).convert("RGB").save(preview / f"{key}.png", optimize=True)
        img = im.resize(BACKDROP, Image.Resampling.LANCZOS)
        data = b"EWT1" + b"".join(bytes(color(c)) for c in cols) + gx_rgba8(img)
        assert len(data) == 307228
        (dest / f"{key}.ewt").write_bytes(data)

        icon_dir = dest / key
        icon_dir.mkdir(parents=True, exist_ok=True)
        icon_hashes = {}
        icon_imgs = []
        for sk in SYSTEM_KEYS:
            ic = render_curated_logo(key, sk)
            gx = gx_rgba8(ic)
            assert len(gx) == 128 * 48 * 4
            (icon_dir / f"{sk}.gx").write_bytes(gx)
            icon_hashes[sk] = hashlib.sha256(gx).hexdigest()
            icon_imgs.append((sk, ic))
        _save_icon_sheet(key, icon_imgs, preview / f"{key}-icons.png")

        records.append({
            "theme": key,
            "name": NAMES[key],
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "text_contrast_selected": _contrast_ratio(cols[4], cols[2]),
            "icon_count": len(icon_hashes),
            "icons": icon_hashes,
        })
    (out / "theme-report.json").write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(f"Prepared 4 remastered themes ({sum(r['bytes'] for r in records)} B EWT + {sum(r['icon_count'] for r in records)} retro icons)")
    return records


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    build(a.out)
