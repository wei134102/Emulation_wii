'''Prepare or apply per-game Wii overlay overrides; always preserve launch and save settings.
Use --apply only after validating the correct removable SD volume and the candidate cores.
'''
import argparse,csv,hashlib,datetime,os,re,shutil
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
PLATFORM_LIB={'fbneo_pgm':'FinalBurn Neo (pgm subset)','fbneo_psikyo':'FinalBurn Neo (psikyo subset)',
 'fbneo_neogeo':'FinalBurn Neo (neogeo subset)','fbneo_cps12':'FinalBurn Neo (cps12 subset)',
 'fbneo_cps3':'FinalBurn Neo (cps3 subset)'}
PREFIX='sd:/apps/emulation_wii/overlays/arcade_480/automatic'
sha=lambda b:hashlib.sha256(b).hexdigest()

def cfg_value(raw,key):
    m=re.findall(rb'(?m)^[ \t]*'+key.encode()+rb'[ \t]*=[ \t]*"?([^"\r\n]+)"?[ \t]*$',raw)
    if len(m)>1:raise ValueError('duplicate setting '+key)
    return m[0].decode('utf8').strip() if m else None

def cfg_patch(raw,values):
    for key,val in values.items():
        expr=re.compile(rb'(?m)^([ \t]*'+key.encode()+rb'[ \t]*=[ \t]*)[^\r\n]*')
        edited,n=expr.subn(lambda m:m.group(1)+b'"'+str(val).encode()+b'"',raw)
        if n>1:raise ValueError('duplicate setting: '+key)
        if n:raw=edited
        else:
            nl=b'\r\n' if b'\r\n' in raw else b'\n'
            raw+=(b'' if not raw or raw.endswith(b'\n') else nl)+key.encode()+b' = "'+str(val).encode()+b'"'+nl
    return raw

def build_plan(sd,stage):
    sd=sd.resolve();app=sd/'apps/emulation_wii';cores=app/'cores'
    if not (sd/'Emulation-Wii-Arcade-Test.txt').is_file():raise ValueError('Expected SD marker missing')
    plan={}
    def add(p,data):
        if not p.resolve().is_relative_to(app.resolve()):raise ValueError('Path outside selected app')
        old=p.read_bytes() if p.is_file() else None
        if p in plan:
            assert plan[p][1]==data
        elif old!=data:plan[p]=(old,data)
    zh=ROOT/'build/arcade-zh-menu/package'
    manifest=list(csv.DictReader((zh/'manifest.tsv').open(encoding='utf8'),delimiter='\t'))
    assert len(manifest)==23
    bykey={v['core']:v for v in manifest}
    fixed=stage/'cores-fix/package/apps/emulation_wii/cores'
    configs={}
    for key,rec in bykey.items():
        d=cores/key
        old=(d/'boot.dol').read_bytes()
        if sha(old)!=rec['candidate_sha256']:raise ValueError(key+' existing Chinese DOL differs')
        candidate=(fixed/key/'boot.dol').read_bytes()
        assert candidate!=old
        if b'EWRETURN=' in old:assert b'EWRETURN=' in candidate
        # Fix only the display module; keep all existing configuration values.
        add(d/'boot.dol',candidate)
        raw=(d/'retroarch.cfg').read_bytes()
        config_dir=cfg_value(raw,'rgui_config_directory')
        if not config_dir:
            # CPS defaults were shared; separate only if no existing shared
            # library-specific config, keeping previous saves/remaps untouched.
            lib=PLATFORM_LIB.get(key,'MAME 2003-Plus')
            legacy=sd/'retroarch/config'/lib
            if legacy.is_dir() and any(legacy.iterdir()):raise ValueError(key+' existing shared config; review')
            config_dir=f'sd:/apps/emulation_wii/cores/{key}/config'
            add(d/'retroarch.cfg',cfg_patch(raw,{'rgui_config_directory':config_dir}))
        expected=f'sd:/apps/emulation_wii/cores/{key}/config'
        if config_dir!=expected:raise ValueError(key+' nonstandard config directory')
        if cfg_value(raw,'auto_overrides_enable')=='false':raise ValueError(key+' auto overrides disabled')
        configs[key]=d/'config'/PLATFORM_LIB.get(key,'MAME 2003-Plus')
    rows=list(csv.DictReader((stage/'overlay-map.tsv').open(encoding='utf8'),delimiter='\t'))
    checked=set();count={}
    for row in rows:
        key=row['core'];name=row['shortname'];preset=row['preset'];mode=row['source']
        if key not in configs or not re.fullmatch('[a-z0-9_]+',name):raise ValueError('invalid route metadata')
        if not re.fullmatch('[a-z0-9_]+\\.cfg',preset):raise ValueError('invalid preset name')
        if not (sd/'roms'/row['rom']).is_file():continue
        if mode=='scanlines':continue
        assert mode in ('game','machine')
        cfg=stage/'art'/preset
        png=cfg.with_suffix('.png')
        x,y,w,h=map(lambda k:int(row[k]),('x','y','width','height'))
        assert 0<=x<640 and 0<=y<480 and 0<w<=640-x and 0<h<=480-y
        test=(preset,x,y,w,h)
        if test not in checked:
            with Image.open(png) as im:
                assert im.size==(640,480) and im.convert('RGBA').getchannel('A').crop((x,y,x+w,y+h)).getextrema()[1]<=8
            checked.add(test)
        for f in (cfg,png):
            add(app/'overlays/arcade_480/automatic'/f.name,f.read_bytes())
        target=configs[key]/(name+'.cfg')
        raw=target.read_bytes() if target.is_file() else b'# Emulation Wii automatic game bezel\n'
        values={'input_overlay_enable':'true','input_overlay':PREFIX+'/'+preset,
                'input_overlay_opacity':'1.0','input_overlay_hide_in_menu':'true',
                'input_overlay_hide_when_gamepad_connected':'false','input_overlay_enable_autopreferred':'false',
                'input_overlay_auto_rotate':'false','input_overlay_auto_scale':'false',
                'aspect_ratio_index':'23','custom_viewport_x':x,'custom_viewport_y':y,'custom_viewport_width':w,'custom_viewport_height':h,
                'video_viewport_bias_x':'0.0','video_viewport_bias_y':'0.0','video_force_aspect':'true','video_scale_integer':'false'}
        add(target,cfg_patch(raw,values))
        count[mode]=count.get(mode,0)+1
    return plan,count

def apply(sd,plan,allocation_unit=None):
    sd=sd.resolve()
    # FAT allocation rounding plus one temporary DOL.
    if allocation_unit:
        blocks=lambda data: (len(data)+allocation_unit-1)//allocation_unit
        growth=sum(max(0,blocks(new)-blocks(old or b''))*allocation_unit for old,new in plan.values())
    else:
        growth=sum(max(0,len(new)-len(old or b''))+32768 for old,new in plan.values())
    assert shutil.disk_usage(sd).free>growth+max(len(new) for old,new in plan.values())+8*1024*1024
    backup=ROOT/'build'/('arcade-auto-overlay-backup-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
    assert not backup.exists()
    assert shutil.disk_usage(ROOT).free>sum(len(old or b'') for old,new in plan.values())+16*1024*1024
    rows=[]
    for f,(old,new) in plan.items():
        rel=f.relative_to(sd)
        if old is not None:
            p=backup/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(old)
            assert p.read_bytes()==old
        rows.append((rel.as_posix(),sha(old) if old is not None else '',sha(new)))
    backup.mkdir(exist_ok=True)
    with (backup/'manifest.tsv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(['relative_path','old_sha256','new_sha256']);w.writerows(rows)
    def write(p,data):
        p.parent.mkdir(parents=True,exist_ok=True)
        tmp=p.with_name(p.name+'.auto-bezel.tmp');assert not tmp.exists()
        with tmp.open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,p);assert p.read_bytes()==data
    changed=[]
    try:
        for p,(old,new) in plan.items():
            assert (p.read_bytes() if p.is_file() else None)==old
            write(p,new);changed.append((p,old,new))
            if len(changed)%250==0:print("Verified files",len(changed),"/",len(plan),flush=True)
        assert all(p.read_bytes()==new for p,(old,new) in plan.items())
    except BaseException:
        for p,old,new in reversed(changed):
            if p.is_file() and p.read_bytes()==new:
                if old is None:p.unlink()
                else:write(p,old)
        raise
    (backup/'SUCCESS.txt').write_text('Verified automatic bezel deployment\n',encoding='ascii')
    print('backup',backup,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('sd',type=Path);p.add_argument('--apply',action='store_true')
    a=p.parse_args()
    plan,count=build_plan(a.sd,ROOT/'build/arcade-bezels-auto')
    print('profiles',count,'files',len(plan),flush=True)
    if a.apply:apply(a.sd,plan)
