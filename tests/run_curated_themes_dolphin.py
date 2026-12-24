from pathlib import Path
import os,sys,shutil
root=Path('E:/code/wii/Emulation_wii')
scratch=Path.home()/'AppData/Local/Temp/ew-curated-themes'
out=root/'build/frontend-v0.8.6-themes'
os.chdir(root)
sys.argv=[__file__,'--dolphin',str(root.parent/'Dolphin-x64/Dolphin.exe'),'--fixture',str(root/'build/media-detail-060'),'--dol',str(out/'frontend.dol'),'--screenshots',str(out/'screenshots'),'theme-a']
runner=(root/'tests/run_media_dolphin.py').read_text(encoding='utf8')
prefix=runner.split("try:\n    first=acquire",1)[0].replace('dir=base/"build"','dir=scratch')
marker='shutil.copytree(args.fixture.resolve()/variant,sd)'
prefix=prefix.replace(marker,marker+r'''
front=sd/'apps/emulation_wii'
shutil.copyfile('F:/apps/emulation_wii/font.ttf',front/'font.ttf')
sys.path.insert(0,str(root/'tools'))
from texture import demo_cover
for pic in (front/'covers').rglob('*.gx'):
    if pic.stat().st_size==133120:pic.write_bytes(demo_cover(0 if 'FC Probe' in pic.name else 1))
gallery=root/'build/gallery-theme/apps/emulation_wii/themes/gallery'
shutil.copytree(gallery,front/'themes/gallery',dirs_exist_ok=True)
shutil.copytree(out/'apps/emulation_wii/themes/curated',front/'themes/curated',dirs_exist_ok=True)
(front/'theme-choice.txt').write_bytes(b'3\n')
''')
prefix=prefix.replace('Buttons/B = ', 'Buttons/Y = '+chr(96)+'Triangle'+chr(96)+'\\nButtons/B = ')
prefix=prefix.replace('D-Pad/Down =', 'D-Pad/Right = '+chr(96)+'Pad E'+chr(96)+'\\nD-Pad/Left = '+chr(96)+'Pad W'+chr(96)+'\\nD-Pad/Down =')
exec(compile(prefix,str(root/'tests/run_media_dolphin.py'),'exec'))
palettes=[(36,63,98),(101,38,42),(49,87,90),(88,60,41)]
names=['arcade','dragon','ink','wuxia']
def close(p,q):return sum(abs(a-b) for a,b in zip(p,q))<25
def snap(label,test=lambda im:True):
    time.sleep(.6)
    return acquire(lambda im:len(im.getcolors(640*480))>400 and test(im),label,())
try:
    first=snap('original-gallery',lambda im:close(im.getpixel((55,140)),(34,70,88)))
    end=time.monotonic()+20
    while not stats[1] and time.monotonic()<end:time.sleep(.1)
    assert stats[1]
    press(7);press(5);press(2)
    # gallery at row3 -> page2 row7; navigate to its first theme (index4).
    for _ in range(3):press(3)
    snap('theme-page2-before')
    for i,(name,palette) in enumerate(zip(names,palettes)):
        press(5)
        menu=snap(name+'-menu',lambda im:close(im.getpixel((58,116+56*i+3)),palette))
        press(6);press(6)
        library=snap(name,lambda im:close(im.getpixel((55,140)),palette))
        print(name,'selected color',library.getpixel((55,140)),flush=True)
        if i<3:
            press(7);press(5);press(1)
    # Restore original default through first page, then select wuxia again to check journal.
    press(7);press(5);press(4)
    for _ in range(3):press(3)
    snap('theme-page1')
    press(5);press(6);press(6)
    snap('default-restored',lambda im:close(im.getpixel((55,140)),(41,86,101)))
    press(7);press(5);press(2)
    for _ in range(3):press(1)
    press(5);press(6);press(6)
    snap('wuxia-reselected',lambda im:close(im.getpixel((55,140)),palettes[-1]))
finally:
    stop.set()
    if p.poll() is None:p.terminate();p.wait(timeout=10)
    t.join(timeout=1);s.close()
sys.path.insert(0,str(root.parent/'FBNeo-PGM-Wii/tools'))
from read_dolphin_fat32 import read_file
log=read_file(raw,'apps/emulation_wii/debug.log')
(out/'screenshots/theme-test.log').write_bytes(log)
pref=read_file(raw,'apps/emulation_wii/theme-choice.txt')
assert pref==b'7\n',pref
for n in names:assert ('THEME_CURATED  '+n).encode() in log, n
assert b'Emulation Wii 0.8.6' in log
assert raw.parent.parent.resolve()==scratch.resolve()
raw.unlink()
print('PASS: 4 themes, page navigation, default restored, saved preference',flush=True)
