from pathlib import Path
from subprocess import run
import os

root=Path(__file__).resolve().parents[1]
sdk=Path(os.getenv("DEVKITPRO","C:/devkitPro" if os.name=="nt" else "/opt/devkitpro"))
if os.name=="nt" and not sdk.is_dir(): sdk=Path("C:/devkitPro")
suffix=".exe" if os.name=="nt" else ""
gcc=sdk/"devkitPPC/bin"/("powerpc-eabi-gcc"+suffix)
converter=sdk/"tools/bin"/("elf2dol"+suffix)
out=root/"build/chain-probe"
out.mkdir(parents=True,exist_ok=True)
sd=out/"sd/probe"
sd.mkdir(parents=True,exist_ok=True)
for app,name,extra in (("sender",out/"sender.dol",["source/chain.c","source/dol_plan.c","source/handoff.S"]),
                       ("receiver",sd/"receive.dol",[])):
    elf=out/(app+".elf")
    run([gcc,"-DGEKKO","-DHW_RVL","-mrvl","-mcpu=750","-meabi","-mhard-float","-O2","-g","-Wall","-Wextra",
         "-I",sdk/"libogc/include","-I","source",f"tests/chain_{app}.c",*extra,
         "-L",sdk/"libogc/lib/wii","-lfat","-logc","-lm","-o",elf],cwd=root,check=True)
    run([converter,elf,name],check=True)
