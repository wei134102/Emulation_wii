from pathlib import Path
import shutil, subprocess
r=Path(__file__).resolve().parents[1]
d=r/"build/sd-layout/arcade-card-launcher"
d.mkdir(parents=True,exist_ok=True)
sdk=Path("C:/devkitPro")
ogc=sdk/"libogc"
subprocess.run([sdk/"devkitPPC/bin/powerpc-eabi-gcc.exe","-DGEKKO","-DHW_RVL","-mrvl","-mcpu=750","-meabi","-mhard-float",
 "-Os","-Wall","-Wextra","-Werror","-I",ogc/"include","-I","source","forwarder/arcade_test.c","source/chain.c","source/dol_plan.c","source/handoff.S",
 "-L",ogc/"lib/wii","-lfat","-lwiiuse","-lbte","-logc","-lm","-o",d/"entry.elf"],cwd=r,check=True)
subprocess.run([sdk/"tools/bin/elf2dol.exe",d/"entry.elf",d/"boot.dol"],check=True)
shutil.copyfile(r/"data/icon.png",d/"icon.png")
(d/"meta.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<app version="1"><name>Emulation Wii - Arcade Test</name><short_description>CPS-1/2 or Neo Geo standalone test</short_description></app>\n',encoding="ascii")

