import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile
import zlib

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from build_han_initials import write_initials

TEST_C=r"""#include "rom_scan.h"
#include <assert.h>
#include <string.h>
int main(int argc, char **argv) {
    assert(argc == 2);
    Catalog c = {0};
    assert(rom_scan_merge(&c, argv[1]) == 8);
    size_t hit[8];
    assert(catalog_search(&c, "", "PSIKYO", hit) == 4);
    assert(strcmp(c.games[hit[0]].path, "psikyo/candidate.zip") == 0 && c.games[hit[0]].status == ROM_UNVERIFIED);
    assert(strcmp(c.games[hit[1]].path, "psikyo/green.zip") == 0 && c.games[hit[1]].status == ROM_WII_OK);
    assert(strcmp(c.games[hit[2]].path, "psikyo/problem.zip") == 0 && c.games[hit[2]].status == ROM_ISSUE);
    assert(strcmp(c.games[hit[3]].path, "psikyo/repacked.zip") == 0 && c.games[hit[3]].status == ROM_UNVERIFIED);
    assert(catalog_search(&c, "", "PGM", hit) == 4);
    assert(strcmp(c.games[hit[0]].path, "pgm/pga.zip") == 0 && c.games[hit[0]].status == ROM_UNVERIFIED); // missing parent
    assert(strcmp(c.games[hit[1]].path, "pgm/pgr.zip") == 0 && c.games[hit[1]].status == ROM_ISSUE);
    assert(strcmp(c.games[hit[2]].path, "pgm/pgy.zip") == 0 && c.games[hit[2]].status == ROM_WII_OK);
    assert(strcmp(c.games[hit[3]].path, "pgm_batch_test/pgz.zip") == 0 && c.games[hit[3]].status == ROM_UNVERIFIED); // missing BIOS
    assert(catalog_search(&c, "pgy", "PGM", hit) == 1);
    catalog_free(&c);
    return 0;
}
"""

class PsikyoScanTest(unittest.TestCase):
    def test_labels_are_based_on_rom_identity(self):
        cc=os.environ.get("CC") or shutil.which("gcc") or shutil.which("clang")
        self.assertTrue(cc)
        with tempfile.TemporaryDirectory() as scratch:
            tmp=Path(scratch)
            (tmp/"psikyo").mkdir()
            (tmp/"pgm").mkdir()
            rows=["static const VerifiedZip psikyo_verified[] = {"]
            for name,status in (("green","ROM_WII_OK"),("candidate","ROM_UNVERIFIED"),
                                ("problem","ROM_ISSUE"),("repacked","ROM_WII_OK")):
                file=tmp/"psikyo"/(name+".zip")
                with ZipFile(file,"w") as z:
                    z.writestr("chip.bin",b"ROM fixture")
                with ZipFile(file) as z:
                    offset=z.start_dir
                raw=file.read_bytes()
                rows.append(f'{{"{file.name}","{name}",{len(raw)}L,{offset}L,0x{zlib.crc32(raw[offset:]):08x}u,{status}, ""}},')
                if name=="repacked":
                    file.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
            rows.append("};")
            (tmp/"psikyo-test-index.h").write_text("\n".join(rows),encoding="ascii")
            shutil.copyfile(tmp/"psikyo/green.zip",tmp/"psikyo/random.zip")
            shutil.copyfile(tmp/"psikyo/green.zip",tmp/"pgm/green.zip")
            (tmp/"psikyo/empty.zip").touch()
            (tmp/"pgm_batch_test").mkdir()
            pgrows=[]
            for group,name,status,parent in (
                ("pgm","pgm","ROM_NO_STATUS",""),
                ("pgm","pga","ROM_WII_OK","parent.zip"),
                ("pgm","pgr","ROM_ISSUE",""),
                ("pgm","pgy","ROM_WII_OK",""),
                ("pgm_batch_test","pgz","ROM_WII_OK",""),
            ):
                file=tmp/group/(name+".zip")
                with ZipFile(file,"w") as z:
                    z.writestr("chip.bin",b"PGM fixture")
                with ZipFile(file) as z:
                    offset=z.start_dir
                raw=file.read_bytes()
                pgrows.append(f'{{"{file.name}","Synthetic label",{len(raw)}L,{offset}L,0x{zlib.crc32(raw[offset:]):08x}u,{status},"{parent}"}}')
            (tmp/"pgm-test-index.h").write_text("static const VerifiedZip pgm_bios="+pgrows[0]+";\n"+
                "static const VerifiedZip pgm_verified[]={"+",".join(pgrows[1:])+"};\n",encoding="ascii")
            shutil.copyfile(tmp/"pgm/pgy.zip",tmp/"pgm_batch_test/pgy.zip")

            write_initials(tmp/"han_initials.h")
            (tmp/"test.c").write_text(TEST_C,encoding="ascii")
            binary=tmp/("status.exe" if os.name=="nt" else "status")
            subprocess.run([cc,"-std=c11","-Wall","-Wextra","-Werror","-DEW_PSIKYO_TEST_INDEX",
                        "-I",str(ROOT/"source"),"-I",str(tmp),
                        *(str(ROOT/"source"/f) for f in ("catalog.c","rom_scan.c","arcade_route.c","title_initials.c")),
                        str(tmp/"test.c"),"-o",str(binary)],check=True)
            subprocess.run([str(binary),str(tmp)],check=True)

if __name__=="__main__":
    unittest.main()
