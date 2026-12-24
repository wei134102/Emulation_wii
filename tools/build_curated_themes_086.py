from pathlib import Path
from fontTools.ttLib import TTFont
import subprocess,hashlib,sys,re
root=Path('E:/code/wii/Emulation_wii');out=root/'build/frontend-v0.8.6-themes'
scope={'__file__':str(root/'tools/build_dol_limit_fix.py')}
exec((root/'tools/build_dol_limit_fix.py').read_text(encoding='utf8').split("old=link('baseline')",1)[0],scope)
build,run,sha,gcc,arch,common,inc,sources,libs,wii,ppc,ogc,converter=(scope[k] for k in ('build','run','sha','gcc','arch','common','inc','sources','libs','wii','ppc','ogc','converter'))
common.remove('-DEW_TOKEN_PGM_PSIKYO')
prior=root/'build/frontend-v0.8.5'; chain=root/'build/dol-limit-16m/chain.o'
def link(name,main):
    repl={p.stem:p for p in prior.glob('*.o')}
    repl['main']=main;repl['chain']=chain
    objs=[repl.get(s.stem,build/(s.stem+'.o')) for s in sources]
    assert all(p.is_file() for p in objs)
    elf=out/(name+'.elf');dol=out/(name+'.dol')
    run(gcc,*arch,'-Wl,--gc-sections',*objs,f'-L{wii/"lib"}',f'-L{ppc/"lib"}',f'-L{ogc/"lib/wii"}',*libs,'-o',elf)
    run(converter,elf,dol);return dol
expected='e54816d38bac66252e0667a981fd011b3adbe18f66ac1fe85c36b8d332435185'
assert sha(link('baseline',prior/'main.o'))==sha(prior/'frontend.dol')==expected
print('Exact v0.8.5 baseline verified',flush=True)
p=root/'source/main.c';old=p.read_bytes()
s=old.decode('utf8').replace('\r\n','\n')
def rp(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b,1)
rp('enum { THEME_DEFAULT, THEME_RACK, THEME_CUSTOM, THEME_GALLERY, THEME_COUNT };','''enum { THEME_DEFAULT, THEME_RACK, THEME_CUSTOM, THEME_GALLERY,
       THEME_ARCADE, THEME_DRAGON, THEME_INK, THEME_WUXIA, THEME_COUNT };
#define CURATED_THEME_DIR DATA_DIR "themes/curated/"
_Static_assert(THEME_COUNT <= 10, "single-digit persisted theme IDs");
static const char *const curated_keys[] = {"arcade", "dragon", "ink", "wuxia"};
static const u32 curated_palettes[][COLOR_COUNT] = {
    {0x0b1023ff,0x131f37ff,0x243f62ff,0x6dffddff,0xf5fcffff,0xc1d5e8ff},
    {0x210b10ff,0x37131bff,0x65262aff,0xffc96aff,0xfff2dcff,0xead4baff},
    {0x101e22ff,0x203437ff,0x31575aff,0xa5f0ceff,0xf2f9edff,0xc4d9cfff},
    {0x201711ff,0x302820ff,0x583c29ff,0xf2c783ff,0xfff4deff,0xe0cfb6ff}
};''')
s,n=re.subn(r'(static const char \*const theme_names\[THEME_COUNT\] = \{[^}]+)(\};)',r'\1, "霓虹街机", "金龙贺岁", "水墨山河", "江湖武侠"\2',s,count=1)
assert n==1
rp('    if (choice == THEME_CUSTOM || choice == THEME_GALLERY) {','''    if (choice >= THEME_ARCADE && choice < THEME_COUNT) {
        const char *key = theme_keys[system_idx];
        snprintf(resolved_path, sizeof(resolved_path), "%s%s.ewt",
                 CURATED_THEME_DIR, curated_keys[choice - THEME_ARCADE]);
        if (try_reuse_theme_file(choice, resolved_path)) reuse_backdrop = true;
        else if (!read_theme_style(resolved_path, palette, &image, false)) return false;
        snprintf(logo_id, sizeof(logo_id), "G:%s", key);
        if (current_theme == choice && !strcmp(loaded_logo_key, logo_id)) reuse_logo = true;
        else logo = read_theme_logo_from(GALLERY_THEME_DIR, key);
        checkpoint("THEME_CURATED", curated_keys[choice - THEME_ARCADE]);
    } else if (choice == THEME_CUSTOM || choice == THEME_GALLERY) {''')
rp('    checkpoint("THEME", choice == THEME_RACK ? "retro rack" :','''    checkpoint("THEME", choice >= THEME_ARCADE ? curated_keys[choice - THEME_ARCADE] :
               choice == THEME_RACK ? "retro rack" :''')
rp('    if ((current_theme == THEME_CUSTOM || current_theme == THEME_GALLERY) && !apply_theme(current_theme))','    if (current_theme >= THEME_CUSTOM && !apply_theme(current_theme))')
rp('    box(x, y, w, h, backdrop ? alpha_color(colors[PANEL], 0xd8u) : colors[PANEL]);','''    box(x, y, w, h, backdrop ? alpha_color(colors[PANEL], current_theme >= THEME_ARCADE ? 0x9cu : 0xd8u) : colors[PANEL]);''')
rp('    } else if (current_theme == THEME_RACK || current_theme == THEME_GALLERY) {','    } else if (current_theme == THEME_RACK || current_theme >= THEME_GALLERY) {')
a=s.index('        static const u32 (*const swatches[THEME_COUNT])')
b=s.index('            if (i == theme_row)',a)
s=s[:a]+'''        const unsigned page = theme_row / 4;
        label(475, 47, page ? "2 / 2" : "1 / 2", 19, colors[MUTED], 92);
        for (unsigned i = page * 4; i < page * 4 + 4 && i < THEME_COUNT; ++i) {
            int y = 116 + (int)(i % 4) * 56;
'''+s[b:]
rp('            const u32 *sw = i == THEME_GALLERY ? gallery_palettes[system_idx] : *swatches[i];','''            const u32 *sw = i >= THEME_ARCADE ? curated_palettes[i - THEME_ARCADE] :
                            i == THEME_GALLERY ? gallery_palettes[system_idx] :
                            i == THEME_RACK ? rack_colors : default_colors;''')
# Reuse existing Chinese navigation wording in current settings screen.
theme=s.index('    } else if (settings_view == SETTINGS_THEME) {',s.index('static void draw_settings'))
stop=s.index('    } else if (settings_view == SETTINGS_INPUT)',theme)
part=s[theme:stop]
oldline=next(l for l in part.splitlines() if 'label(48, 426,' in l)
newlabel='        label(48, 426, "上下 选择    左右 翻页    A 应用    B 返回", 17, colors[LIGHT], 544);'
s=s[:theme]+part.replace(oldline,newlabel)+s[stop:]
rp('        if ((b & KEY_UP) && theme_row) --theme_row;','''        if ((b & KEY_LEFT) && theme_row >= 4) theme_row -= 4;
        else if ((b & KEY_RIGHT) && theme_row < 4) theme_row += 4;
        else if ((b & KEY_UP) && theme_row) --theme_row;''')
# Validate the exact additional Han characters against the deployed UI font.
chars=set(re.findall(r'[\u4e00-\u9fff]',s))-set(re.findall(r'[\u4e00-\u9fff]',old.decode('utf8')))
with TTFont('F:/apps/emulation_wii/font.ttf') as f:
    absent={c for c in chars if ord(c) not in f.getBestCmap()}
assert not absent,absent
print('Theme labels supported by current font',flush=True)
assets=(prior/'assets.h').read_bytes()
assert assets.count(b'#define EMU_VERSION "0.8.5"')==1
(out/'assets.h').write_bytes(assets.replace(b'#define EMU_VERSION "0.8.5"',b'#define EMU_VERSION "0.8.6"'))
new=s.encode('utf8') if b'\r\n' not in old else s.replace('\n','\r\n').encode('utf8')
try:
    p.write_bytes(new)
    obj=out/'main.o';run(gcc,*common,*(f'-I{x}' for x in [out,*inc]),'-c',p,'-o',obj)
    candidate=link('frontend',obj)
    print('v0.8.6',candidate.stat().st_size,sha(candidate),flush=True)
except BaseException:
    if p.read_bytes()==new:p.write_bytes(old)
    raise
q=root/'tools/build_arcade_unified.py';v=q.read_text(encoding='utf8')
assert v.count('else "0.8.5"')==1
q.write_text(v.replace('else "0.8.5"','else "0.8.6"'),encoding='utf8',newline='\n')
