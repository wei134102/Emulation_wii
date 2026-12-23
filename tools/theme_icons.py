#!/usr/bin/env python3
"""High-quality original platform icon renderer using 4x supersampling.

All artwork is procedurally drawn from scratch with geometric shapes,
gradients, highlights, and shadows, then downsampled with Lanczos to
128x48 RGBA so Wii GX textures look crisp and anti-aliased on TV.
"""
from __future__ import annotations

import math
from PIL import Image, ImageDraw, ImageFilter

SYSTEM_KEYS = (
    "base",
    "nes",
    "snes",
    "gba",
    "pgm",
    "psikyo",
    "mame",
    "fbneo",
    "cps",
    "neogeo",
    "md",
    "pce",
    "sms",
    "gg",
    "gb",
    "gbc",
    "s32x",
    "ngp",
    "lynx",
    "ws",
    "vb",
    "fds",
)

# Final output dimensions (must be multiples of 4 for GX RGBA8).
OUT_W, OUT_H = 128, 48
SCALE = 4
W, H = OUT_W * SCALE, OUT_H * SCALE  # 512 x 192


def _hex(value: str, alpha: int = 255) -> tuple[int, int, int, int]:
    value = value.lstrip("#")
    return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16), alpha)


def _lerp(c1: tuple[int, int, int, int], c2: tuple[int, int, int, int], t: float) -> tuple[int, int, int, int]:
    t = max(0.0, min(1.0, t))
    return tuple(round(a + (b - a) * t) for a, b in zip(c1, c2))  # type: ignore[return-value]


def _vertical_gradient(size: tuple[int, int], top: tuple[int, int, int, int], bottom: tuple[int, int, int, int]) -> Image.Image:
    w, h = size
    strip = Image.new("RGBA", (1, h))
    px = strip.load()
    denom = max(1, h - 1)
    for y in range(h):
        px[0, y] = _lerp(top, bottom, y / denom)
    return strip.resize((w, h), Image.Resampling.NEAREST)


def _fill_grad_shape(
    canvas: Image.Image,
    draw_mask_fn,
    top_color: tuple[int, int, int, int],
    bottom_color: tuple[int, int, int, int],
    outline: tuple[int, int, int, int] | None = None,
    outline_width: int = 4,
) -> None:
    mask = Image.new("L", canvas.size, 0)
    md = ImageDraw.Draw(mask)
    draw_mask_fn(md, 255)
    grad = _vertical_gradient(canvas.size, top_color, bottom_color)
    canvas.paste(grad, (0, 0), mask)
    if outline is not None and outline_width > 0:
        d = ImageDraw.Draw(canvas)
        draw_mask_fn(d, outline, width=outline_width)


def _add_drop_shadow(canvas: Image.Image, offset: tuple[int, int] = (0, 6), radius: int = 8, alpha: int = 120) -> Image.Image:
    a = canvas.getchannel("A")
    shadow_a = a.point(lambda v: (v * alpha) // 255)
    shadow_a = shadow_a.filter(ImageFilter.GaussianBlur(radius=radius))
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    black = Image.new("RGBA", canvas.size, (4, 8, 16, 255))
    shadow.paste(black, offset, shadow_a)
    shadow.alpha_composite(canvas)
    return shadow


def _gloss_button(
    d: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    r: float,
    base_hex: str,
    hi_hex: str,
    rim_hex: str = "#111622",
) -> None:
    d.ellipse((cx - r - 2, cy - r - 1, cx + r + 2, cy + r + 3), fill=_hex(rim_hex, 220))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=_hex(base_hex))
    d.ellipse((cx - r * 0.78, cy - r * 0.80, cx + r * 0.78, cy + r * 0.30), fill=_hex(hi_hex, 130))
    d.ellipse((cx - r * 0.42, cy - r * 0.62, cx + r * 0.14, cy - r * 0.18), fill=_hex("#FFFFFF", 180))


def _dpad(d: ImageDraw.ImageDraw, cx: int, cy: int, arm: int, thick: int, body: str, hi: str, shade: str) -> None:
    h = thick // 2
    # Shadow rim
    d.rounded_rectangle((cx - arm - 3, cy - h - 3, cx + arm + 3, cy + h + 4), 10, fill=_hex("#0D121D", 230))
    d.rounded_rectangle((cx - h - 3, cy - arm - 3, cx + h + 3, cy + arm + 4), 10, fill=_hex("#0D121D", 230))
    # Cross body
    d.rounded_rectangle((cx - arm, cy - h, cx + arm, cy + h), 8, fill=_hex(body))
    d.rounded_rectangle((cx - h, cy - arm, cx + h, cy + arm), 8, fill=_hex(body))
    # Inner bevel highlights
    d.rounded_rectangle((cx - arm + 6, cy - h + 4, cx + arm - 6, cy - h + 11), 4, fill=_hex(hi, 120))
    d.rounded_rectangle((cx - h + 4, cy - arm + 6, cx + h - 4, cy - arm + 13), 4, fill=_hex(hi, 120))
    # Center concave dish
    cr = int(thick * 0.42)
    d.ellipse((cx - cr, cy - cr, cx + cr, cy + cr), fill=_hex(shade, 220))
    d.ellipse((cx - cr + 4, cy - cr + 4, cx + cr - 4, cy + cr - 4), fill=_hex(body, 180))
    # Direction ticks
    for dx, dy in ((0, -arm + 13), (0, arm - 13), (-arm + 13, 0), (arm - 13, 0)):
        d.ellipse((cx + dx - 4, cy + dy - 4, cx + dx + 4, cy + dy + 4), fill=_hex(hi, 150))


def _draw_base() -> Image.Image:
    """Four-tile retro gaming crest with central star sparkle."""
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    cx, cy = W // 2, H // 2
    # Subtle outer ring aura
    d.rounded_rectangle((cx - 86, cy - 82, cx + 86, cy + 82), 34, fill=_hex("#142235", 190), outline=_hex("#5ECFB9", 210), width=4)
    tiles = [
        ((cx - 72, cy - 68, cx - 6, cy - 6), "#F26D7D", "#B82E42"),  # FC red
        ((cx + 6, cy - 68, cx + 72, cy - 6), "#9E97F7", "#5F52C8"),  # SFC violet
        ((cx - 72, cy + 6, cx - 6, cy + 68), "#5BC8F7", "#2378B8"),  # GBA blue
        ((cx + 6, cy + 6, cx + 72, cy + 68), "#F7C95B", "#C87D1D"),  # Arcade gold
    ]
    for box, hi, lo in tiles:
        _fill_grad_shape(
            c,
            lambda dd, fill, b=box, width=0: dd.rounded_rectangle(b, 16, fill=None if width else fill, outline=fill if width else None, width=width),
            _hex(hi),
            _hex(lo),
            outline=_hex("#FFFFFF", 90),
            outline_width=3,
        )
    d = ImageDraw.Draw(c)
    # Mini glyphs inside each tile
    # Top-left: mini plus (D-pad)
    d.rectangle((cx - 50, cy - 42, cx - 28, cy - 32), fill=_hex("#FFF6F0", 230))
    d.rectangle((cx - 44, cy - 48, cx - 34, cy - 26), fill=_hex("#FFF6F0", 230))
    # Top-right: 4 colored dots
    for ox, oy, col in ((0, -10, "#FF6E74"), (10, 0, "#FFDC5C"), (-10, 0, "#6EB8FF"), (0, 10, "#6BE39B")):
        d.ellipse((cx + 39 + ox - 5, cy - 37 + oy - 5, cx + 39 + ox + 5, cy - 37 + oy + 5), fill=_hex(col))
    # Bottom-left: handheld screen
    d.rounded_rectangle((cx - 56, cy + 22, cx - 22, cy + 50), 5, fill=_hex("#D8F7FF", 235), outline=_hex("#1A4366"), width=3)
    # Bottom-right: arcade balltop
    d.rectangle((cx + 36, cy + 36, cx + 42, cy + 54), fill=_hex("#FFF5DC"))
    d.ellipse((cx + 28, cy + 20, cx + 50, cy + 42), fill=_hex("#FF545A"), outline=_hex("#5A1418"), width=3)
    # Central four-point star sparkle
    star = []
    for i in range(8):
        ang = i * math.pi / 4 - math.pi / 2
        rad = 26 if i % 2 == 0 else 10
        star.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
    d.polygon(star, fill=_hex("#FFFDF5"), outline=_hex("#1A2D42"), width=4)
    return _add_drop_shadow(c, radius=7, alpha=110)


def _draw_nes() -> Image.Image:
    """Classic Famicom-inspired burgundy, ivory & brushed-gold controller."""
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # Outer ivory shell
    _fill_grad_shape(
        c,
        lambda dd, fill, width=0: dd.rounded_rectangle((84, 24, 428, 168), 26, fill=None if width else fill, outline=fill if width else None, width=width),
        _hex("#F9F2E4"),
        _hex("#D9CCB5"),
        outline=_hex("#3C1C22"),
        outline_width=5,
    )
    # Burgundy inner face
    _fill_grad_shape(
        c,
        lambda dd, fill, width=0: dd.rounded_rectangle((100, 40, 412, 152), 16, fill=None if width else fill, outline=fill if width else None, width=width),
        _hex("#9E2334"),
        _hex("#691220"),
    )
    # Brushed gold nameplate accent
    _fill_grad_shape(
        c,
        lambda dd, fill, width=0: dd.rounded_rectangle((112, 50, 400, 142), 12, fill=None if width else fill, outline=fill if width else None, width=width),
        _hex("#EED18B"),
        _hex("#B98F42"),
        outline=_hex("#5A1C24"),
        outline_width=3,
    )
    d = ImageDraw.Draw(c)
    # Inner dark recess panels for left/right controls
    d.rounded_rectangle((122, 58, 224, 134), 10, fill=_hex("#7B1726"))
    d.rounded_rectangle((286, 58, 388, 134), 10, fill=_hex("#7B1726"))
    # Center stripe bars
    for sy in (60, 74, 88):
        d.rounded_rectangle((232, sy, 278, sy + 7), 3, fill=_hex("#8C1E2E"))
    # Classic D-pad
    _dpad(d, 173, 96, 30, 22, "#2A2B36", "#6A6F82", "#14151C")
    # Select / Start rubber pills
    for x0 in (233, 258):
        d.rounded_rectangle((x0, 108, x0 + 20, 122), 7, fill=_hex("#1D1E27"), outline=_hex("#594324"), width=2)
    # Glossy A / B circular buttons
    _gloss_button(d, 318, 104, 18, "#292732", "#7C7E96", "#420B13")
    _gloss_button(d, 360, 88, 18, "#292732", "#7C7E96", "#420B13")
    # Top rim highlight
    d.rounded_rectangle((106, 30, 406, 36), 3, fill=_hex("#FFFFFF", 160))
    return _add_drop_shadow(c, radius=7, alpha=125)


def _draw_snes() -> Image.Image:
    """Classic Super Famicom rounded gray controller with 4-color ABXY."""
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    # Shoulder L / R bumpers
    d.rounded_rectangle((96, 20, 214, 58), 20, fill=_hex("#8E92A6"), outline=_hex("#2E3140"), width=4)
    d.rounded_rectangle((298, 20, 416, 58), 20, fill=_hex("#8E92A6"), outline=_hex("#2E3140"), width=4)
    # Dog-bone body silhouette
    def body_mask(dd, fill, width=0):
        kw = {"outline": fill, "width": width} if width else {"fill": fill}
        dd.rounded_rectangle((144, 34, 368, 152), 26, **kw)
        dd.ellipse((68, 30, 224, 174), **kw)
        dd.ellipse((288, 30, 444, 174), **kw)

    _fill_grad_shape(c, body_mask, _hex("#E5E7EE"), _hex("#AFB3C2"), outline=_hex("#34384A"), outline_width=4)
    d = ImageDraw.Draw(c)
    # Inner face shading
    d.ellipse((86, 44, 210, 160), fill=_hex("#C5C9D6"), outline=_hex("#9498AA"), width=3)
    d.ellipse((302, 44, 426, 160), fill=_hex("#B6BAC9"), outline=_hex("#8A8FA3"), width=3)
    # D-pad
    _dpad(d, 148, 102, 30, 22, "#454958", "#8C91A5", "#272A36")
    # Slanted Select / Start buttons
    for x0 in (218, 258):
        d.polygon([(x0, 114), (x0 + 26, 98), (x0 + 34, 108), (x0 + 8, 124)], fill=_hex("#555A6C"), outline=_hex("#2F3340"), width=2)
    # Subtle accent bar above center
    d.rounded_rectangle((226, 50, 286, 62), 6, fill=_hex("#6E7389"))
    # Iconic 4-color SFC diamond buttons (X blue, Y green, A red, B yellow)
    _gloss_button(d, 364, 72, 16, "#2D6FE6", "#88BAFF", "#2C3042")   # X (Blue)
    _gloss_button(d, 330, 102, 16, "#20A85B", "#7EEFA8", "#2C3042")  # Y (Green)
    _gloss_button(d, 398, 102, 16, "#E33B46", "#FF9BA1", "#2C3042")  # A (Red)
    _gloss_button(d, 364, 132, 16, "#F0BA24", "#FFE98A", "#2C3042")  # B (Yellow)
    # Soft top highlight
    d.rounded_rectangle((164, 40, 348, 46), 3, fill=_hex("#FFFFFF", 160))
    return _add_drop_shadow(c, radius=7, alpha=125)


def _draw_gba() -> Image.Image:
    """Classic Game Boy Advance wide indigo handheld with glowing LCD screen."""
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # Translucent top shoulder tabs
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((86, 18, 174, 52), 14, fill=_hex("#7A84A8"), outline=_hex("#252248"), width=4)
    d.rounded_rectangle((338, 18, 426, 52), 14, fill=_hex("#7A84A8"), outline=_hex("#252248"), width=4)
    # Indigo shell
    _fill_grad_shape(
        c,
        lambda dd, fill, width=0: dd.rounded_rectangle((78, 28, 434, 166), 44, fill=None if width else fill, outline=fill if width else None, width=width),
        _hex("#695CD6"),
        _hex("#382C8E"),
        outline=_hex("#1D1652"),
        outline_width=5,
    )
    d = ImageDraw.Draw(c)
    # Slight lower-edge trim
    d.rounded_rectangle((132, 152, 380, 166), 8, fill=_hex("#2E2374"))
    # Dark bezel around widescreen LCD
    d.rounded_rectangle((162, 38, 350, 150), 14, fill=_hex("#1E2233"), outline=_hex("#4A409B"), width=3)
    # Glowing cyan-blue IPS screen
    _fill_grad_shape(
        c,
        lambda dd, fill, width=0: dd.rounded_rectangle((178, 50, 334, 134), 6, fill=None if width else fill, outline=fill if width else None, width=width),
        _hex("#6FF2FF"),
        _hex("#2384D9"),
    )
    d = ImageDraw.Draw(c)
    # Subtle game horizon art inside screen
    d.ellipse((284, 62, 314, 92), fill=_hex("#FFF3A8", 230))
    d.polygon([(178, 118), (218, 86), (254, 114), (288, 92), (334, 120), (334, 134), (178, 134)], fill=_hex("#19549E", 210))
    # Screen glass reflection
    d.polygon([(178, 50), (252, 50), (216, 134), (178, 134)], fill=_hex("#FFFFFF", 42))
    # Power LED (green)
    d.ellipse((338, 70, 346, 78), fill=_hex("#4DFF88"))
    # D-pad on left
    _dpad(d, 126, 92, 24, 17, "#C8CCE0", "#FFFFFF", "#7E83A0")
    # Small speaker slits
    for i in range(4):
        sx = 374 + i * 10
        d.line((sx, 124, sx + 5, 142), fill=_hex("#1F1758"), width=4)
    # A / B buttons
    _gloss_button(d, 372, 102, 14, "#B9C0D8", "#FFFFFF", "#221A5E")
    _gloss_button(d, 404, 84, 14, "#B9C0D8", "#FFFFFF", "#221A5E")
    # Start / Select tiny dots
    for sy in (118, 134):
        d.rounded_rectangle((128, sy, 146, sy + 8), 4, fill=_hex("#251D61"))
    # Top highlight
    d.rounded_rectangle((132, 33, 380, 38), 3, fill=_hex("#C2B8FF", 120))
    return _add_drop_shadow(c, radius=7, alpha=125)


def _draw_pgm() -> Image.Image:
    """IGS PGM vermilion-gold arcade cartridge PCB with gold edge fingers."""
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # Gold edge connector fingers at bottom
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((148, 138, 364, 170), 8, fill=_hex("#4D3212"), outline=_hex("#241506"), width=3)
    for i in range(13):
        fx = 160 + i * 15
        d.rounded_rectangle((fx, 142, fx + 9, 166), 2, fill=_hex("#FFD66B"))
        d.rectangle((fx + 2, 144, fx + 4, 164), fill=_hex("#FFF4C2", 180))
    # Translucent crimson/amber cartridge shell
    _fill_grad_shape(
        c,
        lambda dd, fill, width=0: dd.rounded_rectangle((108, 22, 404, 146), 18, fill=None if width else fill, outline=fill if width else None, width=width),
        _hex("#E04A38"),
        _hex("#7C1B18"),
        outline=_hex("#2E0B0A"),
        outline_width=5,
    )
    d = ImageDraw.Draw(c)
    # Recessed grip grooves on sides
    for gx in (122, 132, 376, 386):
        d.rounded_rectangle((gx, 38, gx + 5, 130), 2, fill=_hex("#55110F", 200))
    # Inner metallic amber label plate
    _fill_grad_shape(
        c,
        lambda dd, fill, width=0: dd.rounded_rectangle((148, 38, 364, 126), 10, fill=None if width else fill, outline=fill if width else None, width=width),
        _hex("#2B1A16"),
        _hex("#19100E"),
        outline=_hex("#F4BA58"),
        outline_width=4,
    )
    d = ImageDraw.Draw(c)
    # PCB trace lines inside plate
    for y in (58, 82, 106):
        d.line((158, y, 210, y), fill=_hex("#E8A742", 130), width=3)
        d.ellipse((207, y - 4, 215, y + 4), fill=_hex("#FFD66B", 180))
    # Stylized golden emblem chip in center-right
    d.rounded_rectangle((224, 52, 314, 112), 8, fill=_hex("#E89D32"), outline=_hex("#FFE69A"), width=3)
    d.rounded_rectangle((236, 64, 302, 100), 4, fill=_hex("#6D2614"))
    # Small diamond core motif
    d.polygon([(269, 68), (288, 82), (269, 96), (250, 82)], fill=_hex("#FFD96A"))
    # Glowing amber status LED
    d.ellipse((328, 60, 348, 80), fill=_hex("#FFB938", 90))
    d.ellipse((333, 65, 343, 75), fill=_hex("#FFF1A6"))
    # Corner mounting rivets
    for rx, ry in ((160, 48), (350, 48), (160, 114), (350, 114)):
        d.ellipse((rx - 4, ry - 4, rx + 4, ry + 4), fill=_hex("#D8B874"))
    # Top shell sheen
    d.rounded_rectangle((128, 28, 384, 34), 3, fill=_hex("#FFB09E", 140))
    return _add_drop_shadow(c, radius=7, alpha=125)


def _draw_psikyo() -> Image.Image:
    """Psikyo vertical shmup fighter crest with emerald energy plumes."""
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    cx = W // 2
    # Diagonal emerald badge backing
    _fill_grad_shape(
        c,
        lambda dd, fill, width=0: dd.polygon(
            [(cx, 12), (cx + 108, 96), (cx, 180), (cx - 108, 96)],
            fill=None if width else fill,
            outline=fill if width else None,
            width=width,
        ),
        _hex("#145C4F"),
        _hex("#0A2A2D"),
        outline=_hex("#6EF2B4"),
        outline_width=5,
    )
    d = ImageDraw.Draw(c)
    # Twin vertical energy shot trails
    for ox in (-54, 54):
        d.rounded_rectangle((cx + ox - 5, 22, cx + ox + 5, 92), 5, fill=_hex("#7CFFD4", 200))
        d.ellipse((cx + ox - 9, 18, cx + ox + 9, 38), fill=_hex("#FFFFFF", 220))
    # Thruster flames
    d.polygon([(cx - 18, 124), (cx, 168), (cx + 18, 124)], fill=_hex("#3BF2C4", 220))
    d.polygon([(cx - 9, 124), (cx, 152), (cx + 9, 124)], fill=_hex("#FFF9C4"))
    # Fighter wings (swept silver-white & teal)
    _fill_grad_shape(
        c,
        lambda dd, fill, width=0: dd.polygon(
            [(cx, 34), (cx + 22, 74), (cx + 96, 114), (cx + 80, 130), (cx + 26, 114),
             (cx + 18, 132), (cx - 18, 132), (cx - 26, 114), (cx - 80, 130), (cx - 96, 114), (cx - 22, 74)],
            fill=None if width else fill,
            outline=fill if width else None,
            width=width,
        ),
        _hex("#F5FAFC"),
        _hex("#9BC0CE"),
        outline=_hex("#142C36"),
        outline_width=4,
    )
    d = ImageDraw.Draw(c)
    # Wing accent stripes (emerald)
    d.polygon([(cx - 32, 86), (cx - 78, 112), (cx - 66, 120), (cx - 26, 102)], fill=_hex("#25C98E"))
    d.polygon([(cx + 32, 86), (cx + 78, 112), (cx + 66, 120), (cx + 26, 102)], fill=_hex("#25C98E"))
    # Fuselage spine
    d.polygon([(cx, 26), (cx + 18, 86), (cx + 12, 132), (cx - 12, 132), (cx - 18, 86)], fill=_hex("#E8F4FA"), outline=_hex("#1E3B47"), width=3)
    # Golden cockpit canopy
    d.polygon([(cx, 50), (cx + 10, 78), (cx, 102), (cx - 10, 78)], fill=_hex("#FFD24C"), outline=_hex("#7A4E0B"), width=2)
    d.line((cx - 3, 60, cx - 5, 78), fill=_hex("#FFF9DC"), width=3)
    return _add_drop_shadow(c, radius=7, alpha=125)


def _draw_mame() -> Image.Image:
    """Classic upright blue-gold arcade cabinet with lit marquee & CRT."""
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cx = W // 2
    # Main cabinet silhouette
    _fill_grad_shape(
        c,
        lambda dd, fill, width=0: dd.polygon(
            [(cx - 68, 16), (cx + 68, 16), (cx + 74, 48), (cx + 64, 54),
             (cx + 66, 102), (cx + 82, 116), (cx + 74, 174), (cx - 74, 174),
             (cx - 82, 116), (cx - 66, 102), (cx - 64, 54), (cx - 74, 48)],
            fill=None if width else fill,
            outline=fill if width else None,
            width=width,
        ),
        _hex("#356AB8"),
        _hex("#1B3664"),
        outline=_hex("#0E1A33"),
        outline_width=5,
    )
    d = ImageDraw.Draw(c)
    # T-molding gold trim along top & sides
    d.line((cx - 64, 18, cx + 64, 18), fill=_hex("#F8CC58"), width=5)
    # Glowing amber marquee lightbox
    _fill_grad_shape(
        c,
        lambda dd, fill, width=0: dd.rounded_rectangle((cx - 58, 26, cx + 58, 48), 5, fill=None if width else fill, outline=fill if width else None, width=width),
        _hex("#FFE57D"),
        _hex("#F29B2C"),
        outline=_hex("#5A2D0C"),
        outline_width=3,
    )
    d = ImageDraw.Draw(c)
    # Marquee decorative bars
    d.rounded_rectangle((cx - 42, 33, cx + 42, 41), 3, fill=_hex("#D84A30"))
    # CRT monitor bezel
    d.rounded_rectangle((cx - 56, 56, cx + 56, 106), 10, fill=_hex("#161C28"), outline=_hex("#5A86C8"), width=3)
    # Curved glowing CRT screen
    _fill_grad_shape(
        c,
        lambda dd, fill, width=0: dd.rounded_rectangle((cx - 46, 63, cx + 46, 99), 8, fill=None if width else fill, outline=fill if width else None, width=width),
        _hex("#69D9FF"),
        _hex("#2268B5"),
    )
    d = ImageDraw.Draw(c)
    # Subtle scanlines
    for sy in range(69, 98, 6):
        d.line((cx - 42, sy, cx + 42, sy), fill=_hex("#0D2D56", 90), width=2)
    # Screen glint
    d.polygon([(cx - 42, 66), (cx - 10, 66), (cx - 26, 96), (cx - 42, 96)], fill=_hex("#FFFFFF", 65))
    # Control deck panel
    d.polygon([(cx - 66, 106), (cx + 66, 106), (cx + 76, 126), (cx - 76, 126)], fill=_hex("#23324E"), outline=_hex("#F8CC58"), width=3)
    # Red balltop joystick on deck
    d.rectangle((cx - 42, 101, cx - 36, 118), fill=_hex("#DCE4F0"))
    d.ellipse((cx - 49, 89, cx - 29, 109), fill=_hex("#FF4B55"), outline=_hex("#591016"), width=2)
    d.ellipse((cx - 44, 93, cx - 37, 99), fill=_hex("#FFB4B8"))
    # Three arcade buttons on deck
    for bx, col in ((cx + 12, "#FF5B5B"), (cx + 30, "#FFD84D"), (cx + 48, "#52E08A")):
        d.ellipse((bx - 7, 110, bx + 7, 122), fill=_hex(col), outline=_hex("#101726"), width=2)
    # Coin door panel with twin lit coin slots
    d.rounded_rectangle((cx - 32, 134, cx + 32, 166), 5, fill=_hex("#151C2A"), outline=_hex("#4A6394"), width=3)
    for sx in (cx - 18, cx + 6):
        d.rounded_rectangle((sx, 141, sx + 12, 159), 2, fill=_hex("#FF5454"), outline=_hex("#4D0D0D"), width=2)
        d.rectangle((sx + 5, 144, sx + 7, 156), fill=_hex("#2A0505"))
    return _add_drop_shadow(c, radius=7, alpha=125)


def _draw_cps() -> Image.Image:
    """Capcom-inspired blue-gold 6-button fighting stick deck."""
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # Slanted deck panel body
    _fill_grad_shape(
        c,
        lambda dd, fill, width=0: dd.rounded_rectangle((84, 34, 428, 166), 24, fill=None if width else fill, outline=fill if width else None, width=width),
        _hex("#225AB5"),
        _hex("#102B64"),
        outline=_hex("#F5CB4C"),
        outline_width=5,
    )
    d = ImageDraw.Draw(c)
    # Brushed inner deck plate
    _fill_grad_shape(
        c,
        lambda dd, fill, width=0: dd.rounded_rectangle((100, 48, 412, 152), 16, fill=None if width else fill, outline=fill if width else None, width=width),
        _hex("#2E3E5C"),
        _hex("#1B2438"),
        outline=_hex("#6FA4EB", 140),
        outline_width=3,
    )
    d = ImageDraw.Draw(c)
    # Gold racing stripe across top
    d.rounded_rectangle((116, 56, 396, 66), 5, fill=_hex("#F7CC4F"))
    # Joystick dust washer & shaft
    d.ellipse((134, 82, 206, 138), fill=_hex("#121722"), outline=_hex("#5A78A8"), width=3)
    d.rectangle((164, 62, 176, 114), fill=_hex("#E2EAF6"))
    # Large glossy red balltop
    d.ellipse((142, 30, 198, 86), fill=_hex("#E83242"), outline=_hex("#4A0B12"), width=4)
    d.ellipse((152, 38, 180, 62), fill=_hex("#FF8E96", 180))
    d.ellipse((157, 42, 169, 52), fill=_hex("#FFFFFF", 220))
    # Curved 2x3 six fighting buttons (blue / yellow / red columns)
    cols = [("#3D96FF", "#9BCDFF"), ("#F7C93B", "#FFF09A"), ("#F24854", "#FFA3AA")]
    offsets_y = [0, -8, -2]
    for ci, (base_col, hi_col) in enumerate(cols):
        bx = 266 + ci * 48
        by_top = 86 + offsets_y[ci]
        by_bot = 126 + offsets_y[ci]
        _gloss_button(d, bx, by_top, 16, base_col, hi_col, "#0E1524")
        _gloss_button(d, bx, by_bot, 16, base_col, hi_col, "#0E1524")
    return _add_drop_shadow(c, radius=7, alpha=125)


def _draw_neogeo() -> Image.Image:
    """Obsidian & champagne-gold Neo Geo MVS 4-button arcade deck."""
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # Obsidian deck body with champagne gold border
    _fill_grad_shape(
        c,
        lambda dd, fill, width=0: dd.rounded_rectangle((84, 34, 428, 166), 24, fill=None if width else fill, outline=fill if width else None, width=width),
        _hex("#2C2F3A"),
        _hex("#121319"),
        outline=_hex("#E6C068"),
        outline_width=5,
    )
    d = ImageDraw.Draw(c)
    # Luxury gold twin accent bands
    d.line((108, 52, 404, 52), fill=_hex("#F0CE7A"), width=5)
    d.line((108, 148, 404, 148), fill=_hex("#B8913E"), width=3)
    # Dust washer + shaft
    d.ellipse((134, 82, 206, 138), fill=_hex("#0D0E14"), outline=_hex("#C9A452"), width=3)
    d.rectangle((164, 62, 176, 114), fill=_hex("#D8C290"))
    # Glossy obsidian balltop with warm gold highlight
    d.ellipse((142, 30, 198, 86), fill=_hex("#252732"), outline=_hex("#E6C068"), width=4)
    d.ellipse((152, 38, 180, 62), fill=_hex("#8B90A8", 160))
    d.ellipse((157, 42, 169, 52), fill=_hex("#FFF7DF", 220))
    # Iconic Neo Geo arc: A (Red), B (Yellow), C (Green), D (Blue)
    btns = [
        (256, 116, "#E83845", "#FF9CA2"),
        (298, 98,  "#F2C029", "#FFF094"),
        (340, 86,  "#22B86A", "#86F5B4"),
        (382, 82,  "#2B86F0", "#91C6FF"),
    ]
    for bx, by, base_col, hi_col in btns:
        _gloss_button(d, bx, by, 17, base_col, hi_col, "#0E0F15")
    # Small gold decorative badge line under buttons
    d.rounded_rectangle((280, 128, 396, 136), 4, fill=_hex("#D9B25B", 180))
    return _add_drop_shadow(c, radius=7, alpha=125)


# Console expansion: same 4x geometry, bevels and texture size as the original set.
def _draw_console(key: str) -> Image.Image:
    c = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(c)
    def body(box, top, bottom, rim, radius=22):
        _fill_grad_shape(c, lambda dd, fill, width=0: dd.rounded_rectangle(
            box, radius, fill=None if width else fill, outline=fill if width else None, width=width),
            _hex(top), _hex(bottom), _hex(rim), 4)
    def rect(box, color, radius=5, outline=None, width=3):
        d.rounded_rectangle(box, radius, fill=_hex(color), outline=_hex(outline) if outline else None, width=width)
    def ellipse(box, color, outline=None, width=3):
        d.ellipse(box, fill=_hex(color), outline=_hex(outline) if outline else None, width=width)
    def screen(box, color, rim="#202532"):
        rect(box, rim, 12)
        x,y,x2,y2=box
        rect((x+9,y+9,x2-9,y2-9), color, 5)
        d.line((x+16,y+14,x2-18,y+14), fill=_hex("#FFFFFF",85), width=4)
    def pad(x,y,arm=23):
        _dpad(d,x,y,arm, max(13,arm//2), "#292D3B","#858C9C","#171A24")
    def button(x,y,r,col,hi="#E4E8F5"):
        _gloss_button(d,x,y,r,col,hi)
    def vent(x,y,count=5):
        for i in range(count):
            rect((x+i*8,y,x+i*8+3,y+18),"#20232D",1)
    if key == "md":
        # Mega Drive model 1: black circular cartridge deck, red power LED.
        body((89,38,423,164),"#454B59","#151820","#999DA9",20)
        ellipse((177,45,342,157),"#171A23","#697282",5)
        ellipse((202,60,317,142),"#313744","#12151D")
        rect((209,80,310,92),"#10131A",3)
        d.arc((190,48,330,154),195,340,fill=_hex("#B2BAC7"),width=5)
        rect((105,117,151,141),"#1C202B",5); button(381,128,9,"#D82B46","#FFA6A6")
        rect((105,57,154,65),"#D54551",3)
    elif key == "pce":
        # Cream PC Engine with HuCard slot and simple red accent.
        body((114,34,398,166),"#F0EADB","#B4B8B8","#FAF8EE",18)
        rect((148,56,363,121),"#D7D5CB",10,"#9FA3A6")
        rect((167,75,344,92),"#303641",4)
        rect((166,102,290,109),"#B93841",3)
        rect((155,132,209,145),"#565C68",4)
        button(362,139,8,"#D23C4D")
    elif key == "sms":
        body((91,39,421,164),"#3E4149","#171920","#666E7B",10)
        rect((113,54,399,103),"#202630",5)
        rect((161,64,350,80),"#0E1119",2)
        d.line((105,104,407,104),fill=_hex("#DD3D40"),width=7)
        for i in range(5): d.line((116+i*17,115,116+i*17,145),fill=_hex("#5D6572"),width=3)
        rect((288,126,343,144),"#6E7481",4); button(371,135,8,"#DA3941")
    elif key in ("gg","lynx","ngp","ws"):
        # Four distinct landscape handheld shells.
        specs={
            "gg":("#4C515A","#222634","#898F9C","#5F8865","#A8475E"),
            "lynx":("#565651","#30322D","#C4BCA0","#6D9B79","#D8783A"),
            "ngp":("#D4D6D5","#929EAC","#F1F3E6","#75938E","#37759B"),
            "ws":("#EAF1F1","#9DAEC0","#E5F7FF","#738D9C","#4D83B0"),
        }
        top,bottom,rim,display,accent=specs[key]
        bounds=(56,29,456,168) if key=="lynx" else (78,34,434,162)
        body(bounds,top,bottom,rim,27 if key in ("gg","ngp") else 14)
        screen((176,47,336,143),display)
        if key=="ngp":
            ellipse((100,78,154,132),"#2C343F","#67717B")
            ellipse((111,89,143,121),"#151B22","#8D97A1")
            button(366,111,13,accent); button(399,89,13,accent)
        elif key=="ws":
            for bx,by in ((117,80),(99,98),(135,98),(117,116),(395,80),(377,98),(413,98),(395,116)):
                button(bx,by,8,"#485A72")
            rect((233,145,279,153),"#536A82",2)
        else:
            pad(116,105,24)
            button(368,111,13,accent); button(402,91,13,accent)
            vent(358,136,6)
        if key=="lynx":
            rect((76,43,151,54),"#C87B3E",4); rect((360,43,435,54),"#C87B3E",4)
        elif key=="gg":
            rect((90,46,146,52),"#87AACD",3); rect((366,46,419,52),"#C64664",3)
    elif key in ("gb","gbc"):
        # Portrait Game Boy bodies, with classic monochrome vs colorful shell.
        is_color=key=="gbc"
        body((190,13,322,176),"#8168C0" if is_color else "#E2DCD2",
             "#49398F" if is_color else "#A5A49F","#BFA4F6" if is_color else "#F3F0DF",15)
        screen((202,25,310,103),"#92B9A0" if is_color else "#9DA853","#444253" if is_color else "#6D687D")
        pad(222,126,16)
        button(278,131,10,"#E4DCEF" if is_color else "#8E2A5B")
        button(300,117,10,"#E4DCEF" if is_color else "#8E2A5B")
        rect((240,150,254,155),"#454651",2); rect((259,150,273,155),"#454651",2)
        for i in range(4): d.line((290+i*5,148,300+i*5,163),fill=_hex("#5F5C67"),width=2)
    elif key=="s32x":
        # Mushroom-shaped 32X expansion mounted on a black base.
        body((100,104,412,164),"#464A54","#171A22","#777E8A",14)
        d.polygon([(150,115),(163,80),(129,65),(149,30),(363,30),(383,65),(349,80),(362,115)],fill=_hex("#232936"),outline=_hex("#8E98A8"),width=4)
        rect((153,37,359,73),"#393E4B",10)
        rect((182,47,330,57),"#11151F",3)
        rect((204,90,308,97),"#C6A153",3)
        button(381,142,7,"#D93746")
    elif key=="vb":
        # Red Virtual Boy visor on a black stand.
        rect((246,117,266,160),"#343945",4)
        d.polygon([(256,145),(177,173),(335,173)],fill=_hex("#252B38"),outline=_hex("#656D7D"),width=4)
        body((119,28,393,132),"#EE4651","#8D1E36","#FD8C91",25)
        rect((137,47,375,117),"#232531",21)
        for x in (152,266):
            ellipse((x,58,x+94,106),"#170F1B","#AB3447",5)
            ellipse((x+22,69,x+72,96),"#462437","#DF4D59",3)
        rect((242,34,270,43),"#FCA8AA",3)
    elif key=="fds":
        # Famicom Disk System: red drive, black floppy loading slot, gold disk.
        body((100,68,412,166),"#D55055","#7C202E","#F68B86",16)
        rect((118,91,394,147),"#232735",8)
        rect((138,101,344,116),"#0D1019",4)
        button(369,131,10,"#EBC15F")
        rect((190,16,322,80),"#ECCB6C",5,"#FFF1BF")
        rect((214,20,298,43),"#333841",3)
        rect((204,49,309,70),"#FEF0C6",3)
        rect((223,55,289,60),"#D77A46",2)
    else:
        raise KeyError(key)
    return _add_drop_shadow(c, radius=7, alpha=125)


def _draw_fbneo() -> Image.Image:
    """Original purple-orange arcade circuit board."""
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    cx = W // 2
    d.rounded_rectangle((cx-91, 20, cx+91, 163), 18, fill=_hex("#49336B"), outline=_hex("#FCA477"), width=5)
    for x in range(cx-72, cx+73, 24):
        d.line((x, 25, x, 54, cx, 75), fill=_hex("#E49A65"), width=3)
        d.line((x, 155, x, 123, cx, 100), fill=_hex("#E49A65"), width=3)
    d.rounded_rectangle((cx-48, 55, cx+48, 125), 8, fill=_hex("#211D35"), outline=_hex("#FCA477"), width=4)
    d.rounded_rectangle((cx-26, 70, cx+26, 110), 4, fill=_hex("#ECA477"))
    for y in (60, 80, 100, 120):
        d.line((cx-60,y,cx-48,y), fill=_hex("#FFE2A8"), width=4)
        d.line((cx+48,y,cx+60,y), fill=_hex("#FFE2A8"), width=4)
    return _add_drop_shadow(c, radius=7, alpha=125)


_RENDERERS = {
    "base": _draw_base,
    "nes": _draw_nes,
    "snes": _draw_snes,
    "gba": _draw_gba,
    "pgm": _draw_pgm,
    "psikyo": _draw_psikyo,
    "mame": _draw_mame,
    "fbneo": _draw_fbneo,
    "cps": _draw_cps,
    "neogeo": _draw_neogeo,
    **{key: (lambda key=key: _draw_console(key)) for key in SYSTEM_KEYS[10:]},
}


def render_logo(key: str) -> Image.Image:
    """Return a crisp 128x48 RGBA original platform emblem."""
    if key not in _RENDERERS:
        raise KeyError(f"Unknown system key: {key}")
    art = _RENDERERS[key]()
    return art.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    from pathlib import Path
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for k in SYSTEM_KEYS:
        render_logo(k).save(args.out / f"{k}.png")
    print(f"Rendered {len(SYSTEM_KEYS)} icons to {args.out}")
