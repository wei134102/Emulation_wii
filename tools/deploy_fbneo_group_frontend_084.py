
from pathlib import Path
import csv,hashlib,os,shutil
ROOT=Path('E:/code/wii/Emulation_wii')
work=ROOT/'build/fbneo-other-import-20261223'
app=Path('F:/apps/emulation_wii')
rows=list(csv.reader((work/'new-catalogue-rows.tsv').open(encoding='utf8'),delimiter='\t'))
assert len(rows)==100 and all(len(r)==9 for r in rows)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
# Only launchable compiled groups are added to the cache. Unbuilt groups remain sorted on SD, not claimed playable.
ready={p.name[6:] for p in (app/'cores').glob('fbneo_*') if (p/'boot.dol').is_file() and (p/'drivers.txt').is_file()}
groups={'konami','sega','cave_toaplan','taito_dataeast','classic','other90s'}
ready &= groups
def eligible(r):
    parts=r[7].split('/')
    return parts[0]!='fbneo_other' or parts[1] in ready
for r in rows:
    assert (app.parent.parent/'roms'/r[7]).is_file(),r[7]
eligible_rows=[r for r in rows if eligible(r)]
# Existing Chinese names and tested status remain untouched.
cache=(app/'scan-cache-v2.tsv').read_text(encoding='utf8').splitlines()[1:]
by_path={r.split('\t')[7]:r.split('\t') for r in cache}
for r in eligible_rows:
    if r[0]=='PGM' and r[7].startswith('pgm/'):
        old=by_path.get('pgm_batch_test/'+Path(r[7]).name)
        if old and len(old)==9:
            r[1:7]=old[1:7]
def merge(name,cached):
    p=app/name;s=p.read_text(encoding='utf8').splitlines()
    old=s[1:];existing={r.split('\t')[7] for r in old}
    new=['\t'.join(r if cached else r[:8]) for r in eligible_rows if r[7] not in existing]
    lines=old+new
    assert len({x.split('\t')[7] for x in lines})==len(lines)
    header=f'EWCACHE1\t{len(lines)}' if cached else s[0]
    data=('\n'.join([header,*lines])+'\n').encode('utf8')
    tmp=p.with_suffix('.new-group.tmp');tmp.write_bytes(data);os.replace(tmp,p)
    assert p.read_bytes()==data
    print(name,len(old),'->',len(lines),len(new),'added')
merge('catalog.tsv',False);merge('scan-cache-v2.tsv',True)
candidate=ROOT/'build/frontend-v0.8.4/frontend.dol';target=app/'frontend.dol'
assert sha(candidate)=='b9ab3935d72347b90544ef9e74acd2fa84aebf95fb96922822bbb423415dd60d'
if sha(target)!=sha(candidate):
    assert sha(target)=='b67f3c8a8e3796d6bf4165c1103ac0d029af2989412ea91cde7378eb6d4bed8c'
    backup=app/'frontend.pre-group-0.8.3.dol';assert not backup.exists()
    shutil.copy2(target,backup)
    temp=app/'frontend.new-group.tmp';shutil.copy2(candidate,temp);assert sha(temp)==sha(candidate);os.replace(temp,target)
assert sha(target)==sha(candidate)
print('Available groups',sorted(ready),'new rows',len(eligible_rows),'frontend verified')
