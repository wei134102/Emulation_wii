'''Prepare a private RetroArch source tree for Chinese-only, packed RGUI glyphs.
Only menu translation/rendering sources are altered. No emulator driver code.
Usage: prepare_rgui_chinese.py <private RetroArch checkout>
'''
from pathlib import Path
import argparse
import re

def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Source anchor mismatch: " + old[:100])
    return text.replace(old, new, 1)

def prepare(tree):
    paths = ["msg_hash.c", "gfx/drivers_font_renderer/bitmapfont_10x10.c",
             "gfx/drivers_font_renderer/bitmapfont_10x10.h", "menu/drivers/rgui.c"]
    data = {name:(tree/name).read_text(encoding="utf-8") for name in paths}
    msg=data[paths[0]]
    # Keep just the requested translation and the original English fallback.
    translation=re.search(r"static const char \*msg_hash_to_str_chs\(.*?\n\}",msg,re.S)
    assert translation
    msg,n=re.subn(r"#ifdef HAVE_LANGEXTRA\nstatic const char \*msg_hash_to_str_he\(.*?\n#endif\n\nconst char \*msg_hash_to_str\(",lambda m:"#ifdef HAVE_LANGEXTRA\n"+translation.group()+"\n#endif\n\nconst char *msg_hash_to_str(",msg,count=1,flags=re.S)
    assert n==1
    msg,n=re.subn(r"#ifdef HAVE_LANGEXTRA\n   switch \(uint_user_language\)\n   \{.*?\n   \}\n#endif\n\n   if \(ret &&",lambda m:"#ifdef HAVE_LANGEXTRA\n   if (uint_user_language == RETRO_LANGUAGE_CHINESE_SIMPLIFIED)\n      ret = msg_hash_to_str_chs(msg);\n#endif\n\n   if (ret &&",msg,count=1,flags=re.S)
    assert n==1
    data[paths[0]]=msg
    c=data[paths[1]]
    c=once(c,'#define FONT_10X10_OFFSET(x)', '''typedef struct {
   bitmapfont_lut_t base;
   unsigned char *packed;
} ew_packed_font_t;

void bitmapfont_10x10_free(bitmapfont_lut_t *font)
{
   ew_packed_font_t *packed = (ew_packed_font_t*)font;
   if (packed) {
      free(packed->packed);
      free(packed);
   }
}

bool *bitmapfont_10x10_glyph(bitmapfont_lut_t *font, uint32_t symbol,
      bool pixels[FONT_10X10_WIDTH * FONT_10X10_HEIGHT])
{
   const ew_packed_font_t *packed = (const ew_packed_font_t*)font;
   if (!font || symbol < font->glyph_min || symbol > font->glyph_max)
      return NULL;
   const unsigned char *raw = packed->packed + (symbol - font->glyph_min) * 13;
   for (unsigned i = 0; i < FONT_10X10_WIDTH * FONT_10X10_HEIGHT; ++i)
      pixels[i] = (raw[i >> 3] & (1u << (i & 7))) != 0;
   return pixels;
}

#define FONT_10X10_OFFSET(x)''')
    c=once(c,'   unsigned char *bitmap_char = NULL;\n','')
    c=once(c,'   size_t num_glyphs          = 0;\n   size_t symbol_index;\n   size_t i, j;\n','')
    first=c.index('   bitmap_char = (unsigned char *)bitmap_raw;')
    last=c.index('\n   return font;',first)
    c=c[:first]+'''   ew_packed_font_t *packed = (ew_packed_font_t*)calloc(1, sizeof(*packed));
   if (!packed)
      goto error;
   font = &packed->base;
   font->glyph_min = glyph_min;
   font->glyph_max = glyph_max;
   packed->packed = (unsigned char*)bitmap_raw;
   bitmap_raw = NULL;
'''+c[last:]
    c=once(c,'      bitmapfont_free_lut(font);','      bitmapfont_10x10_free(font);')
    data[paths[1]]=c
    h=data[paths[2]]
    h=once(h,' * bitmapfont_free_lut().',' * bitmapfont_10x10_free().')
    h=once(h,'bitmapfont_lut_t *bitmapfont_10x10_load(unsigned language);','''bitmapfont_lut_t *bitmapfont_10x10_load(unsigned language);
void bitmapfont_10x10_free(bitmapfont_lut_t *font);
bool *bitmapfont_10x10_glyph(bitmapfont_lut_t *font, uint32_t symbol,
      bool pixels[FONT_10X10_WIDTH * FONT_10X10_HEIGHT]);''')
    data[paths[2]]=h
    gui=data[paths[3]]
    for f in ('eng','chn','jpn','kor','rus'):
        gui=once(gui,f'bitmapfont_free_lut(rgui->fonts.{f}_10x10);',f'bitmapfont_10x10_free(rgui->fonts.{f}_10x10);')
    first=gui.index('static void rgui_blit_line_cjk(')
    last=gui.index('static void rgui_blit_line_',gui.index('static void rgui_blit_line_rus_shadow(',first)+1)
    section=gui[first:last]
    assert section.count('bool *symbol_lut = NULL;')==4
    section=section.replace('bool *symbol_lut = NULL;','bool decoded[FONT_10X10_WIDTH * FONT_10X10_HEIGHT];\n         bool *symbol_lut = NULL;')
    section,n=re.subn(r'symbol_lut = (font_(?:eng|chn|jpn|kor|rus))->lut\[symbol(?: - font_\w+->glyph_min)?\];',r'symbol_lut = bitmapfont_10x10_glyph(\1, symbol, decoded);',section)
    assert n==12,n
    gui=gui[:first]+section+gui[last:]
    data[paths[3]]=gui
    for name,body in data.items():
        (tree/name).write_text(body,encoding='utf-8',newline='\n')
    return paths

if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('tree',type=Path)
    args=arg.parse_args()
    print('\n'.join(prepare(args.tree)))
