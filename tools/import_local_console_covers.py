"""Import local per-platform cover art into Emulation Wii, never guessing across systems."""
from pathlib import Path
from collections import defaultdict,Counter
from concurrent.futures import ThreadPoolExecutor
import argparse,csv,hashlib,os,re,stat,unicodedata
from texture import cover_texture,COVER
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'build/local-cover-import-20261223'; REPORT.mkdir(exist_ok=True)
H2=Path('H:/apps/usbloader_gx/images/2D')
HW=Path('H:/wiiflow/covers')
G=Path('G:/retroarch/thumbnails')
EXT={'.png','.jpg','.jpeg','.webp','.bmp'}
ROMEXT={'.zip','.7z','.nes','.sfc','.smc','.gba','.gb','.gbc','.dmg','.cgb','.fds','.md','.smd','.gen','.bin','.pce','.sgx','.sms','.gg','.32x','.ngp','.ngc','.lnx','.ws','.wsc','.vb','.vboy'}
SIZE=COVER[0]*COVER[1]*4
def dirs(h2=(),hw=(),g=()):
    return [*(H2/x for x in h2),*(HW/x for x in hw),*(G/x/'Named_Boxarts' for x in g)]
sources={
 'MD':dirs(('md','MDColor','mdhack'),('Sega/Mega Drive',),('13 MD','MD','Sega - Mega Drive - Genesis')),
 'PCE':dirs(('pce',),('NEC/PCE','NEC/SGFX','NEC/TG16'),('21 PCE','PCE','NEC - PC Engine','NEC - PC Engine SuperGrafx','NEC - TurboGrafx 16')),
 'SMS':dirs(('sms','ms'),('Sega/Master System',),('MS','12 SMS','Sega - Master System - Mark III')),
 'GG':dirs(('gg',),('Sega/Game Gear',),('GG','11 GG','Sega - Game Gear')),
 'GB':dirs(('gb',),('Nintendo/GB',),('GB','Nintendo - Game Boy','01 GB')),
 'GBC':dirs(('gbc',),('Nintendo/GBC',),('GBC','Nintendo - Game Boy Color','01 GB')),
 'S32X':dirs(('32x','s32x'),('Sega/32X',),('15 S32X','Sega32X')),
 'NGP':dirs(('ngp',),('NEO/Neo Pocket/BW','NEO/Neo Pocket/Color'),('NGP','19 NGP','SNK - Neo Geo Pocket','SNK - Neo Geo Pocket Color')),
 'LYNX':dirs(('lynx',),('Atari/Lynx',),('28 LYNX','Atari - Lynx')),
 'WS':dirs(('ws',),('WonderSwan/BW','WonderSwan/Color'),('WS','18 WS','Bandai - WonderSwan','Bandai - WonderSwan Color')),
 'VB':dirs(('vb',),('Nintendo/VB',),('Nintendo - Virtual Boy',)),
 'FDS':dirs(('fds',),('Nintendo/FDS',),('06 FDS','Nintendo - Family Computer Disk System')),
 'FC':dirs(('fc','fchack','fchd'),('Nintendo/NES',),('FC','05 FC','Nintendo - Famicom','Nintendo - Nintendo Entertainment System')),
 'SFC':dirs(('sfc','sfchack'),('Nintendo/SNES',),('SFC','07 SFC','Nintendo - Super Famicom','Nintendo - Super Nintendo Entertainment System')),
 'GBA':dirs(('GBA','gbaold'),('Nintendo/GBA',),('GBA','02 GBA','Nintendo - Game Boy Advance')),
 'PGM':dirs(('pgm',),(),('47 PGM',)),
 'PSIKYO':dirs(('psikyo',),(),('49 PSIKYO','Arcade Classics - Psikyo')),
 'NEOGEO':dirs(('neogeo',),(),('NeoGeo','45 NEOGEO','46 NEOHACK','SNK - Neo Geo')),
 'M92':dirs(('MAME2003','mame','mame4wii','arcade'),('MAME',),('MAME','MAME - 2003','42 MAME','41 ARCADE','Arcade Classics - Irem')),
 'CPS':dirs(('arcade','MAME2003','mame'),('FBA',),('CPS1','CPS2','CPS3','FBA','44 CAPCOM','43 FBA','Arcade Classics - Capcom')),
}
sources['MAME']=sources['M92']
def scan(root):
    todo=[root]
    while todo:
        cur=todo.pop()
        try:
            with os.scandir(cur) as it:
                for e in it:
                    if e.is_symlink():continue
                    if e.is_dir(follow_symlinks=False):
                        if os.name=='nt' and e.stat(follow_symlinks=False).st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:continue
                        todo.append(Path(e.path))
                    elif e.is_file(follow_symlinks=False):yield Path(e.path),e.stat(follow_symlinks=False).st_size
        except (FileNotFoundError,NotADirectoryError,PermissionError):continue
def fold(s):
    return unicodedata.normalize('NFKC',s).casefold().strip()
def norm(s):
    s=fold(s)
    # Chinese libraries use an A-Z sorting initial before the title and optional stars.
    s=re.sub(r'^[a-z]\s*(?:[★☆]\s*)?(?=[\u3400-\u9fff])','',s)
    s=re.sub(r'^[★☆]\s*(?=[\u3400-\u9fff])','',s)
    return re.sub(r'\s+',' ',s).strip()
def aliases(p):
    name=p.stem
    # Preserve version suffixes unless the duplicate suffix appears AFTER a ROM extension.
    nd=re.sub(r'((?:'+'|'.join(re.escape(x) for x in sorted(ROMEXT))+r'))\s+\(\d+\)$',r'\1',name,flags=re.I)
    return sorted({fold(name),fold(nd),fold(Path(nd).stem) if Path(nd).suffix.casefold() in ROMEXT else fold(nd)})
def read_catalog(app):
    lines=(app/'scan-cache-v2.tsv').read_text(encoding='utf8').splitlines()
    magic,n=lines[0].split('\t');assert magic=='EWCACHE1' and int(n)==len(lines)-1
    rows=[x.split('\t') for x in lines[1:]];assert all(len(x)==9 for x in rows)
    return rows
def idx(roots):
    exact=defaultdict(list);normal=defaultdict(list)
    for rank,root in enumerate(roots):
        if not root.is_dir():continue
        for p,n in scan(root):
            if p.suffix.casefold() not in EXT or n<=0 or n>16*1024*1024:continue
            for key in aliases(p):
                # An exact unadorned name outranks auto-generated duplicate names.
                duplicate=bool(re.search(r'\s+\(\d+\)$',p.stem) and fold(p.stem)!=key)
                priority=rank*3+(2 if duplicate else 0 if key==fold(p.stem) else 1)
                exact[key].append((priority,p))
                normal[norm(key)].append((priority,p))
    return exact,normal
def pick(hits):
    if not hits:return None,'missing'
    rank=min(x[0] for x in hits); best=sorted(set(p for r,p in hits if r==rank),key=lambda p:str(p).casefold())
    if len(best)==1:return best[0],'matched'
    # Identical bytes in duplicate artwork names are equivalent. Do not choose different images blindly.
    hashes={hashlib.sha256(p.read_bytes()).digest() for p in best}
    if len(hashes)==1:return best[0],'matched'
    return None,'ambiguous'
def plan(sd):
    app=sd/'apps/emulation_wii';cover=app/'covers';roots=sd/'roms'
    rows=read_catalog(app)
    actual={p.relative_to(roots).as_posix().casefold() for p,n in scan(roots) if n>0}
    existing={p.relative_to(cover).as_posix().casefold():n for p,n in scan(cover)}
    counts=defaultdict(Counter); names=defaultdict(Counter)
    for row in rows:
        sys,title,*_,rel,status=row
        if rel.casefold() not in actual:continue
        for name in {norm(Path(rel).stem),norm(title)}:names[sys][name]+=1
    plan=[];indexes={}
    for row in rows:
        sys,title,*_,rel,status=row
        if rel.casefold() not in actual:counts[sys]['rom_missing']+=1;continue
        if sys not in sources:counts[sys]['no_source']+=1;continue
        if existing.get((rel+'.gx').casefold())==SIZE:counts[sys]['existing']+=1;continue
        if sys not in indexes:
            indexes[sys]=idx(sources[sys]);print('Indexed',sys,len(indexes[sys][0]),flush=True)
        exact,normal=indexes[sys];path=Path(rel);art=None;state='missing';method=''
        # Exact archive filename (including extension) wins over stem and display title.
        for candidate,kind in [(fold(path.name),'file'),(fold(path.stem),'stem'),(fold(title),'title')]:
            if kind=='title' and names[sys][norm(title)]>1:continue
            art,state=pick(exact.get(candidate))
            if state=='matched':method=kind;break
            if state=='ambiguous':break
        if state=='missing':
            for candidate,kind in [(norm(path.stem),'normalized stem'),(norm(title),'normalized title')]:
                if names[sys][candidate]>1:continue
                art,state=pick(normal.get(candidate))
                if state=='matched':method=kind;break
                if state=='ambiguous':break
        if state=='missing' and sys=='FC':
            # This user's NES folder numbers titles 001..201 for browsing; only strip that known prefix.
            cleaned=re.sub(r'^\d{3}\s+(?=[\u3400-\u9fff])','',title)
            cleaned=re.sub(r'\s+(?:中文版|汉化版)$','',cleaned)
            if cleaned!=title:
                art,state=pick(normal.get(norm(cleaned)))
                if state=='matched':method='numbered FC title'
        # 01 GB is a combined folder. Don't assign the same normalized title to two different GB/GBC games.
        if art is not None and sys in ('GB','GBC') and '01 GB' in art.parts:
            other='GBC' if sys=='GB' else 'GB'
            if any(names[other][x] for x in {norm(path.stem),norm(title)}):
                art=None;state='ambiguous'
        counts[sys][state]+=1;plan.append((sys,rel,title,state,method,str(art) if art else ''))
    data=REPORT/'manifest.tsv'
    with data.open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(['system','rom','title','state','method','art']);w.writerows(plan)
    for sys,c in sorted(counts.items()):print(sys,dict(c),flush=True)
    total=Counter()
    for c in counts.values():total.update(c)
    print('TOTAL',dict(total),'required MiB',round(total['matched']*SIZE/2**20,1),flush=True)
    (REPORT/'cache.sha256').write_text(hashlib.sha256((app/'scan-cache-v2.tsv').read_bytes()).hexdigest())
def apply(sd):
    app=sd/'apps/emulation_wii';out=app/'covers';out.mkdir(exist_ok=True)
    assert hashlib.sha256((app/'scan-cache-v2.tsv').read_bytes()).hexdigest()==(REPORT/'cache.sha256').read_text()
    rows=[r for r in csv.DictReader((REPORT/'manifest.tsv').open(encoding='utf8',newline=''),delimiter='\t') if r['state']=='matched']
    present={p.relative_to(out).as_posix().casefold():n for p,n in scan(out)}
    rows=[r for r in rows if present.get((r['rom']+'.gx').casefold())!=SIZE]
    print('Additional images to convert',len(rows),flush=True)
    import shutil
    assert shutil.disk_usage(sd).free>len(rows)*163840+32*1024*1024
    def convert(r):
        rel=Path(r['rom']);assert not rel.is_absolute() and '..' not in rel.parts
        src=Path(r['art']);dst=out/(r['rom']+'.gx')
        if dst.is_file() and dst.stat().st_size==SIZE:return r['rom'],'existing'
        if dst.exists():
            backup=REPORT/'invalid-originals'/rel.parent/(rel.name+'.gx')
            backup.parent.mkdir(parents=True,exist_ok=True);assert not backup.exists()
            shutil.copyfile(dst,backup)
        try:
            with src.open('rb') as f:data=cover_texture(f)
        except (OSError,ValueError,Image.DecompressionBombError) as exc:
            return r['rom'],'invalid'
        assert len(data)==SIZE
        dst.parent.mkdir(parents=True,exist_ok=True)
        tmp=dst.with_name(dst.name+'.cover.tmp')
        with tmp.open('xb') as f:f.write(data)
        assert tmp.read_bytes()==data
        os.replace(tmp,dst)
        return r['rom'],'exported'
    from PIL import Image
    totals=Counter()
    with (REPORT/'deployment.tsv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(['rom','state'])
        with ThreadPoolExecutor(max_workers=4) as pool:
            for i,(rom,state) in enumerate(pool.map(convert,rows),1):
                w.writerow((rom,state));totals[state]+=1
                if i%100==0:f.flush();print('Converted',i,'/',len(rows),dict(totals),flush=True)
    print('DEPLOYED',dict(totals),flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('sd',type=Path);ap.add_argument('--apply',action='store_true');a=ap.parse_args()
    sd=a.sd.resolve();assert (sd/'Emulation-Wii-Arcade-Test.txt').is_file()
    if a.apply:apply(sd)
    else:plan(sd)