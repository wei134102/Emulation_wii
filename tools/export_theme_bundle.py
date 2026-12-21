"""Build a Wii per-system theme pack from a local classic ES theme directory."""
import argparse
from pathlib import Path
from xml.etree.ElementTree import ParseError

from PIL import Image, ImageDraw, ImageOps
from adapt_theme import adapt, save_preview
from texture import gx_rgba8, load_bitmap

SYSTEMS = {
    "base": (".",),
    "nes": ("nes", "famicom"),
    "snes": ("snes", "sfc"),
    "gba": ("gba",),
    "pgm": ("pgm", "arcade"),
    "psikyo": ("psikyo", "arcade"),
    "mame": ("mame", "mame-libretro", "arcade"),
    "cps": ("cps", "arcade"),
    "neogeo": ("neogeo",),
}
INK = {"base":"#78ecd0","nes":"#ff777f","snes":"#b0adfc","gba":"#6ed2fc",
       "pgm":"#ffba71","psikyo":"#85e4a3","mame":"#f8db76","cps":"#ff8bc4","neogeo":"#93e8e6"}


def logo(key):
    """Original silhouettes; use only where a separate local PNG was not provided."""
    img = Image.new("RGBA",(128,48))
    d = ImageDraw.Draw(img)
    c, dark = INK[key], "#202839"
    if key == "base":
        for x,y in ((43,5),(66,5),(43,25),(66,25)):
            d.rounded_rectangle((x,y,x+18,y+16),3,fill=c)
    elif key == "nes":
        d.rounded_rectangle((27,9,102,39),5,fill=c)
        d.rectangle((31,13,98,35),fill=dark)
        d.rectangle((46,17,50,31),fill=c); d.rectangle((41,22,55,26),fill=c)
        d.ellipse((76,23,84,31),fill=c); d.ellipse((88,19,96,27),fill=c)
    elif key == "snes":
        d.rounded_rectangle((21,10,108,38),14,fill=c)
        d.ellipse((29,16,51,34),fill=dark); d.ellipse((78,15,100,35),fill=dark)
        for x,y in ((85,17),(91,22),(79,22),(85,27)):
            d.rectangle((x,y,x+4,y+4),fill=c)
    elif key == "gba":
        d.rounded_rectangle((27,5,101,42),8,fill=c)
        d.rounded_rectangle((49,11,78,34),3,fill=dark)
        d.rectangle((36,18,41,28),fill=dark); d.rectangle((33,21,44,25),fill=dark)
        d.ellipse((86,19,93,26),fill=dark)
    else:
        d.polygon(((45,4),(80,4),(80,25),(89,38),(38,38),(45,25)),fill=c)
        d.rectangle((51,9,74,23),fill=dark)
        d.rectangle((50,28,55,32),fill=dark);d.ellipse((71,28,76,33),fill=dark)
        if key=="psikyo":
            d.polygon(((63,10),(65,16),(71,21),(55,21),(61,16)),fill=c)
        elif key=="neogeo":
            d.ellipse((59,12,67,20),fill=c)
        elif key=="cps":
            d.rectangle((53,14,72,19),fill=c)
    return img


def build(root, out, logos=None):
    dst=out/"apps/emulation_wii/themes/custom"
    if dst.exists():
        raise ValueError(f"Refusing to overwrite existing bundle: {dst}")
    base,_bg,_notes=adapt(root/"theme.xml",root)
    dst.mkdir(parents=True)
    (dst/"base.ewt").write_bytes(base)
    save_preview(base,out/"preview/base.png")
    report=[]
    for key, aliases in SYSTEMS.items():
        data, source, notes = base, ".", []
        if key != "base":
            for folder in aliases:
                entry=root/folder/"theme.xml"
                if not entry.is_file():
                    continue
                try:
                    data,_bg,notes=adapt(entry,root)
                    source=folder
                    break
                except (OSError, ValueError, ParseError) as exc:
                    notes.append(f"{folder}: {exc}")
            if data != base:
                (dst/f"{key}.ewt").write_bytes(data)
        art=logo(key)
        png=logos/f"{key}.png" if logos else None
        if png and png.is_file():
            raster = ImageOps.contain(load_bitmap(png),art.size,Image.Resampling.LANCZOS)
            art = Image.new("RGBA",art.size)
            art.alpha_composite(raster,((art.width-raster.width)//2,(art.height-raster.height)//2))
        (dst/f"{key}.gx").write_bytes(gx_rgba8(art))
        art.save(out/"preview"/f"{key}-logo.png")
        report.append({"system":key,"source":source,"style":"platform" if data!=base else "base",
                       "logo":"local PNG" if png and png.is_file() else "original Wii badge","notes":notes})
    import json
    (out/"bundle-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--logos",type=Path,help="optional local PNG logos named by system key")
    a=p.parse_args()
    build(a.root,a.out,a.logos)
