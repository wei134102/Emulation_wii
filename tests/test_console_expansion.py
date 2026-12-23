import os, shutil, subprocess, tempfile, unittest
from pathlib import Path
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[1]
class ConsoleExpansionTest(unittest.TestCase):
    def test_card_scan_and_cd_exclusion(self):
        cc=os.environ.get("CC") or shutil.which("gcc") or shutil.which("clang")
        self.assertTrue(cc)
        with tempfile.TemporaryDirectory() as td:
            w=Path(td);rom=w/"roms"
            good=[("md/fixture.zip","MD"),("pce/a.pce","PCE"),("pce/b.sgx","PCE"),
                  ("sms/a.sms","SMS"),("gg/a.gg","GG"),("gb/a.gb","GB"),
                  ("gbc/a.gbc","GBC"),("s32x/a.32x","S32X"),("ngp/a.ngc","NGP"),
                  ("lynx/a.lnx","LYNX"),("ws/a.wsc","WS"),("vb/a.vb","VB"),("fds/a.fds","FDS")]
            bad=["md/not_a_game.chd","pce/disc.cue","mega_cd/disc.iso","pce_cd/disc.chd",
                 "neo_cd/game.zip","ps1/disc.cue","md/not_md.gbc","outside/a.md","md/bad.zip"]
            for rel,_ in good:
                p=rom/rel;p.parent.mkdir(parents=True,exist_ok=True)
                if p.suffix==".zip":
                    with ZipFile(p,"w") as z:z.writestr("test.md",b"dummy")
                else:p.write_bytes(b"dummy")
            for rel in bad:
                p=rom/rel;p.parent.mkdir(parents=True,exist_ok=True)
                if rel=="neo_cd/game.zip":
                    with ZipFile(p,"w") as z:z.writestr("dummy",b"test")
                else:p.write_bytes(b"dummy")
            table="\n".join(f'    assert(ew_console_for_path("{rel}") && !strcmp(ew_console_for_path("{rel}")->system,"{sys}"));' for rel,sys in good)
            test=w/"test.c";test.write_text('''#include <assert.h>
#include <string.h>
#include <stdio.h>
#include "rom_scan.h"
#include "return_policy.h"
int main(int argc,char **argv){
    assert(argc==2); Catalog c={0};
''' +table+'''
    assert(!ew_console_for_path("pce/disc.cue")); assert(!ew_console_for_path("neo_cd/game.zip"));
    assert(ew_return_launcher("MD")); assert(ew_return_launcher("PCE"));
    assert(rom_scan_merge(&c,argv[1])==13); assert(c.count==13);
    for(size_t i=0;i<c.count;++i){const EwConsole *p=ew_console_for_path(c.games[i].path);assert(p && !strcmp(p->system,c.games[i].system));}
    catalog_free(&c); puts("13 cartridge entries; CD and invalid formats excluded");return 0;}
''',encoding="utf8")
            exe=w/"console.exe"
            subprocess.run([cc,"-std=c11","-Wall","-Wextra","-Werror","-DEW_UNIFIED_ARCADE","-DEW_SD_LAYOUT","-I",str(ROOT/"source"),"-I",str(ROOT/"build/arcade-unified"),*(str(ROOT/"source"/f) for f in ("catalog.c","rom_scan.c","arcade_route.c","title_initials.c","return_policy.c","channel_candidates.c")),str(test),"-o",str(exe)],check=True)
            subprocess.run([str(exe),str(rom)],check=True)
if __name__=="__main__":unittest.main()