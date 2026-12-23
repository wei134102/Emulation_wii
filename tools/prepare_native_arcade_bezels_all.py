"""Prepare native-widescreen arcade bezels without touching video viewport settings."""
from pathlib import Path
import argparse,csv,hashlib,math,re,shutil
from collections import Counter,defaultdict
from PIL import Image
from prepare_arcade_bezels import center_window
from deploy_arcade_bezel_profiles import ROOT,apply,cfg_patch,cfg_value,PLATFORM_LIB,sha
from prepare_native_arcade_bezels import strip_viewport
source=ROOT/'build/arcade-bezels-auto'
stage=ROOT/'build/arcade-native-bezel-all'
fixed=ROOT/'build/arcade-overlay-stability/package/apps/emulation_wii/cores'
prior=source/'cores-fix/package/apps/emulation_wii/cores'
pkg=stage/'package/apps/emulation_wii/cores'
prefix='sd:/apps/emulation_wii/overlays/arcade_480/automatic/'
pilots={('mame_m92','nbbatman'),('fbneo_pgm','kov')}
def rows():
    return list(csv.DictReader((source/'overlay-map.tsv').open(encoding='utf8',newline=''),delimiter='\t'))
def art(rows):
    dest=stage/'art';dest.mkdir(exist_ok=True)
    groups=defaultdict(list)
    for r in rows:
        if r['source'] in ('game','machine'):groups[r['preset']].append(r)
    results={}
    for preset,rs in groups.items():
        stem=Path(preset).stem;src=source/'art'/(stem+'.png')
        with Image.open(src) as im: im=im.convert('RGBA')
        assert im.size==(640,480)
        l,t,r,b=center_window(im)
        # A 16:9 Wii screen's 4:3 native content occupies 480 centered pixels.
        # Never assume narrow vertical games use a narrower framebuffer:
        # leave 488 transparent pixels even for portrait titles.
        # Wider native content gets more room, not a smaller game viewport.
        widths=[480*int(x['width'])/int(x['height']) for x in rs if int(x['height']) and 480*int(x['width'])/int(x['height'])<=616]
        if not widths: results[preset]=None;continue
        hole=max(488,math.ceil(max(widths,default=480))+8)
        side=max(0,(640-hole)//2)
        if side<8:
            results[preset]=None;continue
        pane=Image.new('RGBA',(640,480))
        pane.paste(im.crop((0,0,l,480)).resize((side,480),Image.Resampling.LANCZOS),(0,0))
        pane.paste(im.crop((r,0,640,480)).resize((side,480),Image.Resampling.LANCZOS),(640-side,0))
        # palette minimizes SD footprint; explicitly verify the game area remains transparent
        indexed=pane.quantize(colors=128,method=Image.Quantize.FASTOCTREE,dither=Image.Dither.NONE)
        target=dest/(stem+'.png');indexed.save(target,optimize=True)
        with Image.open(target) as check:
            alpha=check.convert('RGBA').getchannel('A')
            if alpha.crop((side,0,640-side,480)).getextrema()!=(0,0):
                pane.save(target,optimize=True)
        with Image.open(target) as check:
            alpha=check.convert('RGBA').getchannel('A')
            assert alpha.crop((side,0,640-side,480)).getextrema()==(0,0)
            assert alpha.getextrema()[1]>0
        (dest/preset).write_text(f'overlays = 1\noverlay0_overlay = "{stem}.png"\noverlay0_full_screen = true\noverlay0_descs = 0\n',encoding='ascii',newline='\n')
        results[preset]=side
    with (stage/'native-art.tsv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(['preset','side_pixels']);w.writerows((k,v if v is not None else '') for k,v in sorted(results.items()))
    print('Artwork prepared',sum(v is not None for v in results.values()),'skipped wide',sum(v is None for v in results.values()),'bytes',sum(p.stat().st_size for p in dest.iterdir()),flush=True)
def plan(sd,rs):
    app=sd/'apps/emulation_wii'; assert (sd/'Emulation-Wii-Arcade-Test.txt').is_file()
    results={r['preset']:r['side_pixels'] for r in csv.DictReader((stage/'native-art.tsv').open(encoding='utf8'),delimiter='\t')}
    dest=app/'overlays/arcade_480/automatic'; changes={}; counts=Counter(); enabled=set()
    def add(p,data):
        assert p.resolve().is_relative_to(app.resolve())
        old=p.read_bytes() if p.is_file() else None
        if p in changes:assert changes[p][1]==data
        elif old!=data:changes[p]=(old,data)
    def lib(key):return PLATFORM_LIB.get(key,'MAME 2003-Plus')
    cores={r['core'] for r in rs if r['source'] in ('game','machine')}
    for key in sorted(cores):
        d=app/'cores'/key
        if key in ('mame_m92','fbneo_pgm'):
            assert sha((d/'boot.dol').read_bytes())==sha((fixed/key/'boot.dol').read_bytes())
        else:
            q=pkg/key/'boot.dol'
            if not q.is_file():raise ValueError('Build not complete: '+key)
            assert sha((d/'boot.dol').read_bytes())==sha((prior/key/'boot.dol').read_bytes()),key+' prior mismatch'
            add(d/'boot.dol',q.read_bytes())
        assert cfg_value((d/'retroarch.cfg').read_bytes().replace(b'\r\n',b'\n'),'rgui_config_directory')==f'sd:/apps/emulation_wii/cores/{key}/config'
    for r in rs:
        key,name,preset,kind=(r[x] for x in ('core','shortname','preset','source'))
        if not (sd/'roms'/r['rom']).is_file():continue
        if (key,name) in pilots:counts['pilot retained']+=1;continue
        if kind not in ('game','machine') or not results.get(preset) or not int(r['height']) or 480*int(r['width'])/int(r['height'])>616:counts['skipped no safe native bezel']+=1;continue
        assert re.fullmatch(r'[a-z0-9_]+\.cfg',preset) and re.fullmatch(r'[a-z0-9_]+',name)
        p=app/'cores'/key/'config'/lib(key)/(name+'.cfg')
        raw=p.read_bytes();assert strip_viewport(raw)==raw, f'Custom viewport present, preserving: {p}'
        assert cfg_value(raw.replace(b'\r\n',b'\n'),'input_overlay_enable')=='false',f'Override changed: {p}'
        png=(stage/'art'/preset).with_suffix('.png');q=stage/'art'/preset
        for f in (q,png):
            target=dest/f.name; data=f.read_bytes()
            if f.suffix=='.cfg' and target.is_file() and target.read_bytes().replace(b'\r\n',b'\n')==data.replace(b'\r\n',b'\n'): continue
            add(target,data)
        new=cfg_patch(raw,{'input_overlay_enable':'true','input_overlay':prefix+preset})
        assert strip_viewport(new)==new
        add(p,new);counts[kind]+=1;enabled.add((key,name))
    print('Native profiles:',dict(counts),'files:',len(changes),'cores:',len(cores),flush=True)
    return changes
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('sd',type=Path);a.add_argument('--art-only',action='store_true');a.add_argument('--apply',action='store_true');v=a.parse_args()
    rs=rows()
    if v.art_only:art(rs)
    else:
        changes=plan(v.sd.resolve(),rs)
        if v.apply:apply(v.sd,changes,allocation_unit=32768)