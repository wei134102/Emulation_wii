from pathlib import Path
import argparse, sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_wii as b
from build_unified_mame_index import generate
parser=argparse.ArgumentParser()
parser.add_argument("--token-pgm-psikyo",action="store_true")
parser.add_argument("--font",type=Path)
parser.add_argument("--theme-test",action="store_true",help="write an isolated theme test build")
a=parser.parse_args()
sdk=Path("C:/devkitPro")
flavor="arcade-unified-theme-test" if a.theme_test else "arcade-unified"
b.BUILD=b.ROOT/"build"/flavor
b.DIST=b.ROOT/"dist"/flavor
b.APP=b.DIST/"apps/emulation_wii"
b.VERSION="0.7.0-theme-platform-test" if a.theme_test else "0.7.0-arcade-unified"
source=b.ROOT/"SD READY/apps/emulation_wii"
generate(source,b.BUILD/"unified_mame_index.h")
font=a.font or source/"font.ttf"
b.build(sdk,font,source/"FONT-OFL.txt",False,pgm_batch_test=True,pgm_library_test=True,
        input_scan_test=True,hardware_return_test=True,channel_scan_test=True,return_handoff=True,
        sd_layout=True,unified_arcade=True,token_pgm_psikyo=a.token_pgm_psikyo)

