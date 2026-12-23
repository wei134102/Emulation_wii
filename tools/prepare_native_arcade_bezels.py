'''Native arcade bezel pilot. Preserve default game viewport.'''
import argparse,csv,re
from pathlib import Path
from PIL import Image
from prepare_arcade_bezels import center_window
from deploy_arcade_bezel_profiles import apply,cfg_patch,sha,ROOT
old_manifest=ROOT/'build/arcade-auto-overlay-backup-20261222-201740/manifest.tsv'
art=ROOT/'build/arcade-bezels-auto/art'
stage=ROOT/'build/arcade-native-bezel-pilot'
fixed=ROOT/'build/arcade-overlay-stability/package/apps/emulation_wii/cores'
pilots={
'mame_m92':('MAME 2003-Plus','nbbatman','game_nbbatman','29192d1e9126ff04d8c41d4cfd31a2b159bbe30b1b68735581eef2353e385e5d','a5eb845a6792512c0d11484a596fe5e6a190b8ae917eebf78bcf9dced285d331'),
'fbneo_pgm':('FinalBurn Neo (pgm subset)','kov','machine_pgm_h','1045bb28c0d2d15ca7a64c31966728fa69e44425d537e06e7abdfc324fae31b9','6667cd9e6b2f16edae7e037bda9a0b3c15eb5129fec7b5280c91a3173f91fc50')}
keys={b'aspect_ratio_index',b'custom_viewport_x',b'custom_viewport_y',b'custom_viewport_width',b'custom_viewport_height',b'video_viewport_bias_x',b'video_viewport_bias_y',b'video_force_aspect',b'video_scale_integer'}
def strip_viewport(raw):
    return b''.join(i for i in raw.splitlines(keepends=True) if i.split(b'=',1)[0].strip() not in keys)
def native_art(src,dst):
    with Image.open(src) as image: im=image.convert('RGBA')
    assert im.size==(640,480)
    l,t,r,b=center_window(im)
    # shortcut: 16:9 Wii, 4:3 horizontal game only; do not use on a 4:3 TV.
    # Keep 480px game region plus 4px filtering margin at both edges.
    out=Image.new('RGBA',(640,480))
    out.paste(im.crop((0,0,l,480)).resize((76,480),Image.Resampling.LANCZOS),(0,0))
    out.paste(im.crop((r,0,640,480)).resize((76,480),Image.Resampling.LANCZOS),(564,0))
    out.save(dst,optimize=True)
    with Image.open(dst) as check:
        assert check.getchannel('A').crop((76,0,564,480)).getextrema()==(0,0)
        assert check.getchannel('A').getextrema()[1]>0
def build(sd):
    app=sd/'apps/emulation_wii'; assert (sd/'Emulation-Wii-Arcade-Test.txt').is_file()
    stage.mkdir(parents=True,exist_ok=True)
    plan={}
    def add(p,data):
        assert p.resolve().is_relative_to(app.resolve())
        old=p.read_bytes() if p.is_file() else None
        if old!=data:plan[p]=(old,data)
    count=0
    for row in csv.DictReader(old_manifest.open(encoding='utf8',newline=''),delimiter='\t'):
        rel=row['relative_path']
        if not re.fullmatch(r'apps/emulation_wii/cores/[^/]+/config/[^/]+/[^/]+\.cfg',rel):continue
        assert not row['old_sha256']
        p=sd/rel;raw=p.read_bytes()
        if '/mame_m92/' in rel and p.name=='nbbatman.cfg':
            assert sha(raw)=='7fbed37a862fcd8853ae5534e584ec06f5eb3ae7471f536afe928fd85f8238f6'
        else:
            assert sha(raw)==row['new_sha256'],f'Changed override: {p}'
        add(p,cfg_patch(strip_viewport(raw),{'input_overlay_enable':'false'}));count+=1
    assert count==1683
    for key,(lib,short,stem,orig,new) in pilots.items():
        d=app/'cores'/key
        assert sha((d/'boot.dol').read_bytes())==orig
        candidate=(fixed/key/'boot.dol').read_bytes();assert sha(candidate)==new
        add(d/'boot.dol',candidate)
        name=stem+'_native16x9';png=stage/(name+'.png')
        native_art(art/(stem+'.png'),png)
        dest=app/'overlays/arcade_480/automatic'
        add(dest/png.name,png.read_bytes())
        add(dest/(name+'.cfg'),f'overlays = 1\noverlay0_overlay = "{name}.png"\noverlay0_full_screen = true\noverlay0_descs = 0\n'.encode())
        cfg=d/'config'/lib/(short+'.cfg')
        raw=cfg_patch(strip_viewport(cfg.read_bytes()),{'input_overlay_enable':'true','input_overlay':f'sd:/apps/emulation_wii/overlays/arcade_480/automatic/{name}.cfg','input_overlay_opacity':'1.0','input_overlay_hide_in_menu':'true','input_overlay_hide_when_gamepad_connected':'false','input_overlay_enable_autopreferred':'false','input_overlay_auto_rotate':'false','input_overlay_auto_scale':'false'})
        add(cfg,raw)
    assert all(strip_viewport(new)==new for p,(old,new) in plan.items() if p.suffix=='.cfg' and '/config/' in p.as_posix())
    print('Profiles restored:',count,'pilots:',len(pilots),'files:',len(plan),flush=True)
    return plan
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('sd',type=Path);ap.add_argument('--apply',action='store_true')
    a=ap.parse_args();plan=build(a.sd.resolve())
    if a.apply:apply(a.sd,plan)
