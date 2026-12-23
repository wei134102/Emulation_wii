"""Manifest-backed deployment of already verified local expansion pack."""
from deploy_console_expansion import ROOT,pack,build,cartridges,cd_cores,cache_bytes,digest,write_atomic
import argparse,csv,os,shutil,datetime
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
def main():
    a=argparse.ArgumentParser();a.add_argument('sd',type=Path);v=a.parse_args()
    sd=v.sd.resolve();app=sd/'apps/emulation_wii'
    assert (sd/'Emulation-Wii-Arcade-Test.txt').is_file()
    assert digest(app/'frontend.dol')=='9096475ef85aa6afa9510ddf3ffe6bc5aff66d34ab850eabdf3f027681dac85e'
    # Each destination root is known absent. Avoid thousands of expensive
    # Windows resolve() calls for nonexistent FAT32 file paths.
    for slug in cartridges:assert not (sd/'roms'/slug).exists(),slug
    for slug in (*cartridges,*cd_cores):assert not (app/'cores'/slug).exists(),slug
    for parent in (sd/'roms',app/'cores'):
        assert parent.resolve().is_relative_to(sd)
    rows=list(csv.DictReader((pack/'roms.tsv').open(encoding='utf-8-sig',newline=''),delimiter='\t'))
    cores=list(csv.DictReader((pack/'cores.tsv').open(encoding='utf-8-sig',newline=''),delimiter='\t'))
    assert len(rows)==1618 and len(cores)==16
    roms=[];copies=[];seen=set();counts=Counter()
    for r in rows:
        slug=r['platform'];sys,exts=cartridges[slug]
        src=Path(r['destination']);rel=src.relative_to(pack/'roms')
        assert rel.parts[0]==slug and len(rel.parts)>=2 and '..' not in rel.parts and src.suffix.lower() in exts.split()
        rels=rel.as_posix();assert rels.casefold() not in seen;seen.add(rels.casefold())
        roms.append((src,rels,sys));copies.append((src,sd/'roms'/rel,int(r['bytes']),r['sha256']));counts[sys]+=1
    by={r['platform']:r for r in cores}
    assert set(by)==set(cartridges)|set(cd_cores)
    for slug,r in by.items():
        src=pack/'apps/emulation_wii/cores'/slug;dst=app/'cores'/slug
        copies.append((src/'boot.dol',dst/'boot.dol',int(r['bytes']),r['sha256']))
        config=src/'retroarch.cfg';copies.append((config,dst/'retroarch.cfg',config.stat().st_size,digest(config)))
    req=sum((n+32767)//32768*32768 for _,_,n,_ in copies)
    assert shutil.disk_usage(sd).free>req+64*1024*1024,(req,shutil.disk_usage(sd).free)
    cache=app/'scan-cache-v2.tsv';old=cache.read_bytes();new,added=cache_bytes(old,roms)
    print('Space required',req,'new entries',added,'ROMs',dict(counts),flush=True)
    backup=build/('sd-backup-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'));backup.mkdir()
    shutil.copyfile(app/'frontend.dol',backup/'frontend.dol');(backup/'scan-cache-v2.tsv').write_bytes(old)
    (build/'scan-cache-v2.tsv').write_bytes(new)
    def copy(row):
        src,dst,n,expected=row
        dst.parent.mkdir(parents=True,exist_ok=True)
        assert not dst.exists(),dst
        tmp=dst.with_name(dst.name+'.expansion.tmp');assert not tmp.exists(),tmp
        shutil.copyfile(src,tmp)
        assert tmp.stat().st_size==n and digest(tmp)==expected.lower(),src
        os.replace(tmp,dst)
        return dst.relative_to(sd).as_posix(),expected
    # Two readers/writers amortize latency of USB filesystem operations.
    with (backup/'copies.tsv').open('w',encoding='utf8',newline='\n') as log:
        log.write('relative_path\tsha256\n')
        with ThreadPoolExecutor(max_workers=2) as pool:
            for i,(rel,h) in enumerate(pool.map(copy,copies),1):
                log.write(rel+'\t'+h+'\n')
                if i%100==0:log.flush();print('Verified',i,'/',len(copies),flush=True)
    for slug in (*cartridges,*cd_cores):
        for name in ('saves','states','config','remaps','system','logs'):
            (app/'cores'/slug/name).mkdir(parents=True,exist_ok=True)
    assert cache.read_bytes()==old
    write_atomic(cache,build/'scan-cache-v2.tsv')
    assert digest(app/'frontend.dol')==digest(backup/'frontend.dol')
    write_atomic(app/'frontend.dol',build/'frontend.dol')
    assert cache.read_bytes()==new
    assert digest(app/'frontend.dol')==digest(build/'frontend.dol')
    print('Verified deployment',backup,flush=True)
if __name__=='__main__':main()