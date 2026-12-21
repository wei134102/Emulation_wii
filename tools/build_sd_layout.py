from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_wii as b
sdk=Path("C:/devkitPro")
b.BUILD=b.ROOT/"build/sd-layout"
b.DIST=b.ROOT/"dist/sd-layout"
b.APP=b.DIST/"apps/emulation_wii"
b.VERSION="0.7.0-sd-layout"
source=b.ROOT/"SD READY/apps/emulation_wii_channel_test"
if not (source/"font.ttf").is_file():
    source=b.ROOT/"SD READY/apps/emulation_wii"
b.build(sdk,source/"font.ttf",source/"FONT-OFL.txt",False,pgm_batch_test=True,
        pgm_library_test=True,input_scan_test=True,hardware_return_test=True,
        channel_scan_test=True,return_handoff=True,sd_layout=True)
gcc=b.binpath(sdk/"devkitPPC/bin","powerpc-eabi-gcc")
ogc=sdk/"libogc"
b.run(gcc,"-DEW_HARDWARE_RETURN_TEST","-DEW_SD_LAYOUT","-DGEKKO","-DHW_RVL",
      "-mrvl","-mcpu=750","-meabi","-mhard-float","-Os","-Wall","-Wextra","-Werror",
      "-I",ogc/"include","-I","source","forwarder/main.c","source/chain.c","source/dol_plan.c",
      "source/handoff.S","-L",ogc/"lib/wii","-lfat","-logc","-lm","-o",b.BUILD/"entry.elf")
b.run(b.binpath(sdk/"tools/bin","elf2dol"),b.BUILD/"entry.elf",b.APP/"boot.dol")

