
from pathlib import Path
import os,sys,shutil,csv
root=Path('E:/code/wii/Emulation_wii')
scratch=Path(os.environ['LOCALAPPDATA'])/'Temp/ew-fbneo-tab-test';scratch.mkdir(exist_ok=True)
out=root/'build/frontend-v0.8.5'
os.chdir(root)
sys.argv=[__file__,'--dolphin',str(root.parent/'Dolphin-x64/Dolphin.exe'),'--fixture',str(root/'build/media-detail-060'),'--dol',str(out/'frontend.dol'),'--screenshots',str(out/'screenshots'),'theme-a']
runner=(root/'tests/run_media_dolphin.py').read_text(encoding='utf8')
prefix=runner.split("try:\n    first=acquire",1)[0]
prefix=prefix.replace('dir=base/"build"','dir=scratch')
marker='shutil.copytree(args.fixture.resolve()/variant,sd)'
prefix=prefix.replace(marker,r'''front=sd/"apps/emulation_wii";front.mkdir(parents=True)
(front/"debug.enable").touch()
shutil.copyfile("F:/apps/emulation_wii/font.ttf",front/"font.ttf")
rows=(Path("F:/apps/emulation_wii/catalog.tsv").read_text(encoding="utf8").splitlines())
paths=["mame2003/nbbatman.zip","fbneo_other/konami/punkshot2.zip"]
selected=[r for r in rows[1:] if r.split("\t")[-1] in paths]
assert len(selected)==2,selected
(front/"catalog.tsv").write_text("EMULATION_WII_V1\n"+"\n".join(selected)+"\n",encoding="utf8",newline="\n")
for path in paths:
    q=sd/"roms"/path;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(Path("F:/roms")/path,q)
gallery=front/"themes/gallery";gallery.mkdir(parents=True)
for name in ("base.ewt","base.gx","mame.ewt","mame.gx"):
    shutil.copyfile(Path("F:/apps/emulation_wii/themes/gallery")/name,gallery/name)
for name in ("fbneo.ewt","fbneo.gx"):shutil.copyfile(out/name,gallery/name)
(front/"theme-choice.txt").write_bytes(b"3\n")
''')
exec(compile(prefix,str(root/'tests/run_media_dolphin.py'),'exec'))
try:
    first=acquire(lambda im:len(im.getcolors(640*480))>500,'split-all')
    end=time.monotonic()+20
    while not stats[1] and time.monotonic()<end:time.sleep(.1)
    assert stats[1]
    for _ in range(6):press(8)
    def color(im,xy,wanted):
        return sum(abs(int(a)-b) for a,b in zip(im.getpixel(xy),wanted))<35
    mame=acquire(lambda im:color(im,(330,120),(255,212,102)),'split-mame')
    old=stamp();press(8)
    fbneo=acquire(lambda im:color(im,(400,120),(252,164,119)),'split-fbneo',old)
    time.sleep(3)
finally:
    stop.set()
    if p.poll() is None:p.terminate();p.wait(timeout=10)
    t.join(timeout=1);s.close()
sys.path.insert(0,str(root.parent/'FBNeo-PGM-Wii/tools'))
from read_dolphin_fat32 import read_file
log=read_file(raw,'apps/emulation_wii/debug.log')
(out/'screenshots/split-test.log').write_bytes(log)
assert b'THEME_LOGO  mame' in log and b'THEME_LOGO  fbneo' in log,log
assert raw.parent.parent.resolve()==scratch.resolve();raw.unlink()
print('PASS: both separate platform tabs and theme assets',flush=True)
