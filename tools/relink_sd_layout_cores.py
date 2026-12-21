"""Re-link the existing Wii core archives with their packaged startup paths."""
from pathlib import Path
import hashlib, os, shutil, subprocess

root=Path(__file__).resolve().parents[1]
out=root/"build/sd-layout/cores"
out.mkdir(parents=True,exist_ok=True)
fb=root.parent/"FBNeo-PGM-Wii"
cases=[
 ("mame_m92",root.parent/"mame2003-plus-libretro/build/m92-retroarch","ew_mame2003plus_m92",()),
 ("fbneo_psikyo",fb/"build/psikyo-baseline/RetroArch-Wii","ew_fbneo_psikyo",()),
 ("fbneo_pgm",fb/"RetroArch-Wii","ew_fbneo_pgm_multi_batch",("pgm-multi-batch-app.patch",)),
]
env=dict(os.environ,DEVKITPRO=(root.parent/"devkitPro").as_posix(),
         DEVKITPPC=(root.parent/"devkitPro/devkitPPC").as_posix())
make=Path("C:/devkitPro/msys2/usr/bin/make.exe")
for key,tree,old,patches in cases:
    target="ew_layout_"+key
    old_path="sd:/apps/"+old
    new_path="sd:/apps/emulation_wii/cores/"+key
    gx=tree/"frontend/drivers/platform_gx.c"
    menu=tree/"menu/cbs/menu_cbs_ok.c"
    mk=tree/"Makefile.wii"
    orig={p:p.read_bytes() for p in (gx, menu, mk)}
    source={p:b.decode("utf-8").replace("\r\n","\n") for p,b in orig.items()}
    if patches:
        assert 'chdir("sd:/apps/ew_fbneo_pgm_multi_batch")' not in source[gx]
        source[gx]=source[gx].replace("#if defined(EW_PGM_SPRITE_PERF_APP)",f'#if defined(EW_PGM_MULTI_BATCH_APP)\n   chdir("{old_path}");\n#elif defined(EW_PGM_SPRITE_PERF_APP)',1)
        source[mk]+="\nifeq ($(TARGET_NAME),"+old+")\nfrontend/drivers/platform_gx.o: CFLAGS += -DEW_PGM_MULTI_BATCH_APP\nendif\n"
        anchor='   if (name && string_is_equal(name + 1, "pgm-sprite.opt"))'
        assert source[menu].count(anchor)==1
        source[menu]=source[menu].replace(anchor,f'   if (name && string_is_equal(name + 1, "pgm-batch.opt"))\n      return "{old_path}/boot.dol";\n'+anchor)
    assert source[gx].count(old_path)==1, (key,old_path)
    for p in (gx,menu):
        source[p]=source[p].replace(old_path,new_path)
    guard="ifeq ($(TARGET_NAME),"+old+")"
    assert key=="mame_m92" or guard in source[mk], key
    source[mk]=source[mk].replace(guard,"ifeq ($(TARGET_NAME),"+target+")")
    try:
        for p,s in source.items():
            if s != orig[p].decode("utf-8").replace("\r\n","\n"):
                p.write_text(s,encoding="utf-8",newline="\n")
        opts=["HAVE_NETWORKING=0","HAVE_CHEEVOS=0"] if key!="mame_m92" else []
        cmd=[str(make),"-f","Makefile.wii","-W","frontend/drivers/platform_gx.c","-W","menu/cbs/menu_cbs_ok.c","EXTERNAL_LIBOGC=1","GX_PTHREAD_LEGACY=1","EXE_EXT=.exe","ELF2DOL=C:/devkitPro/tools/bin/elf2dol.exe",f"TARGET_NAME={target}",*opts,f"{target}_wii.dol"]
        with (out/(key+".log")).open("wb") as log:
            log.write(("Archive SHA256 "+hashlib.sha256((tree/"libretro_wii.a").read_bytes()).hexdigest()+"\n").encode()); log.flush()
            subprocess.run(cmd,cwd=tree,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
        binary=tree/(target+"_wii.dol")
        assert (new_path+"\0").encode() in binary.read_bytes(),key
        shutil.copy2(binary,out/(key+".dol"))
        print(key,binary.stat().st_size,flush=True)
    finally:
        for p,old_bytes in orig.items():
            if p.read_bytes()!=old_bytes: p.write_bytes(old_bytes)


