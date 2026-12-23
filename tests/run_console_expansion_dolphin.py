"""Local, isolated Dolphin smoke: restore multi-digit PCE tab and chain to its core."""
from pathlib import Path
import sys,shutil,os,time
root=Path(__file__).resolve().parents[1]
scratch=Path('H:/Emulation-Wii-Expansion-20261223-test')
scratch.mkdir(exist_ok=True)
fixture=scratch/'fixture'; sd=fixture/'theme-a'; app=sd/'apps/emulation_wii'; app.mkdir(parents=True,exist_ok=True)
pack=Path('H:/Emulation-Wii-Expansion-20261223')
core=pack/'apps/emulation_wii/cores/pce'
assert (core/'boot.dol').is_file()
shutil.copytree(core,app/'cores/pce',dirs_exist_ok=True)
rom=next(p for p in (pack/'roms/pce').rglob('*.pce') if p.stat().st_size>=256*1024)
dest=sd/'roms/pce/fixture.pce';dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(rom,dest)
shutil.copyfile(Path('F:/apps/emulation_wii/font.ttf'),app/'font.ttf')
row='PCE\tPCE Test\t\tpcetest\tpt\t\t\tpce/fixture.pce'
(app/'catalog.tsv').write_text('EMULATION_WII_V1\n'+row+'\n',encoding='utf8')
(app/'scan-cache-v2.tsv').write_text('EWCACHE1\t1\n'+row+'\t0\n',encoding='utf8')
(app/'scan-manual.flag').write_text('manual\n')
(app/'debug.enable').touch()
(app/'resume.txt').write_text('EWRET1\n10\n\npce/fixture.pce\n',encoding='ascii',newline='\n')
sys.argv=[__file__,'--dolphin',str(root.parent/'Dolphin-x64/Dolphin.exe'),'--fixture',str(fixture),'--dol',str(root/'build/frontend-v0.8.0/frontend.dol'),'--screenshots',str(scratch/'screenshots'),'theme-a']
runner=(root/'tests/run_media_dolphin.py').read_text(encoding='utf8')
prefix=runner.split('try:\n    first=acquire',1)[0].replace('dir=base/"build"','dir=scratch')
exec(compile(prefix,str(root/'tests/run_media_dolphin.py'),'exec'))
try:
    first=acquire(lambda im:len(im.getcolors(640*480))>400,'console-initial')
    end=time.monotonic()+15
    while stats[1]==0 and time.monotonic()<end:time.sleep(.1)
    assert stats[1]>0
    old=stamp();press(5)
    detail=acquire(lambda im:im.crop((53,145,358,315)).tobytes()!=first.crop((53,145,358,315)).tobytes(),'console-details',old)
    press(5)
    time.sleep(18)
    im=latest()
    if im: im.save(scratch/'screenshots/console-after-launch.png')
finally:
    stop.set()
    if p.poll() is None:p.terminate();p.wait(timeout=10)
    t.join(timeout=1);s.close()
sys.path.insert(0,str(root.parent/'FBNeo-PGM-Wii/tools'))
from read_dolphin_fat32 import read_file
log=read_file(raw,'apps/emulation_wii/debug.log')
(scratch/'front.log').write_bytes(log)
print(log.decode('utf8',errors='replace'))
assert b'SESSION  Emulation Wii 0.8.0' in log
assert b'RESUME  restored selection' in log and b'LAUNCH  PCE preflight' in log and b'HANDOFF  starting PCE core' in log
print('PASS PCE multi-digit tab restore and DOL handoff',flush=True)