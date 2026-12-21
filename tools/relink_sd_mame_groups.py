"""Relink the exact 17 verified split-core manifests for Emulation Wii."""
from pathlib import Path
import csv, hashlib, os, re, shutil, subprocess

front=Path(__file__).resolve().parents[1]
root=front.parent/"mame2003-plus-libretro"
build=root/"build/plus203-split"
old=build/"sd-ready"
work=build/"src-tree"
retro=build/"retroarch"
out=front/"build/sd-layout/mame-groups"
out.mkdir(parents=True,exist_ok=True)
sdk=(front.parent/"devkitPro").as_posix()
env=dict(os.environ,DEVKITPRO=sdk,DEVKITPPC=sdk+"/devkitPPC")
env["PATH"]="C:/devkitPro/msys2/usr/bin;"+env["PATH"]
make="C:/devkitPro/msys2/usr/bin/make.exe"
ar=sdk+"/devkitPPC/bin/powerpc-eabi-ar.exe"
nm=sdk+"/devkitPPC/bin/powerpc-eabi-nm.exe"
args=[make,"-f","Makefile.wii","-j6","EXTERNAL_LIBOGC=1","GX_PTHREAD_LEGACY=1","EXE_EXT=.exe","ELF2DOL=C:/devkitPro/tools/bin/elf2dol.exe"]
archive=retro/"libretro_wii.a"
inc=retro/"frontend/drivers/wii_plus_app_path.inc"
src=work/"driver.c"
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def run(cmd,cwd,log):
    with log.open("ab") as f:
        subprocess.run(cmd,cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
def config(cfg,key,value):
    line=f'{key} = "{value}"'
    cfg,n=re.subn(rf'(?m)^{re.escape(key)}\s*=.*$',lambda m:line,cfg)
    return cfg if n else cfg.rstrip()+"\n"+line+"\n"

rows=list(csv.DictReader((old/"verified.tsv").open(encoding="utf8"),delimiter="\t"))
assert len(rows)==17 and len({r["app"] for r in rows})==17
backup={p:p.read_bytes() for p in (archive,inc,src)}
shutil.copyfile(work/"full-wii.a",archive)
try:
    with (out/"mame-groups.tsv").open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f,delimiter="\t")
        w.writerow(("group","dol","rom_folder","sample","drivers","dol_bytes","sha256"))
        for r in rows:
            group,app=r["group"],r["app"]
            slug="mame_"+group.lower().replace("-","_")
            package=old/"apps"/app
            assert digest(package/"boot.dol")==r["sha256"],group
            names=(package/"drivers.txt").read_text(encoding="ascii").splitlines()
            assert len(names)==int(r["registered_drivers"]) and len(set(names))==len(names)
            assert all(re.fullmatch(r"[a-zA-Z0-9_]+",n) for n in names)
            assert Path(r["sample_rom"]).stem in names
            src.write_text('#include "driver.h"\nstruct GameDriver driver_0={__FILE__,0,"",0,0,0,0,0,0,0,0,NOT_A_DRIVER};\n'
                +"\n".join(f"extern struct GameDriver driver_{n};" for n in names)
                +"\nconst struct GameDriver *drivers[]={\n"+"\n".join(f" &driver_{n}," for n in names)
                +"\n 0};\nconst int total_drivers=sizeof(drivers)/sizeof(drivers[0]);\nconst struct GameDriver *test_drivers[]={0};\n",
                encoding="ascii",newline="\n")
            logfile=out/(slug+".log")
            run([make,"-B","platform=wii","INCLUDE_DRV=all","EXE_EXT=.exe","DEPFILES=","GIT_VERSION=d4b36973","driver.o"],work,logfile)
            run([ar,"rcs",str(archive),str(work/"driver.o")],work,logfile)
            base=f"sd:/apps/emulation_wii/cores/{slug}"
            inc.write_text(f'"{base}"\n',encoding="ascii")
            target="ew_layout_"+slug
            run([*args,"-W","frontend/drivers/platform_gx.c",f"TARGET_NAME={target}",f"{target}_wii.dol"],retro,logfile)
            el=retro/f"{target}_wii.elf"
            assert not subprocess.check_output([nm,"-u",str(el)],env=env).strip()
            d=out/"cores"/slug
            d.mkdir(parents=True,exist_ok=True)
            for name in ("logs","saves","states","system","playlists","config","remaps"): (d/name).mkdir(exist_ok=True)
            dol=retro/f"{target}_wii.dol"
            data=dol.read_bytes()
            assert (base+"\0").encode() in data and (f"sd:/apps/{app}\0").encode() not in data
            assert len(data)<=12*1024*1024,group
            shutil.copyfile(dol,d/"boot.dol")
            shutil.copyfile(package/"drivers.txt",d/"drivers.txt")
            shutil.copyfile(package/"m92.opt",d/"m92.opt")
            cfg=(package/"retroarch.cfg").read_text().replace(f"sd:/apps/{app}",base)
            cfg=config(cfg,"rgui_config_directory",base+"/config")
            cfg=config(cfg,"input_remapping_directory",base+"/remaps")
            (d/"retroarch.cfg").write_text(cfg,encoding="ascii",newline="\n")
            w.writerow((group,base+"/boot.dol","sd:/roms/mame2003plus/"+r["rom_folder"],
                       r["sample_rom"],len(names),len(data),digest(d/"boot.dol"))); f.flush()
            print(group,len(names),len(data),flush=True)
finally:
    for p,data in backup.items(): p.write_bytes(data)

