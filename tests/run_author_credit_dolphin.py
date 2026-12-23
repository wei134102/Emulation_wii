
from pathlib import Path
import os, sys, shutil
root=Path.cwd()
out=root/'build/frontend-v0.8.3'
sys.argv=[__file__,'--dolphin',str(root.parent/'Dolphin-x64/Dolphin.exe'),'--fixture',str(root/'build/media-detail-060'),'--dol',str(out/'frontend.dol'),'--screenshots',str(out/'screenshots'),'theme-a']
runner=(root/'tests/run_media_dolphin.py').read_text(encoding='utf8')
prefix=runner.split("try:\n    first=acquire",1)[0]
marker='shutil.copytree(args.fixture.resolve()/variant,sd)'
prefix=prefix.replace(marker,marker+'\nshutil.copyfile("F:/apps/emulation_wii/font.ttf",sd/"apps/emulation_wii/font.ttf")')
prefix=prefix.replace('Buttons/B = ', 'Buttons/Y = '+chr(96)+'Triangle'+chr(96)+'\\nButtons/B = ')
exec(compile(prefix,str(root/'tests/run_media_dolphin.py'),'exec'))
try:
    first=acquire(lambda im:red(im) and theme(im,variant),'credit-footer')
    end=time.monotonic()+15
    while stats[1]==0 and time.monotonic()<end: time.sleep(.1)
    assert stats[1]>0
    old=stamp()
    press(7)
    settings=acquire(lambda im:im.crop((50,110,200,170)).tobytes()!=first.crop((50,110,200,170)).tobytes(),'credit-settings',old)
    for n in range(3): press(1)
    old=stamp()
    press(5)
    acquire(lambda im:im.crop((66,205,400,265)).tobytes()!=settings.crop((66,205,400,265)).tobytes(),'credit-about',old)
    time.sleep(2)
finally:
    stop.set()
    if p.poll() is None: p.terminate();p.wait(timeout=10)
    t.join(timeout=1);s.close()
if raw.exists():
    sys.path.insert(0,str(root.parent/'FBNeo-PGM-Wii/tools'))
    from read_dolphin_fat32 import read_file
    log=read_file(raw,'apps/emulation_wii/debug.log')
    (out/'screenshots/credit-test.log').write_bytes(log)
    assert b'SETTINGS  about' in log and b'Emulation Wii 0.8.3' in log,log
    raw.unlink()
    print('PASS: footer, settings about, version log',flush=True)
