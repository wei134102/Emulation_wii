"""Supplement unambiguous cover matches using ROM archive member names and local playlist payload checksums."""
from import_local_console_covers import REPORT,sources,idx,pick,fold,norm
from pathlib import Path
from collections import defaultdict,Counter
import csv,json,zlib,zipfile,os,re
root=Path('G:/retroarch')
pack=Path('H:/Emulation-Wii-Expansion-20261223/roms')
sd=Path('F:/roms')
sets={
 'FC':('FC','05 FC'),'SFC':('SFC','07 SFC'),'GBA':('GBA','02 GBA'),
 'MD':('MD','13 MD'),'SMS':('MS','12 SMS'),'GG':('GG','11 GG'),
 'GB':('GB','01 GB'),'GBC':('GBC','GB','01 GB'),
 'LYNX':('28 LYNX',),'NGP':('NGP','19 NGP'),'S32X':('Sega32X','15 S32X'),
 'VB':(), 'FDS':('06 FDS',),'PCE':('PCE','21 PCE'),'WS':('WS','18 WS')}
exts={
 'FC':{'.nes','.fc'},'SFC':{'.sfc','.smc'},'GBA':{'.gba'},
 'MD':{'.md','.bin','.smd','.gen'},'SMS':{'.sms'},'GG':{'.gg'},
 'GB':{'.gb','.dmg'},'GBC':{'.gbc','.cgb'},'LYNX':{'.lnx'},
 'NGP':{'.ngp','.ngc'},'S32X':{'.32x','.bin'},'VB':{'.vb','.vboy'},
 'FDS':{'.fds'},'PCE':{'.pce','.sgx'},'WS':{'.ws','.wsc'}}
def payload(path,sys):
    if path.suffix.casefold()=='.zip':
        try:
            with zipfile.ZipFile(path) as z:
                entries=[x for x in z.infolist() if not x.is_dir() and not x.flag_bits&1 and Path(x.filename).suffix.casefold() in exts[sys]]
                if len(entries)==1:
                    x=entries[0];return (x.file_size,x.CRC),Path(x.filename).stem
        except (OSError,zipfile.BadZipFile):return None,None
        return None,None
    if path.suffix.casefold() not in exts[sys]:return None,None
    size=path.stat().st_size
    if not 0<size<=32*1024*1024:return None,None
    crc=0
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):crc=zlib.crc32(b,crc)
    return (size,crc),path.stem
def candidate(exact,normal,*names):
    for name in names:
        if not name:continue
        art,state=pick(exact.get(fold(name)))
        if state=='matched':return art
    for name in names:
        if not name:continue
        art,state=pick(normal.get(norm(name)))
        if state=='matched':return art
    return None
def local_file(s):
    s=s.replace('\\','/')
    if not s.lower().startswith('sd:/'):return None
    rel=Path(s[4:])
    if rel.is_absolute() or '..' in rel.parts or ':' in str(rel):return None
    if rel.parts and rel.parts[0].lower()=='retroarch':p=Path('G:/')/rel
    else:p=root/rel
    return p if p.is_file() else None
def main():
    path=REPORT/'manifest.tsv'
    with path.open(encoding='utf8',newline='') as f:
        rr=csv.DictReader(f,delimiter='\t');fields=rr.fieldnames;rows=list(rr)
    if not (REPORT/'manifest.name-only.tsv').exists():(REPORT/'manifest.name-only.tsv').write_bytes(path.read_bytes())
    additional=Counter()
    for sys in sets:
        target=[r for r in rows if r['system']==sys and r['state'] in ('missing','ambiguous')]
        if not target:continue
        exact,normal=idx(sources[sys])
        identities=defaultdict(list)
        pending=[]
        for r in target:
            q=pack/r['rom']
            if not q.is_file():q=sd/r['rom']
            if not q.is_file():continue
            try:identity,member=payload(q,sys)
            except OSError:continue
            if identity is None:continue
            if q.suffix.casefold()=='.zip' and member:
                # Exact archive member stem identifies the physical cartridge game.
                art,state=pick(exact.get(fold(member)))
                if state=='matched':
                    r.update(state='matched',method='exact zipped ROM member',art=str(art));additional[sys]+=1;continue
            identities[identity].append(r);pending.append(r)
        if not identities:continue
        hash_art=defaultdict(set);seen=set()
        for stem in sets[sys]:
            for folder in ('playlists','playlists0','playlists1'):
                fp=root/folder/(stem+'.lpl')
                if not fp.is_file():continue
                try:items=json.loads(fp.read_text(encoding='utf-8-sig')).get('items',[])
                except (OSError,ValueError):continue
                for item in items:
                    s=item.get('path','');label=item.get('label','')
                    if not s:continue
                    q=local_file(s)
                    if not q or (q.suffix.casefold() not in exts[sys] and q.suffix.casefold()!='.zip'):continue
                    name=q.stem
                    art=candidate(exact,normal,label,name,re.sub(r'^\d{3}\s+','',label))
                    if not art:continue
                    pair=(q,art)
                    if pair in seen:continue
                    seen.add(pair)
                    try:ident,_=payload(q,sys)
                    except OSError:continue
                    if ident in identities:hash_art[ident].add(art)
        for ident,hit in hash_art.items():
            # Exact checksum identity; multiple visual choices pick the higher-priority local artwork only if unambiguous.
            hs=sorted(hit,key=lambda p:str(p).casefold())
            if len(hs)>1:
                # Every image is linked by same ROM checksum. Choose known high-priority directory.
                ranked=[(next((i for i,d in enumerate(sources[sys]) if p.is_relative_to(d)),1000),p) for p in hs]
                art,state=pick(ranked)
                if state!='matched':continue
            else:art=hs[0]
            for r in identities[ident]:
                if r['state'] not in ('missing','ambiguous'):continue
                r.update(state='matched',method='local playlist ROM CRC+size',art=str(art));additional[sys]+=1
        print(sys,'additional',additional[sys],flush=True)
    with path.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,delimiter='\t');w.writeheader();w.writerows(rows)
    print('Supplemented',sum(additional.values()),'total',dict(Counter(r['state'] for r in rows)),flush=True)
if __name__=='__main__':main()