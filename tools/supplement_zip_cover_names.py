from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv,zipfile
from import_local_console_covers import REPORT,sources,idx,pick,fold
from supplement_local_console_covers import exts
path=REPORT/'manifest.tsv'
with path.open(encoding='utf8',newline='') as f:
    rd=csv.DictReader(f,delimiter='\t');fields=rd.fieldnames;rows=list(rd)
pack=Path('H:/Emulation-Wii-Expansion-20261223')
with (pack/'roms.tsv').open(encoding='utf-8-sig',newline='') as f:
    local={Path(r['destination']).relative_to(pack/'roms').as_posix():Path(r['destination']) for r in csv.DictReader(f,delimiter='\t')}
candidates=[r for r in rows if r['state']!='matched' and r['system'] in exts and r['rom'] in local and local[r['rom']].suffix.lower()=='.zip']
indexed={sys:idx(sources[sys])[0] for sys in set(r['system'] for r in candidates)}
def match(r):
    p=local[r['rom']];sys=r['system']
    try:
        with zipfile.ZipFile(p) as z:
            infos=[f for f in z.infolist() if not f.is_dir() and not f.flag_bits&1 and Path(f.filename).suffix.lower() in exts[sys]]
            if len(infos)!=1:return None
            member=Path(infos[0].filename).stem
        art,state=pick(indexed[sys].get(fold(member)))
        if state=='matched':return r,art
    except (OSError,zipfile.BadZipFile):pass
    return None
cnt=Counter()
with ThreadPoolExecutor(max_workers=8) as pool:
    for i,m in enumerate(pool.map(match,candidates),1):
        if m:
            r,art=m;r.update(state='matched',method='exact zipped ROM member',art=str(art));cnt[r['system']]+=1
        if i%100==0:print(i,'/',len(candidates),'matched',sum(cnt.values()),flush=True)
with path.open('w',encoding='utf8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=fields,delimiter='\t');w.writeheader();w.writerows(rows)
print('ZIP member matches',dict(cnt),flush=True)