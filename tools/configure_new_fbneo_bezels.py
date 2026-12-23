from pathlib import Path
import csv, re, math, shutil, sys
from collections import Counter
from PIL import Image
root=Path('E:/code/wii/Emulation_wii')
sd=Path('F:/')
app=sd/'apps/emulation_wii'
assert (sd/'Emulation-Wii-Arcade-Test.txt').is_file()
sys.path.insert(0,str(root/'tools'))
from prepare_arcade_bezels import center_window,image_for
from deploy_arcade_bezel_profiles import cfg_patch,cfg_value,apply,sha
stage=root/'build/fbneo-new-bezels'
stage.mkdir(exist_ok=True)
art=stage/'art'; art.mkdir(exist_ok=True)
rows=list(csv.DictReader((root/'build/fbneo-other-import-20261223/new-title-report.tsv').open(encoding='utf8'),delimiter='\t'))
meta={r['rom']:r['driver'] for r in csv.DictReader((root/'build/fbneo-other-import-20261223/manifest.tsv').open(encoding='utf-8-sig'),delimiter='\t') if r['driver']}
base=app/'overlays/arcade_480'
game=Path('G:/overlay/ArcadeBezels')
machine={'other':base/'bezel/Arcade FBNEO (480)/FBN/FBN.png','cave':base/'bezel/Arcade Cave (480)/Cave 1/Cave.png','pgm':base/'bezel/Arcade PGM (480)/PGM/PGM.png','psikyo':base/'bezel/Arcade Psikyo (480)/Psikyo/Psikyo.png'}
assert all(p.is_file() for p in machine.values()),machine
report=[];changes={}
def add(p,data):
    assert p.resolve().is_relative_to(app.resolve())
    old=p.read_bytes() if p.is_file() else None
    if p in changes: assert changes[p][1]==data
    elif old!=data: changes[p]=(old,data)
def create(src,stem,side):
    png=art/(stem+'.png'); cfg=art/(stem+'.cfg')
    im,box=image_for(src); l,t,r,b=box
    pane=Image.new('RGBA',(640,480))
    pane.paste(im.crop((0,0,l,480)).resize((side,480),Image.Resampling.LANCZOS),(0,0))
    pane.paste(im.crop((r,0,640,480)).resize((side,480),Image.Resampling.LANCZOS),(640-side,0))
    pane.quantize(colors=128,method=Image.Quantize.FASTOCTREE,dither=Image.Dither.NONE).save(png,optimize=True)
    with Image.open(png) as check:
        alpha=check.convert('RGBA').getchannel('A')
        if alpha.crop((side,0,640-side,480)).getextrema()!=(0,0):pane.save(png,optimize=True)
    with Image.open(png) as check:
        alpha=check.convert('RGBA').getchannel('A')
        assert alpha.crop((side,0,640-side,480)).getextrema()==(0,0) and alpha.getextrema()[1]>0
    cfg.write_text(f'overlays = 1\noverlay0_overlay = "{stem}.png"\noverlay0_full_screen = true\noverlay0_descs = 0\n',encoding='ascii',newline='\n')
    for p in (png,cfg):add(base/'automatic'/p.name,p.read_bytes())
for row in rows:
    rel=row['path']; f=sd/'roms'/rel
    assert f.is_file(),f
    name=f.stem; g=row['group']; group=rel.split('/')[0]
    subset='other' if group=='fbneo_other' else 'pgm' if group in ('pgm','pgm_batch_test') else 'psikyo'
    key='fbneo_'+(g if subset=='other' else subset)
    lib=f'FinalBurn Neo ({subset} subset)'
    target=app/'cores'/key/'config'/lib/(name+'.cfg')
    raw=target.read_bytes() if target.is_file() else b'# Emulation Wii native game bezel\n'
    # Preserve established configurations, including deliberate disablement for known memory failures.
    if name in ('gunbird2','s1945iii'):
        add(target,cfg_patch(raw,{'input_overlay_enable':'false'}))
        report.append((rel,key,'memory-risk-disabled','','','',''));continue
    driver=meta[f.name]; data=(root.parent/'FBNeo-PGM-Wii/FBNeo/src/burn/drv'/driver).read_text(encoding='utf8',errors='replace')
    m=re.search(r'struct\s+BurnDriver\w*\s+\w+\s*=\s*\{\s*"'+re.escape(name)+r'".*?\n\};',data,re.S)
    assert m,(name,driver)
    dims=re.search(r',\s*(\d+)\s*,\s*(\d+)\s*\n\};',m.group())
    assert dims,(name,m.group()[-150:])
    ax,ay=map(int,dims.groups())
    assert ax>0 and ay>0
    horizontal=ax>=ay
    hole=max(488,math.ceil(360*ax/ay)+8);side=(640-hole)//2
    if side<8:
        report.append((rel,key,'too-wide','','',ax,ay));continue
    # Keep an existing automatic native overlay if present.
    current=cfg_value(raw.replace(b'\r\n',b'\n'),'input_overlay')
    on=cfg_value(raw.replace(b'\r\n',b'\n'),'input_overlay_enable')
    if on=='true' and current and current.startswith('sd:/apps/emulation_wii/overlays/arcade_480/automatic/'):
        q=sd/current.removeprefix('sd:/')
        if q.is_file() and q.with_suffix('.png').is_file():
            report.append((rel,key,'existing',q.name,'',ax,ay));continue
    src=game/(name+'.png');mode='game';stem=f'fbn_native_{name}_{side}'
    try:
        cfg=src.with_suffix('.cfg').read_text(encoding='utf-8-sig')
        assert re.search(r'(?m)^overlay0_descs\s*=\s*0\s*$',cfg)
        assert re.search(r'(?m)^overlay0_overlay\s*=\s*"?'+re.escape(src.name)+r'"?\s*$',cfg)
        create(src,stem,side)
    except (OSError,ValueError,AssertionError):
        mode='machine'
        family=('cave' if g=='cave_toaplan' else subset)
        src=machine[family]
        if family=='cave' and not horizontal:
            src=base/'bezel/Arcade Cave (480)/Cave Extra/Cave-Vertical.png'
        stem=f'fbn_native_machine_{family}_{"h" if horizontal else "v"}_{side}'
        create(src,stem,side)
    values={'input_overlay_enable':'true','input_overlay':'sd:/apps/emulation_wii/overlays/arcade_480/automatic/'+stem+'.cfg','input_overlay_opacity':'1.0','input_overlay_hide_in_menu':'true','input_overlay_hide_when_gamepad_connected':'false','input_overlay_enable_autopreferred':'false','input_overlay_auto_rotate':'false','input_overlay_auto_scale':'false'}
    edited=cfg_patch(raw,values)
    # Every non-overlay byte is preserved; do not alter game video settings.
    def other(b):return [x for x in b.splitlines() if not x.strip().startswith(b'input_overlay')]
    assert other(edited)==other(raw)
    add(target,edited)
    report.append((rel,key,mode,stem+'.cfg',side,ax,ay))
with (stage/'report.tsv').open('w',encoding='utf8',newline='') as f:
    w=csv.writer(f,delimiter='\t');w.writerow(('rom','core','mode','preset','side','aspect_x','aspect_y'));w.writerows(report)
print('Profiles',Counter(r[2] for r in report), 'changed files',len(changes), 'free',shutil.disk_usage(sd).free,flush=True)
if '--apply' in sys.argv:
    # Deploy all six exact relinks along with their matching profiles.
    out=Path.home()/'AppData/Local/Temp/ew-fbneo-other/out-bezel'
    release=root.parent/'FBNeo-PGM-Wii/release/other-wii/zh-menu-bezel'
    for g in ('konami','sega','cave_toaplan','taito_dataeast','classic','other90s'):
        key='fbneo_'+g
        old=root.parent/'FBNeo-PGM-Wii/release/other-wii/zh-menu'/key/'boot.dol'
        live=app/'cores'/key/'boot.dol'
        assert live.read_bytes()==old.read_bytes(),key
        b=(out/key/'boot.dol').read_bytes()
        assert b'Could not allocate two' in b and b'EWRETURN=' in b and len(b)<=16*1024*1024
        dst=release/key;dst.mkdir(parents=True,exist_ok=True);(dst/'boot.dol').write_bytes(b)
        add(live,b)
    apply(sd,changes,allocation_unit=32768)



