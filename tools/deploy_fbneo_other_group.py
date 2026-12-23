
from pathlib import Path
import csv,hashlib,shutil,os,argparse
parser=argparse.ArgumentParser()
parser.add_argument('--group',required=True,choices=['konami','sega','cave_toaplan','taito_dataeast','classic','other90s'])
parser.add_argument('--dol',required=True,type=Path)
parser.add_argument('--drivers',required=True,type=Path)
a=parser.parse_args()
root=Path('E:/code/wii/Emulation_wii')
work=root/'build/fbneo-other-import-20261223'
sd=Path('F:/');assert (sd/'Emulation-Wii-Arcade-Test.txt').is_file()
app=sd/'apps/emulation_wii'
grouped=list(csv.DictReader((work/'grouped-roms.tsv').open(encoding='utf8'),delimiter='\t'))
roms=[x for x in grouped if x['group']==a.group]
drivers={x.strip().lower() for x in a.drivers.read_text(encoding='utf-8-sig').splitlines() if x.strip()}
assert all(Path(x['rom']).stem.lower() in drivers for x in roms),[x['rom'] for x in roms if Path(x['rom']).stem.lower() not in drivers]
assert a.dol.stat().st_size>=256 and a.dol.stat().st_size<=16*1024**2
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
for x in roms:
    p=sd/'roms'/x['new_relative_path'];assert sha(p)==x['sha256'],p
core=app/'cores'/('fbneo_'+a.group)
core.mkdir(exist_ok=True)
cfg=(app/'cores/fbneo_cps12/retroarch.cfg').read_text(encoding='utf8').replace('fbneo_cps12','fbneo_'+a.group).replace('cps12-wii.opt',a.group+'-wii.opt').replace('sd:/roms/cps','sd:/roms/fbneo_other/'+a.group)
cfg=cfg.replace('fps_show = "true"','fps_show = "false"').replace('memory_show = "true"','memory_show = "false"')
for k in ('logs','saves','states','playlists','autoconfig'):(core/k).mkdir(exist_ok=True)
target=core/'boot.dol';digest=sha(a.dol)
if not target.exists():
    tmp=core/'boot.copying';shutil.copy2(a.dol,tmp);assert sha(tmp)==digest;os.replace(tmp,target)
assert sha(target)==digest
for name,data in [('retroarch.cfg',cfg.encode('utf8')),('drivers.txt',a.drivers.read_bytes())]:
    p=core/name
    if p.exists():assert p.read_bytes()==data,p
    else:p.write_bytes(data)
print(a.group,len(roms),'ROMs; drivers',len(drivers),'DOL',a.dol.stat().st_size,digest,flush=True)
