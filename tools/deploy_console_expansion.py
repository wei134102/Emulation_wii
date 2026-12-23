"""Deploy only new cartridge ROMs and core DOLs, preserving existing data and cache."""
import argparse,hashlib,os,shutil,re,datetime
from pathlib import Path
from collections import Counter
from import_gamelists import keys
ROOT=Path(__file__).resolve().parents[1]
pack=Path('H:/Emulation-Wii-Expansion-20261223')
build=ROOT/'build/frontend-v0.8.0'
cartridges={'md':('MD','.md .smd .bin .gen .zip'),
'pce':('PCE','.pce .sgx .zip'),'sms':('SMS','.sms .zip'),'gg':('GG','.gg .zip'),
'gb':('GB','.gb .dmg .zip'),'gbc':('GBC','.gbc .cgb .zip'),'s32x':('S32X','.32x .bin .zip'),
'ngp':('NGP','.ngp .ngc .zip'),'lynx':('LYNX','.lnx .zip'),'ws':('WS','.ws .wsc .zip'),
'vb':('VB','.vb .vboy .zip'),'fds':('FDS','.fds .zip')}
cd_cores=('mega_cd','pce_cd','neo_cd','ps1')
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def write_atomic(dst,src):
    dst.parent.mkdir(parents=True,exist_ok=True)
    tmp=dst.with_name(dst.name+'.expansion.tmp')
    assert not tmp.exists(),tmp
    h=hashlib.sha256()
    with src.open('rb') as f,tmp.open('xb') as out:
        for b in iter(lambda:f.read(1024*1024),b''):
            h.update(b);out.write(b)
        out.flush();os.fsync(out.fileno())
    assert digest(tmp)==h.hexdigest(),dst
    os.replace(tmp,dst)
    assert digest(dst)==h.hexdigest(),dst
    return h.hexdigest()
def cache_bytes(old,roms):
    lines=old.decode('utf8').splitlines();magic,count=lines[0].split('\t')
    assert magic=='EWCACHE1' and int(count)==len(lines)-1
    rows=[x.split('\t') for x in lines[1:]]
    assert all(len(x)==9 for x in rows)
    paths={x[7].casefold() for x in rows}
    new=[]
    for src,rel,system in roms:
        if rel.casefold() in paths:continue
        title=src.stem
        pinyin,initials=keys(title)
        row=[system,title,'',pinyin[:191],initials[:511],'','',rel,'0']
        limits=[24,512,96,192,512,256,256,512,2]
        assert all(len(x.encode('utf8'))<n and not any(ord(ch)<32 for ch in x) for x,n in zip(row,limits)),rel
        new.append(row);paths.add(rel.casefold())
    assert len(rows)+len(new)<=12000
    data='EWCACHE1\t'+str(len(rows)+len(new))+'\n'+'\n'.join('\t'.join(r) for r in rows+new)+'\n'
    return data.encode('utf8'),len(new)
def main():
    a=argparse.ArgumentParser();a.add_argument('sd',type=Path);a.add_argument('--apply',action='store_true');v=a.parse_args();sd=v.sd.resolve()
    assert (sd/'Emulation-Wii-Arcade-Test.txt').is_file()
    app=sd/'apps/emulation_wii';assert digest(app/'frontend.dol')=='9096475ef85aa6afa9510ddf3ffe6bc5aff66d34ab850eabdf3f027681dac85e'
    roms=[];copies=[];counts=Counter()
    for folder,(sys,exts) in cartridges.items():
        root=pack/'roms'/folder;assert root.is_dir(),root
        for p in sorted(root.rglob('*')):
            if not p.is_file() or p.suffix.lower() not in exts.split():continue
            assert p.resolve().is_relative_to(root.resolve())
            rel=p.relative_to(pack/'roms').as_posix()
            assert len(rel.encode('utf8'))<512 and not any(ord(x)<32 for x in rel)
            roms.append((p,rel,sys));copies.append((p,sd/'roms'/rel));counts[sys]+=1
    for folder in (*cartridges,*cd_cores):
        core=pack/'apps/emulation_wii/cores'/folder
        for filename in ('boot.dol','retroarch.cfg'):
            p=core/filename;assert p.is_file(),p
            copies.append((p,app/'cores'/folder/filename))
    conflicts=[];pending=[]
    for p,dst in copies:
        assert dst.resolve().is_relative_to(sd)
        if dst.is_file():
            if p.stat().st_size!=dst.stat().st_size or digest(p)!=digest(dst):conflicts.append(str(dst))
        else:pending.append((p,dst))
    assert not conflicts,('Existing different files; no overwrite',conflicts[:10])
    cluster=32768;space=sum((p.stat().st_size+cluster-1)//cluster*cluster for p,_ in pending)
    assert shutil.disk_usage(sd).free>space+64*1024*1024,(space,shutil.disk_usage(sd).free)
    cache=app/'scan-cache-v2.tsv';old=cache.read_bytes();new,added=cache_bytes(old,roms)
    print('Card space required',space,'bytes; ROMs',dict(counts),'total',len(roms),'new cache rows',added,'core sets',len(cartridges)+len(cd_cores),flush=True)
    if not v.apply:return
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    backup=build/('sd-backup-'+stamp);backup.mkdir()
    shutil.copyfile(app/'frontend.dol',backup/'frontend.dol')
    (backup/'scan-cache-v2.tsv').write_bytes(old)
    assert (backup/'scan-cache-v2.tsv').read_bytes()==old
    (build/'scan-cache-v2.tsv').write_bytes(new)
    manifest=backup/'copies.tsv'
    with manifest.open('w',encoding='utf8',newline='\n') as log:
        log.write('relative_path\tsha256\n')
        for i,(p,dst) in enumerate(pending,1):
            h=write_atomic(dst,p);log.write(f'{dst.relative_to(sd).as_posix()}\t{h}\n')
            if i%100==0:log.flush();print('Verified',i,'/',len(pending),flush=True)
    for folder in (*cartridges,*cd_cores):
        for name in ('saves','states','config','remaps','system','logs'):
            (app/'cores'/folder/name).mkdir(parents=True,exist_ok=True)
    assert cache.read_bytes()==old
    write_atomic(cache,build/'scan-cache-v2.tsv')
    # Frontend written last; previous DOL preserved. No ROMs or other cores overwritten.
    assert digest(app/'frontend.dol')==digest(backup/'frontend.dol')
    write_atomic(app/'frontend.dol',build/'frontend.dol')
    assert cache.read_bytes()==new
    assert digest(app/'frontend.dol')==digest(build/'frontend.dol')
    print('Verified deployment',backup,flush=True)
if __name__=='__main__':main()