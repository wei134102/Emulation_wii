"""Draw the original 128x48 Homebrew Channel app icon."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
scale = 4
im = Image.new("RGBA", (128*scale,48*scale))
d = ImageDraw.Draw(im)


def pt(values):
    return tuple(x*scale for x in values)


def rounded(bounds, radius, fill, **kw):
    d.rounded_rectangle(pt(bounds), radius*scale, fill, **kw)


rounded((0,1,127,46),8,"#101c29",outline="#32666c",width=scale)
rounded((5,6,44,41),7,"#193647")
d.ellipse(pt((8,8,42,40)), fill="#244955")
rounded((12,22,28,27),1,"#93f0d3")
rounded((17,17,23,32),1,"#93f0d3")
d.ellipse(pt((31,21,34,24)), fill="#f4bc81")
d.ellipse(pt((35,25,38,28)), fill="#8bddd7")
d.rectangle(pt((50,35,114,36)), fill="#386776")
d.rectangle(pt((50,35,69,36)), fill="#90efd2")
d.text(pt((49,10)), "EMULATION", font=ImageFont.load_default(12*scale), fill="#eef9fa")
d.text(pt((50,24)), "W I I", font=ImageFont.load_default(9*scale), fill="#9af0d8")
im.resize((128,48),Image.Resampling.LANCZOS).save(root/"data/icon.png")
