"""Dolphin regression for manual rescan, two-step deletion and problem filter.
Uses a fresh virtual SD with synthetic ROM files; never writes the physical card.
"""
from pathlib import Path
import sys, shutil, tempfile, time
from zipfile import ZipFile
root=Path(__file__).resolve().parents[1]
out=root/'build/frontend-v0.8.7-scan'
sys.path.insert(0,str(root.parent/'FBNeo-PGM-Wii/tools'))
from read_dolphin_fat32 import read_file
scratch=Path(tempfile.mkdtemp(prefix='ew-delete-regression-'))
fixture=scratch/'fixture/theme-a';app=fixture/'apps/emulation_wii';app.mkdir(parents=True)
shutil.copyfile('F:/apps/emulation_wii/font.ttf',app/'font.ttf')
(app/'debug.enable').touch();(app/'scan-manual.flag').write_text('manual\n',encoding='ascii')
rows=[
 ('FC','Delete target','nes/delete/fixture.nes',0),
 ('FC','Keep same basename','nes/keep/fixture.nes',0),
 ('FC','Curated Chinese','nes/\u4e2d\u6587.nes',0),
 ('FC','Deleted test','nes/deleted.nes',0),
 ('GBA','Zero bytes','gba/empty.gba',0),
 ('SFC','Folder','snes/folder.sfc',0),
 ('PGM','Problem game','pgm/a/kov.zip',3),
 ('PGM','Pending game','pgm/b/kov.zip',2),
]
records=['\t'.join([system,title,'','','','','',path]) for system,title,path,status in rows]
(app/'catalog.tsv').write_bytes(('EMULATION_WII_V1\n'+'\n'.join(records)+'\n').encode('utf8'))
(app/'scan-cache-v2.tsv').write_bytes((f'EWCACHE1\t{len(rows)}\n'+'\n'.join(r+'\t'+str(status) for r,(*_,status) in zip(records, rows))+'\n').encode('utf8'))
(app/'arcade-status.tsv').write_bytes(b'EWARCADE1\n3\tpgm/a/kov.zip\n2\tpgm/b/kov.zip\n')
(app/'favorites.tsv').write_bytes(b'EWLIST1\nnes/delete/fixture.nes\nnes/keep/fixture.nes\n')
(app/'recent.tsv').write_bytes(b'EWLIST1\nnes/delete/fixture.nes\nnes/keep/fixture.nes\n')
for name in ['nes/delete/fixture.nes','nes/keep/fixture.nes','nes/\u4e2d\u6587.nes','nes/new.nes','gba/empty.gba','pgm/a/kov.zip','pgm/b/kov.zip']:
 path=fixture/'roms'/name;path.parent.mkdir(parents=True,exist_ok=True)
 if name.endswith('.zip'):
  with ZipFile(path,'w') as z:z.writestr('fixture.txt',name)
 else:path.write_bytes(b'test fixture' if not name.endswith('empty.gba') else b'')
(fixture/'roms/snes/folder.sfc').mkdir(parents=True)
sys.argv=[__file__,'--dolphin',str(root.parent/'Dolphin-x64/Dolphin.exe'),'--fixture',str(scratch/'fixture'),'--dol',str(out/'frontend.dol'),'--screenshots',str(out/'screenshots'),'theme-a']
runner=(root/'tests/run_media_dolphin.py').read_text(encoding='utf8')
prefix=runner.split('try:\n    first=acquire',1)[0].replace('dir=base/"build"','dir=scratch')
prefix=prefix.replace('Buttons/B = ', 'Buttons/X = '+chr(96)+'Square'+chr(96)+'\\nButtons/Y = '+chr(96)+'Triangle'+chr(96)+'\\nButtons/B = ')
prefix=prefix.replace('D-Pad/Down =', 'D-Pad/Right = '+chr(96)+'Pad E'+chr(96)+'\\nD-Pad/Left = '+chr(96)+'Pad W'+chr(96)+'\\nD-Pad/Down =')
exec(compile(prefix,str(root/'tests/run_media_dolphin.py'),'exec'))
def snap(name):
 time.sleep(.45)
 # Last rendered frame is sufficient after an input settles.
 im=latest()
 assert im is not None,name
 dest=out/'screenshots'/('scan-delete-'+name+'.png');dest.parent.mkdir(exist_ok=True)
 im.save(dest)
 print(name,flush=True)
try:
 acquire(lambda im:len(im.getcolors(640*480))>400,'delete-before')
 end=time.monotonic()+20
 while not stats[1] and time.monotonic()<end:time.sleep(.1)
 assert stats[1]
 # Settings > scan > scan now.
 press(7);press(1);press(5);press(5);time.sleep(2)
 snap('rescan');press(6);press(6)
 # Details; cancel at both confirmation stages first.
 press(5);press(4);snap('first-confirm');press(5)
 snap('cancel-one');press(4);press(1);press(5);snap('second-confirm');press(5)
 snap('cancel-two')
 # Reenter, explicitly select Yes at each of the two prompts.
 press(4);press(1);press(5);press(1);press(5);time.sleep(2);snap('delete-result');press(6)
 # Settings > page 2 > list filter > hide problems.
 press(7);press(2);press(1);press(1);press(5);snap('filter-menu')
 for _ in range(4):press(1)
 snap('hide-selected');press(5);snap('filtered-list')
 time.sleep(1)
finally:
 stop.set()
 if p.poll() is None:p.terminate();p.wait(timeout=10)
 t.join(timeout=1);s.close()
log=read_file(raw,'apps/emulation_wii/debug.log')
cache=read_file(raw,'apps/emulation_wii/scan-cache-v2.tsv')
base_data=read_file(raw,'apps/emulation_wii/catalog.tsv')
(out/'dolphin-scan-delete.log').write_bytes(log);(out/'dolphin-scan-delete-cache.tsv').write_bytes(cache)
print(log.decode('utf8','replace'),flush=True)
def paths(data):
 return {r.split('\t')[7]:r.split('\t')[1] for r in data.decode('utf8').splitlines()[1:]}
assert 'nes/delete/fixture.nes' not in paths(cache),paths(cache)
assert 'nes/delete/fixture.nes' not in paths(base_data),paths(base_data)
assert paths(cache)=={'nes/keep/fixture.nes':'Keep same basename','nes/\u4e2d\u6587.nes':'Curated Chinese','nes/new.nes':'new','pgm/a/kov.zip':'Problem game','pgm/b/kov.zip':'Pending game'},paths(cache)
assert read_file(raw,'roms/nes/keep/fixture.nes')==b'test fixture'
try:read_file(raw,'roms/nes/delete/fixture.nes')
except (FileNotFoundError,KeyError,RuntimeError):pass
else:raise AssertionError('Selected ROM still exists')
for name in ('favorites.tsv','recent.tsv'):
 assert read_file(raw,'apps/emulation_wii/'+name)==b'EWLIST1\nnes/keep/fixture.nes\n',name
assert read_file(raw,'apps/emulation_wii/arcade-status.tsv')==(app/'arcade-status.tsv').read_bytes()
print('PASS: scan, exact file deletion, base/cache/favorites/recent synchronization. Inspect filter screenshot and confirmation screenshots.',flush=True)
