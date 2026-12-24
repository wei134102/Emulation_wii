"""GBA compressed ROM scanning and archive preflight, using original synthetic data."""
from pathlib import Path
import os, shutil, subprocess, sys, tempfile, unittest, zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from build_han_initials import write_initials
from make_gba_fixture import yellow_rom

class GbaArchiveTest(unittest.TestCase):
    def test_single_cartridge_types_and_rejection(self):
        cc=os.environ.get('CC') or shutil.which('gcc') or shutil.which('clang')
        self.assertTrue(cc)
        with tempfile.TemporaryDirectory() as td:
            tmp=Path(td);roms=tmp/'roms';gba=roms/'gba';gba.mkdir(parents=True)
            raw=yellow_rom()
            (gba/'raw.gba').write_bytes(raw)
            def archive(path,members,comment=b''):
                path.parent.mkdir(parents=True,exist_ok=True)
                with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED) as z:
                    for member in members:z.writestr(member,raw)
                    z.comment=comment
            archive(gba/'valid.zip',['Game.gba'])
            archive(gba/'sub/valid-comment.ZIP',['Nested/Game.GBA'],b'comment'*200)
            archive(gba/'wrong.zip',['game.nes'])
            archive(gba/'multiple.zip',['one.gba','two.gba'])
            archive(gba/'first-text.zip',['readme.txt','game.gba'])
            archive(roms/'arcade/valid.zip',['Game.gba'])
            (gba/'broken.zip').write_bytes(b'PK\x03\x04bad')
            (gba/'broken.7z').write_bytes(b'7z\xbc\xaf\x27\x1c' + bytes(26))
            ziptool=shutil.which('7z') or str(Path('C:/Program Files/7-Zip/7z.exe'))
            has_7z=Path(ziptool).is_file()
            if has_7z:
                subprocess.run([ziptool,'a','-t7z','-mx=1',str(gba/'valid.7z'),str(gba/'raw.gba')],check=True,stdout=subprocess.DEVNULL)
            write_initials(tmp/'han_initials.h')
            c=tmp/'test.c';c.write_text(r'''
#include "rom_scan.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(int argc,char **argv) {
    assert(argc==2);
    Catalog catalog={0};
    size_t n=rom_scan_merge(&catalog,argv[1]);
    assert(n==3);
    assert(catalog.count==n);
    size_t hit[12];
    assert(catalog_search(&catalog,"","GBA",hit)==n);
    assert(gba_archive_kind("gba/sub/game.ZIP")==GBA_ARCHIVE_ZIP);
    assert(gba_archive_kind("arcade/game.zip")==GBA_ARCHIVE_NONE);
    assert(gba_archive_kind("gba/a.7z")==GBA_ARCHIVE_NONE);
    assert(catalog_search(&catalog,"broken","GBA",hit)==0);
    assert(catalog_search(&catalog,"multiple","GBA",hit)==0);
    assert(catalog_search(&catalog,"wrong","GBA",hit)==0);
    assert(catalog_search(&catalog,"first-text","GBA",hit)==0);
    Game g={.system="GBA",.path="gba/sub/valid-comment.ZIP"};
    assert(rom_delete_file(argv[1],&g)==ROM_DELETE_DONE);
    assert(catalog_remove_path(&catalog,g.path)==1);
    catalog_free(&catalog);
    puts("GBA raw/ZIP scan, archive isolation, bad archive rejection and ZIP deletion passed.");
}
''',encoding='utf8')
            exe=tmp/'gba-test.exe'
            subprocess.run([cc,'-std=c11','-Wall','-Wextra','-Werror','-I',str(ROOT/'source'),'-I',str(tmp),
                *(str(ROOT/'source'/f) for f in ('catalog.c','rom_scan.c','arcade_route.c','title_initials.c')),str(c),'-o',str(exe)],check=True)
            subprocess.run([str(exe),str(roms)],check=True)

if __name__=='__main__':unittest.main()
