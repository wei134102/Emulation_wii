"""Precompute the GX RGBA8 tile layout on the PC, not on the Wii."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

COVER = (160, 208)
BACKDROP = (320, 240)


def gx_rgba8(image):
    rgba = image.convert("RGBA")
    w, h = rgba.size
    if w % 4 or h % 4:
        raise ValueError("GX RGBA8 textures require multiples of four")
    pixels = rgba.load()
    out = bytearray()
    for y in range(0, h, 4):
        for x in range(0, w, 4):
            block = [pixels[x + dx, y + dy] for dy in range(4) for dx in range(4)]
            for r, g, b, a in block:
                out.extend((a, r))
            for r, g, b, a in block:
                out.extend((g, b))
    return bytes(out)


def load_bitmap(file):
    with Image.open(file, formats=("PNG", "JPEG", "WEBP", "BMP")) as img:
        if img.width * img.height > 16000000:
            raise ValueError("image exceeds 16 megapixels")
        return ImageOps.exif_transpose(img).convert("RGBA")


def cover_canvas(file):
    art = ImageOps.contain(load_bitmap(file), COVER, Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", COVER)
    canvas.paste(art, ((COVER[0] - art.width) // 2, (COVER[1] - art.height) // 2))
    return canvas


def cover_texture(file):
    return gx_rgba8(cover_canvas(file))


def demo_cover(i):
    # Original geometric illustrations, not redistributed commercial box art.
    sets = [(("#133c43", "#74d8bc", "#f8dc91"), "01"), (("#3a253b", "#f59a74", "#f8dbac"), "02"),
            (("#25334e", "#7aabf8", "#f4d68a"), "03"), (("#3d3530", "#e2b877", "#fff2c2"), "04"),
            (("#332247", "#c092e9", "#ffe298"), "05")]
    (dark, ink, sun), number = sets[i % len(sets)]
    img = Image.new("RGBA", COVER)
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((4, 2, 155, 205), 7, fill=dark, outline=ink, width=2)
    draw.ellipse((67, 36, 122, 91), fill=sun)
    draw.polygon([(5, 139), (53, 57), (89, 119), (115, 82), (154, 144), (154, 164), (5, 164)], fill=ink)
    draw.polygon([(5, 150), (33, 133), (61, 151), (100, 127), (154, 148), (154, 166), (5, 166)], fill=dark)
    draw.line((16, 167, 143, 167), fill=ink, width=1)
    draw.text((16, 178), "RETRO  /  DEMO", fill=sun)
    draw.text((129, 178), number, fill=sun)
    return gx_rgba8(img)


def write_asset(file, data):
    file = Path(file)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(data)
