"""Generate local arcade catalogue and OFL Wii font from an existing card snapshot."""
from pathlib import Path
import argparse, configparser, csv, hashlib, re, shutil, sys
import xml.etree.ElementTree as ET

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"external/pypinyin"))
from pypinyin import lazy_pinyin
from subset_font import make_font
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--card",type=Path,default=Path("F:/"))
p.add_argument("--library",type=Path,default=Path("H:/"))
p.add_argument("--base",type=Path,default=root/"SD READY/apps/emulation_wii")
p.add_argument("--out",type=Path,default=root/"build/arcade-unified-data")
p.add_argument("--font",type=Path,required=True)
p.add_argument("--license",type=Path)
a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=True)
cfg=configparser.ConfigParser(interpolation=None,strict=False)
assert cfg.read(a.library/"wiiflow/settings/custom_titles.ini",encoding="utf-8-sig")
def parse_dat(path):
    out={}
    try:
        for _,g in ET.iterparse(path,events=("end",)):
            if g.tag in ("game","machine"):
                out[g.attrib["name"]]=g.findtext("description") or g.attrib["name"]; g.clear()
    except ET.ParseError as e:
        if not out or e.code!=3: raise
    return out
wii=root.parent
arc=parse_dat(next((wii/"FBNeo-PGM-Wii/FBNeo/dats").glob("*Arcade only*")))
mame=parse_dat(wii/"mame2003-plus-libretro/metadata/mame2003-plus.xml")
original={Path(g.findtext("path","")).stem:g.findtext("name","") for g in ET.parse(a.library/"mame/roms/gamelist.xml").getroot().findall("game")}
local_cps2={Path(g.find("rom").get("name")).stem:g.get("name") for g in ET.parse(a.library/"ROMS/FBA/CPS2/Capcom Play System 2.dat").getroot().findall("game") if g.find("rom") is not None}
cjk=re.compile(r"[\u3400-\u9fff]")
word=re.compile("[a-z0-9]+")
root_rom=a.card/"roms"
def clean(s): return " ".join(s.split()).replace("|","／")
def unprefix(s):
    if len(s)>1 and s[0].isascii() and s[0].isupper() and cjk.match(s[1]):
        if lazy_pinyin(s[1])[0][0].casefold()==s[0].casefold(): return s[1:]
    return s
# Display translations for titles absent from the local Chinese list.
# The original name and edition remain searchable in every row.
display_translations={
    "dkongjp":"大金刚","machridr":"对战版：极速骑士","mightybj":"对战版：炸弹杰克",
    "platoon":"对战版：野战排","zigzag":"曲折迷宫","arknoidu":"打砖块",
    "halleys":"哈雷彗星","megab":"超级爆破","sbm":"音速爆破人","slikshot":"花式击球",
    "005":"005号特工","bwing":"B翼战机","wc90":"特库摩世界杯90",
    "combasc":"战斗学校","xmen2p":"X战警","fantasy":"幻想世界",
    "ftsoccer":"热血足球","tnexspce":"下一片太空","taxidrvr":"出租车司机",
    "usg252":"游戏合辑 V25.4X","usg83":"超级十合一 V8.3","sf1":"街头霸王"
}
def lookup(key,sections,fallback):
    for section in sections:
        pref=cfg[section].get(key,"")
        if cjk.search(pref): return unprefix(clean(pref)),section
    if key in display_translations:
        return display_translations[key],"display-translation"
    return clean(fallback or key),"original" if fallback else "shortname"
def tokens(s):
    py=lazy_pinyin(s)
    full="".join(word.findall("".join(py).casefold()))
    initial="".join(t[0].lower() for t in py if t and t[0].isalnum() and t[0].isascii())
    return full,initial
def section_for(names):
    candidates=[s for s in cfg if s.lower().startswith("6d616d")]
    return max(candidates,key=lambda s:len(names & cfg[s].keys()))
base=(a.base/"catalog.tsv").read_text(encoding="utf-8").splitlines()
assert base[0]=="EMULATION_WII_V1"
kept=[row for row in base[1:] if len(row.split("\t"))==8]
def trimmed(fields):
    limits=(24,192,96,192,96,256,256,512)
    assert len(fields)==8 and len(fields[7].encode("utf-8"))<limits[7],fields
    return "\t".join(f.encode("utf-8")[:lim-1].decode("utf-8","ignore") for f,lim in zip(fields,limits))
kept=[trimmed(r.split("\t")) for r in kept]
existing={r.split("\t")[-1].casefold() for r in kept}
cache=a.card/"apps/emulation_wii/scan-cache.tsv"
added_cached=0
if cache.is_file():
    for line in cache.read_text(encoding="utf-8").splitlines()[1:]:
        f=line.split("\t")
        if len(f)!=9 or f[7].casefold() in existing: continue
        if f[0] not in {"FC","SFC","GBA","PGM","PSIKYO","M92"}: continue
        if not (root_rom/f[7]).is_file(): continue
        kept.append(trimmed(f[:8])); existing.add(f[7].casefold()); added_cached+=1
print("Base entries:",len(kept),"live-cache additions:",added_cached,flush=True)
rows=[]
debug=[]
def add(system,name,rel,sections,fallback):
    if rel.casefold() in existing: return
    title,origin=lookup(name,sections,fallback)
    py,initial=tokens(title)
    # Keep the verified original title searchable, including its version suffix.
    original_name=clean(fallback or name)
    sub=next(iter(re.findall(r"\(([^()]*)\)\s*$",original_name)),"")
    alias="|".join(dict.fromkeys((name,original_name,title)))
    search=" ".join(dict.fromkeys([name,py,initial,*word.findall(original_name.casefold())]))
    rows.append(trimmed((system,title,sub,py,initial,alias,search,rel)))
    existing.add(rel.casefold())
    debug.append((system,rel,title,origin))
for sub,sec in (("cps1","43505331"),("cps2","43505332"),("cps3","43505333")):
    folder=root_rom/"cps"/sub
    if sub=="cps3" and not list(folder.glob("*.zip")): folder=a.library/"ROMS/FBA/CPS3"
    for z in sorted(folder.glob("*.zip")):
        n=z.stem.casefold()
        add("CPS",n,f"cps/{sub}/{z.name}",[sec],arc.get(n) or local_cps2.get(n))
for z in sorted((root_rom/"neogeo").glob("*.zip")):
    if z.stem.casefold()=="neogeo": continue
    n=z.stem.casefold()
    add("NEOGEO",n,f"neogeo/{z.name}",["4e474c52","4e475648"],arc.get(n))
def same(a,b):
    return a.is_file() and b.is_file() and a.stat().st_size==b.stat().st_size and hashlib.sha256(a.read_bytes()).digest()==hashlib.sha256(b.read_bytes()).digest()
with (a.base/"mame-groups.tsv").open(encoding="utf-8") as f:
    groups=list(csv.DictReader(f,delimiter="\t"))
driver_groups={}
for g in groups:
    driver=root/"SD READY"/g["dol"].removeprefix("sd:/")
    if not driver.with_name("drivers.txt").is_file(): driver=a.card/g["dol"].removeprefix("sd:/")
    supported=set(driver.with_name("drivers.txt").read_text(encoding="ascii").splitlines())
    folder=g["rom_folder"].removeprefix("sd:/roms/")
    driver_groups.setdefault(folder,set()).update(supported)
for folder,supported in sorted(driver_groups.items()):
    files=sorted((root_rom/folder).glob("*.zip"))
    if not files: continue
    sec=section_for({z.stem.casefold() for z in files})
    for z in files:
        n=z.stem.casefold()
        if n not in supported or same(z,root_rom/"mame2003"/z.name): continue
        add("M92",n,f"{folder}/{z.name}",[sec,"4d414d57"],mame.get(n) or original.get(n))
cat=a.out/"catalog.tsv"
cat.write_text("\n".join((*base[:1],*kept,*rows))+"\n",encoding="utf-8",newline="\n")
with (a.out/"title-audit.tsv").open("w",encoding="utf-8",newline="") as f:
    wr=csv.writer(f,delimiter="\t"); wr.writerow(("system","rom","title","source")); wr.writerows(debug)
if a.license and a.license.resolve()!=(a.out/"FONT-OFL.txt").resolve(): shutil.copyfile(a.license,a.out/"FONT-OFL.txt")
from fontTools.ttLib import TTFont
cmap=TTFont(a.font).getBestCmap()
for c in sorted({c for c in cat.read_text(encoding="utf-8") if c.isprintable() and ord(c) not in cmap}):
    print("Missing source glyph",hex(ord(c)),c.encode("unicode_escape").decode(),flush=True)
make_font(a.font,cat,a.out/"font.ttf",a.base/"details",root_rom,a.base/"font.ttf")
from collections import Counter
print("New rows:",Counter((g,"Chinese" if cjk.search(t) else "fallback") for g,_,t,_ in debug))

