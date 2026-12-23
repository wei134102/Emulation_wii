
from pathlib import Path
ROOT=Path.cwd()
scope={'__file__':str(ROOT/'tools/build_dol_limit_fix.py')}
exec((ROOT/'tools/build_dol_limit_fix.py').read_text(encoding='utf8').split("old=link('baseline')",1)[0],scope)
build,run,sha,gcc,arch,common,inc,sources,libs,wii,ppc,ogc,converter=(scope[k] for k in ('build','run','sha','gcc','arch','common','inc','sources','libs','wii','ppc','ogc','converter'))
common.remove('-DEW_TOKEN_PGM_PSIKYO')
prior=ROOT/'build/frontend-v0.8.4'; expansion=ROOT/'build/frontend-v0.8.0'; out=ROOT/'build/frontend-v0.8.5';out.mkdir(exist_ok=True)
chain=ROOT/'build/dol-limit-16m/chain.o'
def link(name,replacements):
    objs=[replacements.get(s.stem,chain if s.stem=='chain' else (expansion if s.stem in ('rom_scan','return_policy') else build)/(s.stem+'.o')) for s in sources]
    elf=out/(name+'.elf');dol=out/(name+'.dol')
    run(gcc,*arch,'-Wl,--gc-sections',*objs,f'-L{wii/"lib"}',f'-L{ppc/"lib"}',f'-L{ogc/"lib/wii"}',*libs,'-o',elf)
    run(converter,elf,dol);return dol
base=link('baseline',{'main':prior/'main.o','arcade_route':prior/'arcade_route.o'})
assert sha(base)==sha(prior/'frontend.dol')=='b9ab3935d72347b90544ef9e74acd2fa84aebf95fb96922822bbb423415dd60d'
print('v0.8.4 exact baseline',flush=True)
assets=(prior/'assets.h').read_bytes();assert assets.count(b'#define EMU_VERSION "0.8.4"')==1
(out/'assets.h').write_bytes(assets.replace(b'#define EMU_VERSION "0.8.4"',b'#define EMU_VERSION "0.8.5"'))
changes={}
def edit(path,func):
    p=ROOT/path;old=p.read_bytes();s=old.decode('utf8').replace('\r\n','\n');new=func(s)
    assert new!=s,path
    changes[p]=(old,(new.replace('\n','\r\n') if b'\r\n' in old else new).encode('utf8'))
def rp(s,a,b,n=1):
    assert s.count(a)==n,(a,s.count(a),n)
    return s.replace(a,b)
def main(s):
    s=rp(s,', "CPS", "NEOGEO"',', "FBNEO", "CPS", "NEOGEO"')
    s=rp(s,', "cps", "neogeo"',', "fbneo", "cps", "neogeo"')
    s=rp(s,'    {0x0f1528ff, 0x192344ff, 0x273e80ff,','    {0x171627ff, 0x29263dff, 0x49336bff, 0xfca477ff, 0xfff5eeff, 0xd6c6e3ff}, /* fbneo */\n    {0x0f1528ff, 0x192344ff, 0x273e80ff,')
    s=rp(s,'M92=%zu CPS=%zu NEOGEO=%zu entries=%zu','M92=%zu FBNEO=%zu CPS=%zu NEOGEO=%zu entries=%zu')
    s=rp(s,'scan_counts.found[SCAN_CPS], scan_counts.found[SCAN_NEOGEO], scan_counts.entries);','scan_counts.found[SCAN_FBNEO], scan_counts.found[SCAN_CPS], scan_counts.found[SCAN_NEOGEO], scan_counts.entries);')
    s=rp(s,', "CPS", "Neo Geo"',', "FBNeo", "CPS", "Neo Geo"')
    s=rp(s,'"综合街机"','"MAME"')
    s=rp(s,', "CPS街机", "Neo Geo"',', "FBNeo", "CPS街机", "Neo Geo"')
    s=rp(s,'    } else if (id == 7) {\n        /* CPS 6-button stick deck */','    } else if (id == 7) {\n        /* FBNeo arcade PCB */\n        PIX(2,4,20,15,0x49336bff); PIX(5,6,14,10,0xfca477ff);\n        PIX(8,8,8,6,cut); PIX(5,19,14,2,0xfca477ff);\n    } else if (id == 8) {\n        /* CPS 6-button stick deck */')
    s=rp(s,'    } else if (id == 8) {\n        /* Neo Geo','    } else if (id == 9) {\n        /* Neo Geo')
    s=rp(s,'static const int tab_w[] = {48, 42, 46, 48, 50, 50, 82, 74, 84};','static const int tab_w[] = {45, 37, 40, 40, 42, 44, 66, 66, 66, 72};')
    s=rp(s,'const size_t first_tab=(system_idx/9)*9;\n    const size_t last_tab=first_tab+9;','const size_t first_tab=system_idx<10 ? 0 : 10+((system_idx-10)/9)*9;\n    const size_t last_tab=first_tab ? first_tab+9 : 10;')
    s=rp(s,'const int columns=SCAN_SYSTEMS>10?10:SCAN_SYSTEMS;','const int columns=SCAN_SYSTEMS>20?11:(SCAN_SYSTEMS>10?10:SCAN_SYSTEMS);')
    # Restore by ROM identity if an older saved platform index now denotes a different tab.
    s=rp(s,'    const size_t count = catalog_search(&catalogue, search, systems[tab_index], results);','''    if (tab_index) {
        for (size_t i = 0; i < catalogue.count; ++i) {
            const Game *g = &catalogue.games[i];
            if (strcmp(g->path, rom)) continue;
            for (size_t j = 1; j < sizeof(systems)/sizeof(*systems); ++j)
                if (!strcmp(g->system, systems[j])) { tab_index = j; break; }
            break;
        }
    }
    const size_t count = catalog_search(&catalogue, search, systems[tab_index], results);''')
    return s
edit('source/main.c',main)
edit('source/arcade_route.c',lambda s:rp(rp(s,'={"M92",PREFIX "fbneo_','={"FBNEO",PREFIX "fbneo_',6),'!strcmp(system,"M92"));','!strcmp(system,"M92") || !strcmp(system,"FBNEO"));'))
edit('source/rom_scan.h',lambda s:rp(s,'SCAN_CPS, SCAN_NEOGEO,','SCAN_FBNEO, SCAN_CPS, SCAN_NEOGEO,'))
edit('source/rom_scan.c',lambda s:rp(s,', "CPS", "NEOGEO"',', "FBNEO", "CPS", "NEOGEO"'))
edit('source/return_policy.c',lambda s:rp(s,'!strcmp(system, "CPS") ||','!strcmp(system, "FBNEO") || !strcmp(system, "CPS") ||'))
edit('source/catalog.c',lambda s:rp(s,'        games[count++] = (Game){f[0],','''#ifdef EW_UNIFIED_ARCADE
        // Migrate v0.8.4 catalogue/cache rows without changing their paths or manual marks.
        if (!strcmp(f[0], "M92") && !strncmp(f[7], "fbneo_other/", 12)) f[0] = "FBNEO";
#endif
        games[count++] = (Game){f[0],'''))
edit('tests/arcade_route_test.c',lambda s:rp(s,'","M92","/fbneo_', '","FBNEO","/fbneo_',6))
edit('tests/test_arcade_unified.py',lambda s:rp(rp(s,'                "NEOGEO\\tExample Neo\\t\\t\\t\\t\\t\\tneogeo/mslug.zip"]','                "NEOGEO\\tExample Neo\\t\\t\\t\\t\\t\\tneogeo/mslug.zip",\n                "M92\\tLegacy FBNeo\\t\\t\\t\\t\\t\\tfbneo_other/konami/punkshot2.zip"]'),'3 rows, 3 resolved','4 rows, 4 resolved'))
edit('tools/build_arcade_unified.py',lambda s:rp(s,'else "0.8.4"','else "0.8.5"'))
# Persist theme generator support without rewriting existing artwork.
edit('tools/theme_icons.py',lambda s:rp(rp(rp(s,'    "mame",\n    "cps",','    "mame",\n    "fbneo",\n    "cps",'),'    "mame": _draw_mame,','    "mame": _draw_mame,\n    "fbneo": _draw_fbneo,'),'**{key: (lambda key=key: _draw_console(key)) for key in SYSTEM_KEYS[9:]}','**{key: (lambda key=key: _draw_console(key)) for key in SYSTEM_KEYS[10:]}').replace('_RENDERERS = {','''def _draw_fbneo() -> Image.Image:
    """Original purple-orange arcade circuit board."""
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    cx = W // 2
    d.rounded_rectangle((cx-91, 20, cx+91, 163), 18, fill=_hex("#49336B"), outline=_hex("#FCA477"), width=5)
    for x in range(cx-72, cx+73, 24):
        d.line((x, 25, x, 54, cx, 75), fill=_hex("#E49A65"), width=3)
        d.line((x, 155, x, 123, cx, 100), fill=_hex("#E49A65"), width=3)
    d.rounded_rectangle((cx-48, 55, cx+48, 125), 8, fill=_hex("#211D35"), outline=_hex("#FCA477"), width=4)
    d.rounded_rectangle((cx-26, 70, cx+26, 110), 4, fill=_hex("#ECA477"))
    for y in (60, 80, 100, 120):
        d.line((cx-60,y,cx-48,y), fill=_hex("#FFE2A8"), width=4)
        d.line((cx+48,y,cx+60,y), fill=_hex("#FFE2A8"), width=4)
    return _add_drop_shadow(c, radius=7, alpha=125)


_RENDERERS = {''',1))
edit('tools/build_gallery_theme.py',lambda s:rp(s,'    "cps":    (','    "fbneo":  ("#171627", "#29263D", "#49336B", "#FCA477", "#FFF5EE", "#D6C6E3", "#8552B0", "#C36D4A", "FBNeo 街机"),\n    "cps":    ('))
try:
    for p,(_,b) in changes.items():p.write_bytes(b)
    repl={}
    for name in ('main','arcade_route','rom_scan','return_policy','catalog'):
        obj=out/(name+'.o');run(gcc,*common,*(f'-I{x}' for x in [out,*inc]),'-c',ROOT/'source'/(name+'.c'),'-o',obj);repl[name]=obj
    candidate=link('frontend',repl)
except BaseException:
    for p,(old,new) in changes.items():
        if p.read_bytes()==new:p.write_bytes(old)
    raise
print('v0.8.5',sha(candidate),flush=True)
