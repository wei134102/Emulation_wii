
from pathlib import Path
import hashlib,os,shutil,csv
sd=Path('F:/');assert (sd/'Emulation-Wii-Arcade-Test.txt').is_file()
app=sd/'apps/emulation_wii'
root=Path('E:/code/wii/Emulation_wii')
out=root/'build/frontend-v0.8.5'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def replace(p,data):
    t=p.with_name(p.name+'.split.tmp');t.write_bytes(data);assert t.read_bytes()==data;os.replace(t,p);assert p.read_bytes()==data
expected={r['new_relative_path'] for r in csv.DictReader((root/'build/fbneo-other-import-20261223/grouped-roms.tsv').open(encoding='utf8'),delimiter='\t')}
assert len(expected)==88
for name in ('catalog.tsv','scan-cache-v2.tsv'):
    p=app/name;old=p.read_bytes();lines=old.decode('utf8').splitlines();header=lines[0];result=[];fb=set();count=0
    for line in lines[1:]:
        fields=line.split('\t')
        assert len(fields)==(9 if name.startswith('scan-cache') else 8)
        if fields[7].startswith('fbneo_other/'):
            assert fields[0] in ('M92','FBNEO'),fields
            fields[0]='FBNEO';fb.add(fields[7])
        if fields[0]=='M92':count+=1
        result.append('\t'.join(fields))
    assert fb==expected,(name,len(fb),expected-fb)
    assert len(result)==len(lines)-1
    back=out/(name+'.pre-split');back.write_bytes(old)
    replace(p,('\n'.join([header,*result])+'\n').encode('utf8'))
    print(name,'MAME',count,'FBNEO',len(fb),'total',len(result))
for theme,name in [('gallery','fbneo.ewt'),('gallery','fbneo.gx'),('custom','fbneo.gx')]:
    p=app/'themes'/theme/name;p.parent.mkdir(exist_ok=True,parents=True)
    q=out/name
    if p.exists():assert sha(p)==sha(q),p
    else:replace(p,q.read_bytes())
assert sha(app/'frontend.dol')=='b9ab3935d72347b90544ef9e74acd2fa84aebf95fb96922822bbb423415dd60d'
assert sha(out/'frontend.dol')=='e54816d38bac66252e0667a981fd011b3adbe18f66ac1fe85c36b8d332435185'
backup=app/'frontend.pre-split-0.8.4.dol';assert not backup.exists()
shutil.copy2(app/'frontend.dol',backup)
replace(app/'frontend.dol',(out/'frontend.dol').read_bytes())
# Preserve existing game file paths, favorites, marks, save data and DOLs. The new
# resume reader resolves the old saved platform index by its existing ROM path.
print('v0.8.5 DOL and new assets verified',sha(app/'frontend.dol'))
