"""Boot original synthetic GBA test cartridge via actual SD VBA GX from raw/ZIP input."""
from pathlib import Path
import os,sys,shutil,subprocess,tempfile,time,zipfile
from make_gba_fixture import yellow_rom
from PIL import Image
root=Path(__file__).resolve().parents[1]
out=root/'build/frontend-v0.8.8-gba'
sys.path.insert(0,str(root.parent/'FBNeo-PGM-Wii/tools'))
from read_dolphin_fat32 import read_file
kind=sys.argv[1] if len(sys.argv)>1 else 'zip'
assert kind in ('gba','zip')
scratch=Path(tempfile.mkdtemp(prefix='ew-gba-'+kind+'-'))
fixture=scratch/'fixture/theme-a';app=fixture/'apps/emulation_wii';app.mkdir(parents=True)
shutil.copyfile('F:/apps/emulation_wii/font.ttf',app/'font.ttf')
core=app/'cores/gba';core.mkdir(parents=True)
shutil.copyfile('F:/apps/emulation_wii/cores/gba/boot.dol',core/'boot.dol')
(app/'debug.enable').touch()
romfolder=fixture/'roms/gba/sub';romfolder.mkdir(parents=True)
name='\u4e2d\u6587\u6d4b\u8bd5.zip' if kind=='zip' else 'GBA Probe.'+kind
target=romfolder/name
if kind=='gba':target.write_bytes(yellow_rom())
elif kind=='zip':
 with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED) as z:z.writestr('GBA Probe.gba',yellow_rom())
(romfolder/'invalid.zip').write_bytes(b'PK\x03\x04bad')
with zipfile.ZipFile(romfolder/'wrong.zip','w') as z:z.writestr('game.nes',b'not gba')
# Boot through the exact front end and actual current core.
sys.argv=[__file__,'--dolphin',str(root.parent/'Dolphin-x64/Dolphin.exe'),'--fixture',str(scratch/'fixture'),'--dol',str(out/'frontend.dol'),'--screenshots',str(out/'screenshots'),'theme-a']
runner=(root/'tests/run_media_dolphin.py').read_text(encoding='utf8')
prefix=runner.split('try:\n    first=acquire',1)[0].replace('dir=base/"build"','dir=scratch')
exec(compile(prefix,str(root/'tests/run_media_dolphin.py'),'exec'))
passed=False
try:
 acquire(lambda im:len(im.getcolors(640*480))>400,'gba-'+kind+'-front')
 end=time.monotonic()+20
 while not stats[1] and time.monotonic()<end:time.sleep(.1)
 assert stats[1]
 press(5);time.sleep(.5);press(5)
 deadline=time.monotonic()+45
 while time.monotonic()<deadline:
  for frame in sorted((prof/'Dump/Textures').glob('xfb*.png'),key=lambda f:f.stat().st_mtime_ns,reverse=True)[:6]:
   try:
    im=Image.open(frame).convert('RGB');r,g,b=im.getpixel((im.width//2,im.height//2))
    if r>180 and g>180 and b<100:
     dest=out/'screenshots'/('gba-'+kind+'-game.png');dest.parent.mkdir(exist_ok=True)
     im.save(dest);print(kind,'yellow cartridge reached',r,g,b,flush=True);passed=True;break
   except OSError:pass
  if passed:break
  if p.poll() is not None:break
  time.sleep(.25)
finally:
 stop.set()
 if p.poll() is None:p.terminate();p.wait(timeout=10)
 t.join(timeout=1);s.close()
log=read_file(raw,'apps/emulation_wii/debug.log')
cache=read_file(raw,'apps/emulation_wii/scan-cache-v2.tsv')
(out/('dolphin-'+kind+'.log')).write_bytes(log)
(out/('dolphin-'+kind+'-cache.tsv')).write_bytes(cache)
print(log.decode('utf8','replace')[-2200:],flush=True)
assert cache.decode('utf8').splitlines()[0]=='EWCACHE1\t1',cache
assert ('gba/sub/'+name).encode('utf8') in cache,cache
assert passed,kind+' did not reach synthetic GBA yellow screen'
print('PASS',kind,'scan and actual core boot',flush=True)
