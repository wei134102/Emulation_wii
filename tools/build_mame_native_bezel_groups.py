'''Re-link the original verified MAME split groups with localized UI objects.
Refuse any group whose English baseline cannot be reproduced byte for byte.
No ROM data, emulation driver edits, or card writes.
'''
from pathlib import Path
import argparse, csv, hashlib, os, re, shutil, subprocess

root=Path(__file__).resolve().parents[1]
mame=root.parent/'mame2003-plus-libretro/build/plus203-split'
retro=mame/'retroarch'
work=mame/'src-tree'
old=root/'build/sd-layout/arcade-return/mame-groups'
zh=root/'build/arcade-zh-menu'
dest=zh/'relink/mame-groups'
private=dest/'private'
sdk=(root.parent/'devkitPro').as_posix()
env=dict(os.environ,DEVKITPRO=sdk,DEVKITPPC=sdk+'/devkitPPC',PATH=sdk+'/devkitPPC/bin;C:/devkitPro/msys2/usr/bin;'+os.environ['PATH'])
make='C:/devkitPro/msys2/usr/bin/make.exe'
ar=sdk+'/devkitPPC/bin/powerpc-eabi-ar.exe'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
affected=['configuration.o','msg_hash.o','runloop.o','gfx/font_driver.o','input/input_driver.o','menu/menu_driver.o','menu/menu_setting.o','menu/drivers/rgui.o','gfx/drivers_font_renderer/bitmapfont_10x10.o']

def command_for(cwd, args, compiler):
    text=subprocess.check_output([make,*args],cwd=cwd,env=env,stderr=subprocess.STDOUT,text=True)
    return next(l for l in text.splitlines() if compiler in l).split()

def relocate_includes(cmd, anchor):
    return [('-I'+(anchor/a[2:]).resolve().as_posix()) if a.startswith('-I') and not Path(a[2:]).is_absolute() else a.replace('\\"','"') for a in cmd]

def run(cmd,cwd,log):
    with log.open('ab') as f:subprocess.run(cmd,cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--group',action='append',help='Limit build to specified slug')
    p.add_argument('--baseline-only',action='store_true')
    p.add_argument('--gx-object',type=Path,help='Verified replacement GX display object')
    p.add_argument('--overlay-output',type=Path,help='Separate overlay candidate directory')
    args=p.parse_args()
    global private,dest
    if args.gx_object:
        assert args.gx_object.is_file() and args.overlay_output is not None
        assert (retro/'gfx/drivers/gx_gfx.o').read_bytes()==(zh/'RetroArch-Wii/gfx/drivers/gx_gfx.o').read_bytes()
        dest=args.overlay_output/'mame-groups'
        private=dest/'private'
    if args.group:
        private=dest/('private-'+args.group[0])
    # Reuse localized M92 objects only if their original objects are identical.
    m92=root.parent/'mame2003-plus-libretro/build/m92-retroarch'
    localized=zh/'relink/mame_m92/localized'
    if not args.baseline_only:
        assert all((retro/o).read_bytes()==(m92/o).read_bytes() and (localized/o).is_file() for o in affected)
    dest.mkdir(parents=True,exist_ok=True)
    private.mkdir(exist_ok=True)
    gxdir=private/'frontend/drivers'
    gxdir.mkdir(parents=True,exist_ok=True)
    gx=gxdir/'platform_gx.c'
    shutil.copyfile(retro/'frontend/drivers/platform_gx.c',gx)
    # Prior ordinary Wii exit handler (same source as previously shipped).
    scope={'__file__':str(root/'tools/build_arcade_return_variants.py')}
    prefix=(root/'tools/build_arcade_return_variants.py').read_text().split("if sys.argv[1]=='mame':",1)[0]
    exec(compile(prefix,scope['__file__'],'exec'),scope)
    scope['patch'](private)
    driver_cmd=command_for(work,['-n','-B','platform=wii','INCLUDE_DRV=all','EXE_EXT=.exe','DEPFILES=','GIT_VERSION=d4b36973','driver.o'],'powerpc-eabi-gcc.exe ')
    driver_cmd=relocate_includes(driver_cmd,work)
    rows=list(csv.DictReader((old/'mame-groups.tsv').open(encoding='utf8'),delimiter='\t'))
    assert len(rows)==17
    archive=private/'libretro_wii.a'
    for row in rows:
        key=row['dol'].split('/')[-2]
        if args.group and key not in args.group:continue
        group=dest/key; group.mkdir(exist_ok=True)
        log=group/'build.log'
        try:
            original=old/'cores'/key/'boot.dol'
            original_hash=sha(original)
            assert original_hash==row['sha256']
            names=(old/'cores'/key/'drivers.txt').read_text(encoding='ascii').splitlines()
            assert len(names)==int(row['drivers']) and len(set(names))==len(names) and all(re.fullmatch(r'[a-zA-Z0-9_]+',n) for n in names)
            source=('#include "driver.h"\nstruct GameDriver driver_0={__FILE__,0,"",0,0,0,0,0,0,0,0,NOT_A_DRIVER};\n'
              +"\n".join(f"extern struct GameDriver driver_{n};" for n in names)
              +"\n\nconst struct GameDriver *drivers[]={\n"
              +"\n".join(f" &driver_{n}," for n in names)
              +"\n 0};\nconst int total_drivers=sizeof(drivers)/sizeof(drivers[0]);\nconst struct GameDriver *test_drivers[]={0};\n")
            (private/'driver.c').write_text(source,encoding='ascii',newline='\n')
            run(driver_cmd,private,log)
            shutil.copyfile(work/'full-wii.a',archive)
            run([ar,'rcs',str(archive),str(private/'driver.o')],private,log)
            canonical='sd:/apps/emulation_wii/cores/'+key
            (gxdir/'wii_plus_app_path.inc').write_text(f'"{canonical}"\n',encoding='ascii')
            target='ew_return_'+key
            gx_cmd=command_for(retro,['-f','Makefile.wii','-n','-B','EXTERNAL_LIBOGC=1','GX_PTHREAD_LEGACY=1','EXE_EXT=.exe','ELF2DOL=C:/devkitPro/tools/bin/elf2dol.exe',f'TARGET_NAME={target}','frontend/drivers/platform_gx.o'],'powerpc-eabi-gcc.exe ')
            gx_cmd=relocate_includes(gx_cmd,retro)
            gx_cmd[1:1]=['-iquote',str(retro/'frontend/drivers')]
            run(gx_cmd,private,log)
            original_cmd=next(l for l in reversed((old/(key+'.log')).read_text(encoding='utf8',errors='replace').splitlines()) if 'powerpc-eabi-g++.exe -o' in l).split()
            def link(name,translated,overlay=False):
                elf=group/(name+'.elf');dol=group/(name+'.dol')
                cmd=[]
                for x in original_cmd:
                    o=x.removeprefix('./')
                    if x.startswith('-o') and x.endswith('.elf'):x='-o'+elf.as_posix()
                    elif x.startswith('-Wl,-Map,'):
                        a=x.split(',');a[2]=(group/(name+'.map')).as_posix();x=','.join(a)
                    elif x=='-lretro_wii':x=archive.as_posix()
                    elif o=='frontend/drivers/platform_gx.o':x=(gxdir/'platform_gx.o').as_posix()
                    elif overlay and o=='gfx/drivers/gx_gfx.o':x=args.gx_object.resolve().as_posix()
                    elif overlay and o in ('tasks/task_overlay.o','libretro-common/formats/image_texture.o'):
                        assert (retro/o).read_bytes()==(m92/o).read_bytes()
                        x=(args.gx_object.parents[2]/o).resolve().as_posix()
                    elif translated and o in affected:x=(localized/o).as_posix()
                    cmd.append(x)
                run(cmd,retro,log)
                run(['C:/devkitPro/tools/bin/elf2dol.exe',str(elf),str(dol)],retro,log)
                return dol
            if args.gx_object:
                prior=zh/'package/apps/emulation_wii/cores'/key/'boot.dol'
                assert sha(zh/'relink/mame-groups'/key/'baseline.dol')==original_hash
                current=link('zh-baseline',True)
                assert sha(current)==sha(prior),'Chinese baseline mismatch'
                new=link('boot',True,True)
            else:
                original_rebuilt=link('baseline',False)
                assert sha(original_rebuilt)==original_hash,'baseline not byte identical'
                if args.baseline_only:
                    print(key,'baseline byte-identical',flush=True)
                    continue
                new=link('boot',True)
            data=new.read_bytes()
            assert b'EWRETURN=' in data and (canonical+'\0').encode() in data and bytes.fromhex('e58aa0e8bdbde6b8b8e6888f') in data
            pkg=(args.overlay_output if args.gx_object else zh)/'package/apps/emulation_wii/cores'/key
            font=pkg/'assets/rgui/font';font.mkdir(parents=True,exist_ok=True)
            for f in (zh/'fonts').iterdir():
                if f.is_file():shutil.copyfile(f,font/f.name)
            shutil.copyfile(new,pkg/'boot.dol')
            shutil.copyfile(old/'cores'/key/'drivers.txt',pkg/'drivers.txt')
            assert (pkg/'drivers.txt').read_bytes()==(old/'cores'/key/'drivers.txt').read_bytes()
            print(key,len(names),'baseline exact; localized',sha(new),flush=True)
        except Exception as e:
            print(key,'BLOCKED:',e,flush=True)
if __name__=='__main__':main()
