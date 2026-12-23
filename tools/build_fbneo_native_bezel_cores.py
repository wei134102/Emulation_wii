from pathlib import Path
import os,subprocess,hashlib,shutil
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1]; FB=ROOT.parent/'FBNeo-PGM-Wii'
old=ROOT/'build/arcade-bezels-auto/cores-fix'; out=ROOT/'build/arcade-native-bezel-all'; stable=ROOT/'build/arcade-overlay-stability/obj'
m92=ROOT.parent/'mame2003-plus-libretro/build/m92-retroarch'
sdk=(ROOT.parent/'devkitPro').as_posix()
env=dict(os.environ,DEVKITPRO=sdk,DEVKITPPC=sdk+'/devkitPPC',PATH=sdk+'/devkitPPC/bin;C:/devkitPro/msys2/usr/bin;'+os.environ['PATH'])
make='C:/devkitPro/msys2/usr/bin/make.exe'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(key,folder,target):
    tree=FB/'build'/folder/'RetroArch-Wii'; dest=out/key;dest.mkdir(exist_ok=True)
    replacements={p.relative_to(stable).as_posix():p for p in stable.rglob('*.o')}
    assert all((tree/o).read_bytes()==(m92/o).read_bytes() for o in replacements)
    # Map records the exact localized object paths used in the previous verified link.
    loads=[l[5:].strip() for l in (old/key/'boot.map').read_text(errors='replace').splitlines() if l.startswith('LOAD ')]
    loc={}
    for s in loads:
        if '/arcade-zh-menu/' in s and s.endswith('.o'):
            rel=s.split('/localized/',1)[-1] if '/localized/' in s else s.split('/RetroArch-Wii/',1)[-1]
            loc[rel]=Path(s)
        if '/pilot/gx_gfx.o' in s:loc['gfx/drivers/gx_gfx.o']=Path(s)
    assert 'gfx/drivers/gx_gfx.o' in loc and 'menu/drivers/rgui.o' in loc,loc
    opts=['-f','Makefile.wii','-n','-B','EXTERNAL_LIBOGC=1','GX_PTHREAD_LEGACY=1','EXE_EXT=.exe','ELF2DOL=C:/devkitPro/tools/bin/elf2dol.exe','TARGET_NAME='+target,'HAVE_NETWORKING=0','HAVE_CHEEVOS=0',target+'_wii.dol']
    lines=subprocess.check_output([make,*opts],cwd=tree,env=env,stderr=subprocess.STDOUT,text=True).splitlines()
    cmd=next(l for l in lines if 'powerpc-eabi-g++.exe -o' in l).split()
    def link(name, replacements):
        args=[]
        for x in cmd:
            o=x.removeprefix('./')
            if x.startswith('-o') and x.endswith('.elf'):x='-o'+(dest/(name+'.elf')).as_posix()
            elif x.startswith('-Wl,-Map,'):
                a=x.split(',');a[2]=(dest/(name+'.map')).as_posix();x=','.join(a)
            elif o in replacements:x=replacements[o].as_posix()
            args.append(x)
        with (dest/(name+'.log')).open('wb') as log:
            subprocess.run(args,cwd=tree,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
            subprocess.run(['C:/devkitPro/tools/bin/elf2dol.exe',str(dest/(name+'.elf')),str(dest/(name+'.dol'))],cwd=tree,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
        return dest/(name+'.dol')
    baseline=link('baseline',loc)
    assert sha(baseline)==sha(old/key/'boot.dol'),(key,sha(baseline),sha(old/key/'boot.dol'))
    new=link('boot',{**loc,**replacements})
    assert b'EWRETURN=' in new.read_bytes()
    pkg=out/'package/apps/emulation_wii/cores'/key;pkg.mkdir(parents=True,exist_ok=True);shutil.copyfile(new,pkg/'boot.dol')
    print(key,'baseline exact; stable patch',sha(new),flush=True)
cases=[('fbneo_psikyo','psikyo-baseline','ew_layout_fbneo_psikyo'),('fbneo_cps12','cps12-wii','ew_fbneo_cps12'),('fbneo_cps3','cps3-wii','ew_fbneo_cps3'),('fbneo_neogeo','neogeo-card','ew_card_neogeo')]
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(run,*case) for case in cases]
        for f in futures:
            try:f.result()
            except Exception as e: print('BLOCKED:',repr(e),flush=True)