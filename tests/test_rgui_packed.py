import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from prepare_rgui_chinese import prepare

class PackedRguiTest(unittest.TestCase):
    def test_actual_packed_decoder_and_font_coverage(self):
        src = ROOT.parent / "FBNeo-PGM-Wii/RetroArch-Wii"
        font = ROOT/"build/arcade-zh-menu/fonts/bitmap10x10_chn.bin"
        if not src.is_dir() or not font.is_file():
            self.skipTest("local RetroArch source and official font assets not present")
        cc = os.environ.get("CC") or shutil.which("gcc") or shutil.which("clang")
        self.assertTrue(cc)
        with tempfile.TemporaryDirectory() as td:
            tmp=Path(td)
            files=("msg_hash.c","gfx/drivers_font_renderer/bitmapfont_10x10.c",
                   "gfx/drivers_font_renderer/bitmapfont_10x10.h","menu/drivers/rgui.c")
            for f in files:
                (tmp/f).parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(src/f,tmp/f)
            prepare(tmp)
            c=(tmp/files[1]).read_text(encoding="utf-8")
            found=re.search(r"typedef struct \{\n   bitmapfont_lut_t base;.*?\n\}\n\n#define FONT_10X10_OFFSET",c,re.S)
            self.assertIsNotNone(found)
            code = found.group().split("\n#define FONT_10X10_OFFSET")[0]
            # test exact production decoder with the real glyph range, no RA dependencies.
            source='''#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
typedef struct {bool **lut; uint16_t glyph_min,glyph_max;} bitmapfont_lut_t;
#define FONT_10X10_WIDTH 10
#define FONT_10X10_HEIGHT 10
'''+code+'''
int main(int argc,char **argv) {
  assert(argc==2);
  FILE *file=fopen(argv[1],"rb"); assert(file);
  ew_packed_font_t *f=calloc(1,sizeof(*f)); assert(f);
  f->base.glyph_min=0x4e00; f->base.glyph_max=0x9fff;
  size_t n=(0x9fff-0x4e00+1)*13;
  f->packed=malloc(n); assert(f->packed && fread(f->packed,1,n,file)==n);
  fclose(file);
  bool pixels[100];
  assert(!bitmapfont_10x10_glyph(&f->base,0x4dff,pixels));
  assert(!bitmapfont_10x10_glyph(&f->base,0xa000,pixels));
  assert(!bitmapfont_10x10_glyph(NULL,0x4e00,pixels));
  for(unsigned cp=0x4e00;cp<=0x9fff;cp++){
    assert(bitmapfont_10x10_glyph(&f->base,cp,pixels)==pixels);
    for(unsigned y=0;y<10;y++) for(unsigned x=0;x<10;x++){
      unsigned bit=y*10+x;
      assert(pixels[bit]==((f->packed[(cp-0x4e00)*13+bit/8]>>(bit%8))&1));
    }
  }
  bitmapfont_10x10_free(&f->base);
  bitmapfont_10x10_free(NULL);
  return 0;
}
'''
            rawfile=tmp/"font.raw"
            b=font.read_bytes();self.assertEqual(b[:8],b'#RZIPv\x01#')
            _,length=struct.unpack_from("<IQ",b,8);pos=20;chunks=[]
            while pos<len(b):
                n=struct.unpack_from("<I",b,pos)[0];pos+=4
                chunks.append(zlib.decompress(b[pos:pos+n]));pos+=n
            raw=b"".join(chunks)
            self.assertEqual(len(raw),length)
            self.assertEqual(length,272896)
            text=(src/"intl/msg_hash_chs.h").read_text(encoding="utf-8-sig")
            used={ord(ch) for ch in text if 0x4e00<=ord(ch)<=0x9fff}
            self.assertFalse([cp for cp in used if not any(raw[(cp-0x4e00)*13:(cp-0x4e00+1)*13])])
            rawfile.write_bytes(raw)
            program=tmp/"test.c";program.write_text(source,encoding="ascii")
            exe=tmp/("test.exe" if os.name=="nt" else "test")
            subprocess.run([cc,"-std=c11","-Wall","-Wextra","-Werror",str(program),"-o",str(exe)],check=True)
            subprocess.run([str(exe),str(rawfile)],check=True)

if __name__=="__main__":
    unittest.main()
