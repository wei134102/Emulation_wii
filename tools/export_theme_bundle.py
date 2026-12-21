"""Build a Wii per-system theme pack from a local classic ES theme directory."""
import argparse
from pathlib import Path
from xml.etree.ElementTree import ParseError

from PIL import Image, ImageDraw, ImageOps
from adapt_theme import adapt, save_preview
from texture import gx_rgba8, load_bitmap
from theme_icons import render_logo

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


def logo(key):
    """Original 4x-supersampled emblems; use unless a separate local PNG was provided."""
    return render_logo(key)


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
