'''Build a Wii widescreen bezel pack using exact basename matches and machine fallback.
Only paths and public driver display metadata are used. Never read ROM payloads.
Output is a staging directory, not the live SD card.
'''
from pathlib import Path
from PIL import Image
import argparse, csv, hashlib, math, re
import xml.etree.ElementTree as ET

PLATFORM={
 'PGM':('pgm','Arcade PGM (480)/PGM/PGM','fbneo_pgm'),
 'PSIKYO':('psikyo','Arcade Psikyo (480)/Psikyo/Psikyo','fbneo_psikyo'),
 'NEOGEO':('neogeo','Arcade Neo Geo (480)/NEO 1/neogeo1','fbneo_neogeo'),
 'MAME':('mame','Arcade MAME (480)/MAME 1/mame1',None),
 'CPS1':('cps1','Arcade CPS1 (480)/CPS1 1/Capcom-CPS1','fbneo_cps12'),
 'CPS2':('cps2','Arcade CPS2 (480)/CPS2 1/CPS2','fbneo_cps12'),
 'CPS3':('cps3','Arcade CPS3 (480)/CPS3 1/cps3','fbneo_cps3'),
 'M92':('m92','Arcade MAME (480)/MAME 1/mame1','mame_m92'),
}
WIDTH,HEIGHT=640,480
DISPLAY_ASPECT=16/9

def read_video_metadata(xml):
    info={}
    try:
        for _,e in ET.iterparse(xml,events=('end',)):
            if e.tag in ('game','machine'):
                v=e.find('video')
                if v is not None:
                    try: ratio=float(v.get('aspectx',''))/float(v.get('aspecty',''))
                    except (ValueError,ZeroDivisionError): ratio=0
                    if ratio>0:info[e.get('name','').casefold()]=(ratio,v.get('orientation',''))
                e.clear()
    except ET.ParseError as error:
        print('Display metadata incomplete; retaining only complete game entries:', error, flush=True)
    return info

def classify(rel):
    parts=rel.split('/')
    if parts[0] in ('pgm','pgm_batch_test'):return 'PGM','fbneo_pgm'
    if parts[0]=='psikyo':return 'PSIKYO','fbneo_psikyo'
    if parts[0]=='neogeo':return 'NEOGEO','fbneo_neogeo'
    if parts[0]=='mame2003':return 'M92','mame_m92'
    if parts[0]=='mame2003plus' and len(parts)>2:
        key='mame_'+parts[1].lower()
        if key in {f'mame_core{x}' for x in ('a','a2','b','b2','c','c2','c3','d','d2','e','e2','f','f2','g2','g_1','g_2','h')}:return 'MAME',key
    if parts[0]=='cps' and len(parts)>2 and parts[1] in ('cps1','cps2','cps3'):
        p=parts[1].upper(); return p,PLATFORM[p][2]
    return None,None

def center_window(image):
    alpha=image.getchannel('A')
    # Largest consecutive central transparent region. Find a conservative
    # all-transparent rectangle, inset several pixels from curved edges.
    w,h=image.size; cx=w//2;cy=h//2
    pix=alpha.load()
    if pix[cx,cy]>8:raise ValueError('center is not transparent')
    l=cx;r=cx+1;t=cy;b=cy+1
    while l>0 and pix[l-1,cy]<=8:l-=1
    while r<w and pix[r,cy]<=8:r+=1
    while t>0 and pix[cx,t-1]<=8:t-=1
    while b<h and pix[cx,b]<=8:b+=1
    l+=3;r-=3;t+=3;b-=3
    # Symmetrically trim edges until every pixel in the window is transparent.
    while r-l>=100 and b-t>=100:
        if alpha.crop((l,t,r,b)).getextrema()[1]<=8:return l,t,r,b
        l+=2;r-=2;t+=2;b-=2
    raise ValueError('no safe transparent screen window')

def fit(box,ratio):
    l,t,r,b=box
    pixel_ratio=ratio/(DISPLAY_ASPECT/(WIDTH/HEIGHT))
    w=r-l;h=b-t
    if w/h>pixel_ratio:w=int(h*pixel_ratio)
    else:h=int(w/pixel_ratio)
    w-=w%2;h-=h%2
    if min(w,h)<80:raise ValueError('viewport too small')
    return (l+(r-l-w)//2,t+(b-t-h)//2,w,h)

def image_for(source):
    with Image.open(source) as im:
        im=im.convert('RGBA')
        if im.size!=(WIDTH,HEIGHT):im=im.resize((WIDTH,HEIGHT),Image.Resampling.LANCZOS)
        box=center_window(im)
        return im,box

def make_art(source,out,name,ratio):
    im,box=image_for(source)
    if ratio<=0:ratio=((box[2]-box[0])/(box[3]-box[1]))*(DISPLAY_ASPECT/(WIDTH/HEIGHT))
    viewport=fit(box,ratio)
    # Keep the original illustration pixels, preserve alpha. Indexed PNG
    # reduces on-card storage; GX still uploads one normal RGBA8 texture.
    p=out/(name+'.png')
    if not p.exists():
        im=im.quantize(colors=128,method=Image.Quantize.FASTOCTREE,dither=Image.Dither.NONE)
        im.save(p,optimize=True)
    with Image.open(p) as test:
        x,y,w,h=viewport
        if test.convert('RGBA').getchannel('A').crop((x,y,x+w,y+h)).getextrema()[1]>8:
            # Preserve exact alpha if palette quantization affected the safe hole.
            full,_=image_for(source);full.save(p,optimize=True)
            with Image.open(p) as check:
                assert check.getchannel('A').crop((x,y,x+w,y+h)).getextrema()[1]<=8
    cfg=out/(name+'.cfg')
    if not cfg.exists():
        cfg.write_text(f'overlays = 1\noverlay0_overlay = "{name}.png"\noverlay0_full_screen = true\noverlay0_descs = 0\n',encoding='ascii')
    return viewport

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('sd',type=Path);ap.add_argument('out',type=Path)
    ap.add_argument('--game-art',type=Path,required=True)
    ap.add_argument('--machine-art',type=Path,required=True)
    ap.add_argument('--metadata',type=Path,required=True)
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    art=a.out/'art';art.mkdir(exist_ok=True)
    meta=read_video_metadata(a.metadata)
    index={p.stem.casefold():p for p in a.game_art.glob('*.png') if p.with_suffix('.cfg').is_file()}
    root=a.sd/'roms'
    core_app=a.sd/'apps/emulation_wii'
    mame={}
    with (core_app/'mame-groups.tsv').open(encoding='utf8',newline='') as f:
        for row in csv.DictReader(f,delimiter='\t'):
            key=row['dol'].split('/')[-2]
            folder=row['rom_folder'].split('/')[-1]
            names=(core_app/'cores'/key/'drivers.txt').read_text(encoding='ascii').splitlines()
            for n in names:
                identity=(folder,n)
                if identity in mame:raise ValueError('ambiguous MAME group')
                mame[identity]=key
    records=[];seen=set()
    # Prefer actual paths, not ZIP contents. Ignore BIOS sets.
    for f in sorted(p for d in root.iterdir() if d.is_dir() and d.name in ('pgm','pgm_batch_test','psikyo','neogeo','cps','mame2003','mame2003plus') for p in d.rglob('*.zip') if p.is_file()):
        rel=f.relative_to(root).as_posix();platform,core=classify(rel)
        name=f.stem.casefold()
        parts=rel.split('/')
        if parts[0]=='mame2003plus' and len(parts)==3:
            core=mame.get((parts[1],name))
            platform='MAME' if core else None
        if not platform or name in ('pgm','neogeo') or not re.fullmatch('[a-z0-9_]+',name):continue
        identity=(core,name)
        if identity in seen:continue
        seen.add(identity)
        ratio,orientation=meta.get(name,(0,''))
        if not ratio and platform in ('NEOGEO','CPS1','CPS2','CPS3','M92'):ratio=4/3
        if not ratio and platform=='PGM':
            ratio=3/4 if name.startswith(('ddp','espgal','ket','ketsui','ddpdoj')) else 4/3
        if not ratio and platform=='PSIKYO':
            ratio=4/3 if name.startswith(('daraku','tengai','sengoku','soldivid','gunbarl','gunbird','loderndf')) and name.startswith(('daraku','tengai','sengoku','soldivid','gunbarl','loderndf')) else 3/4
        src=index.get(name);kind='game'
        if src is not None:
            try:
                # Validate that the local per-game preset is static and names this exact image.
                cfg=src.with_suffix('.cfg').read_text(encoding='utf-8-sig',errors='replace')
                if not re.search(r'(?m)^overlay0_descs\s*=\s*0\s*$',cfg) or not re.search(r'(?m)^overlay0_overlay\s*=\s*"?'+re.escape(src.name)+r'"?\s*$',cfg):
                    raise ValueError('preset does not identify exact static image')
                v=make_art(src,art,'game_'+name,ratio)
                records.append((rel,core,name,kind,'game_'+name+'.cfg',*v));continue
            except (OSError,ValueError,AssertionError):pass
        # Fallback uses the machine border, not the art of a different clone.
        spec=PLATFORM[platform][1]; src=a.machine_art/(spec+'.png')
        if ratio and ratio<1:
            directory=src.parent
            vertical=next((p for p in directory.glob('*.png') if 'vertical' in p.stem.lower()),None)
            if vertical is None:
                vertical=next((p for p in directory.glob('*.png') if '-v' in p.stem.lower() or 'vert' in p.stem.lower()),None)
            if vertical is not None:src=vertical
        kind='machine';stem='machine_'+PLATFORM[platform][0]+('_v' if ratio and ratio<1 else '_h')
        try:
            v=make_art(src,art,stem,ratio or 4/3)
            records.append((rel,core,name,kind,stem+'.cfg',*v))
        except (OSError,ValueError,AssertionError):
            records.append((rel,core,name,'scanlines','scanlines.cfg',0,0,0,0))
    with (a.out/'overlay-map.tsv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(['rom','core','shortname','source','preset','x','y','width','height']);w.writerows(records)
    from collections import Counter
    print('Games',len(records),dict(Counter(x[3] for x in records)))
    print('Artwork bytes',sum(p.stat().st_size for p in art.iterdir()))
if __name__=='__main__':main()
