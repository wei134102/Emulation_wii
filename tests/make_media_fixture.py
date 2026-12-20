"""Generate the reproducible integrated media/detail/SD fixture (no commercial assets)."""
import argparse
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
APP = Path("apps/emulation_wii")
GAMES = {
    "nes": [("FC Probe.nes", "Red Probe", "red.png"), ("Z Blue Probe.nes", "Blue Probe", "blue.png")],
    "snes": [("SFC Green Probe.sfc", "Green Probe", "bad.png")],
    "gba": [("GBA Yellow Probe.gba", "Yellow Probe", "")],
}
ALIASES = """system\tpath\ttitle\taliases\tedition
nes\tFC Probe.nes\t\u7ea2\u8272\u6837\u4f8b\tRed Probe|Color Demo\tFC
nes\tZ Blue Probe.nes\t\u84dd\u8272\u6837\u4f8b\tBlue Probe\tFC
snes\tSFC Green Probe.sfc\t\u7ea2\u8272\u6837\u4f8b\tGreen Probe\tSFC
gba\tGBA Yellow Probe.gba\t\u638c\u673a\u6837\u4f8b\tYellow Probe\tGBA
"""


def run(script, *args):
    subprocess.run([sys.executable, str(ROOT / "tools" / script), *map(str,args)], check=True, cwd=ROOT)


def make_art(root, name, base):
    art = Image.new("RGB", (360, 468), base)
    draw = ImageDraw.Draw(art)
    draw.rectangle((12, 12, 347, 455), outline="white", width=4)
    draw.line((28, 390, 125, 440, 195, 390, 320, 440), width=7, fill="white")
    art.save(root / name)


def build(root, font):
    root.mkdir(parents=True, exist_ok=False)
    art = root / "source"
    art.mkdir()
    make_art(art, "red.png", "#b81f32")
    make_art(art, "blue.png", "#225bd3")
    (art/"bad.png").write_bytes(b"deliberately invalid image")
    aliases = art / "aliases.tsv"
    aliases.write_text(ALIASES, encoding="utf-8")
    arguments = []
    for system, games in GAMES.items():
        node = ET.Element("gameList")
        for path, name, image in games:
            game = ET.SubElement(node, "game")
            for tag, value in (("path",path),("name",name),("image",image)):
                if value: ET.SubElement(game,tag).text = value
            if name == "Red Probe":
                ET.SubElement(game,"desc").text = (
                    "\u7b2c\u4e00\u9875\u6d4b\u8bd5\u3002" +
                    "\u8fd9\u662f\u4e00\u6761\u539f\u521b\u6e38\u620f\u7b80\u4ecb\uff0c\u7528\u4e8e\u68c0\u67e5\u4e2d\u6587\u6362\u884c\u548c\u7ffb\u9875\u3002" * 6 +
                    "\u6700\u540e\u4e00\u9875\u7ed3\u675f\u3002")
                for tag, value in (("developer","Test Studio"),("publisher","Dot Lab"),
                                   ("genre","Test"),("releasedate","20261219T000000"),("players","1")):
                    ET.SubElement(game,tag).text = value
            if system == "snes":
                ET.SubElement(game,"desc").text = "Different platform, independent synopsis."
        xml = art / (system + ".xml")
        ET.ElementTree(node).write(xml, encoding="utf-8")
        arguments += ["--list", f"{system}={xml}"]
    sd = root / "theme-a"
    app = sd / APP
    catalog = app / "catalog.tsv"
    details = app/"details"
    run("import_gamelists.py",*arguments,"--aliases",aliases,"--out",catalog,"--covers",app/"covers","--details",details)
    run("subset_font.py","--font",font,"--catalog",catalog,"--out",app/"font.ttf","--details",details)
    (app/"debug.enable").touch()
    fc = (details/"nes/FC Probe.nes.ewd").read_text(encoding="utf-8").splitlines()
    sfc = (details/"snes/SFC Green Probe.sfc.ewd").read_text(encoding="utf-8").splitlines()
    assert fc[:6] == ["EWD1", "Test Studio", "Dot Lab", "Test", "2026-12-19", "1"]
    assert sfc[-1] == "Different platform, independent synopsis."
    assert not (details/"nes/Z Blue Probe.nes.ewd").exists()
    corrupt = app/"covers/snes/SFC Green Probe.sfc.gx"
    assert not corrupt.exists()
    corrupt.parent.mkdir()
    corrupt.write_bytes(b"broken GX")
    for variant in ("theme-b","missing-theme","invalid-theme"):
        shutil.copytree(sd,root/variant)
    themes = (("theme-a","A03758","F690A2"),("theme-b","347363","6FE4B0"))
    for name, background, selector in themes:
        Image.new("RGB", (320,240),"#"+background).save(art/(name+".png"))
        xml = art/(name+".xml")
        xml.write_text(f"""<theme><view name="gamelist">
          <image name="background"><path>{name}.png</path><color>{background}</color></image>
          <textlist name="gamelist"><selectorColor>{selector}</selectorColor></textlist>
        </view></theme>""",encoding="utf-8")
        run("adapt_theme.py",xml,"--root",art,"--out",root/name)
    (root/"invalid-theme"/APP/"theme.ewt").write_bytes(b"EWT1 truncated")
    print(root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--font",required=True,type=Path)
    args=parser.parse_args()
    build(args.root.resolve(),args.font.resolve())
