"""Dolphin smoke: platform themes, missing badge and damaged platform style."""
from pathlib import Path
import os
import sys

root = Path(__file__).resolve().parents[1]
os.chdir(root)
fixture = root/"build/media-detail-060"
dol = root/"dist/arcade-unified-theme-test/apps/emulation_wii/frontend.dol"
shots = root/"build/roadmap-theme-a23/screenshots"
sys.argv = [__file__, "--dolphin", str(root.parent/"Dolphin-x64/Dolphin.exe"),
            "--fixture", str(fixture), "--dol", str(dol), "--screenshots", str(shots), "theme-a"]
runner = (root/"tests/run_media_dolphin.py").read_text(encoding="utf-8")
prefix = runner.split("try:\n    first=acquire",1)[0]
assert len(prefix) != len(runner)
marker = 'shutil.copytree(args.fixture.resolve()/variant,sd)'
prefix=prefix.replace(marker,marker+'''
app = sd/"apps/emulation_wii"
shutil.copytree(base/"build/roadmap-theme-a23/apps/emulation_wii/themes",app/"themes")
theme_data = app/"themes/custom"
(theme_data/"snes.ewt").write_bytes(b"broken")
(theme_data/"pgm.gx").write_bytes(b"broken")
(app/"theme-choice.txt").write_bytes(b"2\\n")
''')
prefix=prefix.replace('Buttons/B = ', 'Buttons/Y = '+chr(96)+'Triangle'+chr(96)+'\\nButtons/B = ')
exec(compile(prefix,str(root/"tests/run_media_dolphin.py"),"exec"))
try:
    pack = sd/"apps/emulation_wii/themes/custom"
    rgb = tuple((pack/"base.ewt").read_bytes()[16:19])
    def is_color(actual,wanted):
        return sum(abs(a-b) for a,b in zip(actual,wanted)) <= 22
    def tab(i, wanted=rgb):
        return lambda im: is_color(im.getpixel((40+i*62,120)),wanted)
    previous = acquire(tab(0),"pack-base")
    end=time.monotonic()+15
    while stats[1]==0 and time.monotonic()<end: time.sleep(.15)
    assert stats[1]>0
    for i,tab_key in enumerate(("nes","snes","gba","pgm"),1):
        old=stamp()
        press(8)
        im=acquire(tab(i),"pack-"+tab_key,old)
        assert im.crop((264,37,396,71)).tobytes()!=previous.crop((264,37,396,71)).tobytes()
        previous=im
    for code in (7,5,3,3,5,6,6):
        press(code)
    acquire(tab(4,(126,228,203)),"pack-default")
    print("PASS: ALL/FC/SFC/GBA/PGM, fallback and settings->default",flush=True)
    time.sleep(8)  # allow Dolphin to flush the FAT rename before stopping
finally:
    stop.set()
    if p.poll() is None:
        p.terminate()
        p.wait(timeout=10)
    t.join(timeout=1)
    s.close()

sys.path.insert(0,str(root.parent/"FBNeo-PGM-Wii/tools"))
from read_dolphin_fat32 import read_file
log=read_file(raw,"apps/emulation_wii/debug.log")
(shots/"platform-test.log").write_bytes(log)
for key in ("base","nes","snes","gba"):
    assert b"THEME_PLATFORM  "+key.encode() in log,key
    assert b"THEME_LOGO  "+key.encode() in log,key
assert b"THEME  invalid asset" in log and b"THEME_LOGO_INVALID  pgm" in log
assert b"THEME  default" in log
assert read_file(raw,"apps/emulation_wii/theme-choice.txt")==b"0\n"
print("PASS: platform log, corrupt style and badge fallback, saved default",flush=True)

