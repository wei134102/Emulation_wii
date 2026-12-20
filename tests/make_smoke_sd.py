from pathlib import Path
from PIL import Image, ImageDraw
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT / "tools"))
from texture import demo_cover, write_asset
from adapt_theme import export

work=ROOT / "build/ui-fixture"
work.mkdir(exist_ok=True)
sd=work / "sd"
apps=sd / "apps/emulation_wii"
apps.mkdir(parents=True,exist_ok=True)
im=Image.new("RGB",(640,480),"#913f56")
d=ImageDraw.Draw(im)
for x in range(-500,900,51):
    d.line((x,480,x+520,0),fill="#c86c69",width=12)
im.save(work / "wall.png")
theme=work / "theme.xml"
theme.write_text('''<theme><view name="gamelist">
<image name="background"><path>wall.png</path><color>863C59</color></image>
<textlist name="gamelist"><selectorColor>DF7658</selectorColor><primaryColor>FFCEB8</primaryColor></textlist>
</view></theme>''',encoding="utf-8")
export(theme,work,sd)
for name in ("cover", "missing"):
    dest=work / name / "apps/emulation_wii"
    dest.mkdir(parents=True,exist_ok=True)
    (dest/"catalog.tsv").write_bytes((ROOT/"build/sample.tsv").read_bytes())
    (dest/"font.ttf").write_bytes((ROOT/"build/sample.ttf").read_bytes())
    (dest/"theme.ewt").write_bytes((apps/"theme.ewt").read_bytes())
    write_asset(dest/"covers/nes/Mario-demo.nes.gx",demo_cover(3) if name=="cover" else b"broken")
