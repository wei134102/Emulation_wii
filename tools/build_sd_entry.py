"""Build an ordinary HBC SD entry, not an installable Wii channel."""
from pathlib import Path
import argparse
import os
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--sdk",type=Path,default=Path("C:/devkitPro" if os.name=="nt" else "/opt/devkitpro"))
p.add_argument("--output", type=Path)
p.add_argument("--hardware-return-test", action="store_true")
p.add_argument("--channel-scan-test", action="store_true")
a=p.parse_args()
if a.channel_scan_test and not a.hardware_return_test:
    p.error("--channel-scan-test requires --hardware-return-test")
default = "dist/cn5-hardware-return/apps/emulation_wii_return_test" if a.hardware_return_test else "dist/input-rom-test-cn4/apps/emulation_wii_entry"
if a.channel_scan_test:
    default = "dist/cn6-channel-scan/apps/emulation_wii_channel_test"
out = (a.output or ROOT / default).resolve()
if a.hardware_return_test and out.name != Path(default).name:
    p.error(f"the test directory must be {Path(default).name}")
out.mkdir(parents=True,exist_ok=True)
b=ROOT/"build/sd-entry"
b.mkdir(parents=True,exist_ok=True)
elf=b/("hardware-entry.elf" if a.hardware_return_test else "entry.elf")
ext=".exe" if os.name=="nt" else ""
gcc=a.sdk/f"devkitPPC/bin/powerpc-eabi-gcc{ext}"
ogc=a.sdk/"libogc"
options = ["-DEW_HARDWARE_RETURN_TEST"] if a.hardware_return_test else []
if a.channel_scan_test:
    options.append("-DEW_CHANNEL_SCAN_TEST")
name = "Emulation Wii - CN6 Channel Scan" if a.channel_scan_test else ("Emulation Wii - CN5 Return Test" if a.hardware_return_test else "Emulation Wii - SD Entry")
version = "0.7.0-cn6-channel-test" if a.channel_scan_test else ("0.7.0-cn5-return-test" if a.hardware_return_test else "0.1.0")
subprocess.run([gcc,*options,"-DGEKKO","-DHW_RVL","-mrvl","-mcpu=750","-meabi","-mhard-float",
    "-Os","-Wall","-Wextra","-Werror","-I",ogc/"include","-I","source","forwarder/main.c",
    "source/chain.c","source/dol_plan.c","source/handoff.S",
    "-L",ogc/"lib/wii","-lfat","-logc","-lm","-o",elf],cwd=ROOT,check=True)
subprocess.run([a.sdk/f"tools/bin/elf2dol{ext}",elf,out/"boot.dol"],check=True)
shutil.copy2(ROOT/"data/icon.png",out/"icon.png")
(out/"meta.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
 f'<app version="1"><name>{name}</name><version>{version}</version>'
 '<short_description>Opens the Emulation Wii frontend on SD</short_description></app>\n',encoding="ascii")
print(out)
