"""Extend frontend cartridge platforms; do not route or scan CD images."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
src=ROOT/'source'
def change(s,a,b):
    assert s.count(a)==1,a[:120]
    return s.replace(a,b,1)
def read(n):return (src/n).read_text(encoding='utf8')
def write(n,s):(src/n).write_text(s,encoding='utf8',newline='\n')
header=r'''#ifndef EW_CONSOLE_PLATFORMS_H
#define EW_CONSOLE_PLATFORMS_H
#include <stddef.h>
#include <string.h>
/* ID, stable folder/core slug, accepted cartridge extensions, full path mode. */
#ifdef EW_UNIFIED_ARCADE
#define EW_CONSOLE_PLATFORMS(X) \
 X(MD,"md",".md|.smd|.bin|.gen|.zip",0) \
 X(PCE,"pce",".pce|.sgx|.zip",0) \
 X(SMS,"sms",".sms|.zip",0) \
 X(GG,"gg",".gg|.zip",0) \
 X(GB,"gb",".gb|.dmg|.zip",0) \
 X(GBC,"gbc",".gbc|.cgb|.zip",0) \
 X(S32X,"s32x",".32x|.bin|.zip",0) \
 X(NGP,"ngp",".ngp|.ngc|.zip",1) \
 X(LYNX,"lynx",".lnx|.zip",1) \
 X(WS,"ws",".ws|.wsc|.zip",0) \
 X(VB,"vb",".vb|.vboy|.zip",0) \
 X(FDS,"fds",".fds|.zip",0)
#else
#define EW_CONSOLE_PLATFORMS(X)
#endif
typedef struct { const char *system,*folder,*extensions; int full_path; } EwConsole;
#ifdef EW_UNIFIED_ARCADE
#define EW_CONSOLE_ROW(i,f,e,m) {#i,f,e,m},
static const EwConsole ew_consoles[]={EW_CONSOLE_PLATFORMS(EW_CONSOLE_ROW)};
#undef EW_CONSOLE_ROW
static inline unsigned char ew_console_fold(unsigned char ch) {
    return ch>='A' && ch<='Z'?ch+32:ch;
}
static inline int ew_console_equal(const char *a,const char *b,size_t n) {
    for(size_t i=0;i<n;++i) if(ew_console_fold((unsigned char)a[i])!=ew_console_fold((unsigned char)b[i])) return 0;
    return 1;
}
static inline const EwConsole *ew_console_for_system(const char *system) {
    if (system) for(size_t i=0;i<sizeof(ew_consoles)/sizeof(*ew_consoles);++i)
        if(!strcmp(system,ew_consoles[i].system))return &ew_consoles[i];
    return NULL;
}
static inline const EwConsole *ew_console_for_path(const char *path) {
    if(!path)return NULL;
    const char *slash=strchr(path,'/'),*last=strrchr(path,'/'),*ext=strrchr(path,'.');
    if(!slash||!last||!ext||ext<=last||ext==last+1)return NULL;
    for(size_t i=0;i<sizeof(ew_consoles)/sizeof(*ew_consoles);++i){
        const EwConsole *p=&ew_consoles[i];
        size_t prefix=strlen(p->folder);
        if((size_t)(slash-path)!=prefix||!ew_console_equal(path,p->folder,prefix))continue;
        for(const char *e=p->extensions;*e;){
            const char *end=strchr(e,'|'); size_t n=end?(size_t)(end-e):strlen(e);
            if(strlen(ext)==n&&ew_console_equal(ext,e,n))return p;
            if(!end)break;
            e=end+1;
        }
        return NULL;
    }
    return NULL;
}
#else
static inline const EwConsole *ew_console_for_system(const char *s){(void)s;return NULL;}
static inline const EwConsole *ew_console_for_path(const char *s){(void)s;return NULL;}
#endif
#endif
'''
# All new systems append to stable old tab indices and scan counters.
m=read('main.c')
m=change(m,'#include "rom_scan.h"','#include "rom_scan.h"\n#include "console_platforms.h"')
m=change(m,', "CPS", "NEOGEO"\n#endif\n};',', "CPS", "NEOGEO"\n#define EW_TAB_SYSTEM(i,f,e,m) , #i\n    EW_CONSOLE_PLATFORMS(EW_TAB_SYSTEM)\n#undef EW_TAB_SYSTEM\n#endif\n};')
m=change(m,'    , "cps", "neogeo"\n#endif\n};','    , "cps", "neogeo"\n#define EW_TAB_THEME(i,f,e,m) , f\n    EW_CONSOLE_PLATFORMS(EW_TAB_THEME)\n#undef EW_TAB_THEME\n#endif\n};')
m=change(m,'    {0x15141aff, 0x22202aff, 0x4a3b22ff, 0xf2cc72ff, 0xfffbf0ff, 0xcfc6b2ff}, /* neogeo */','''    {0x15141aff, 0x22202aff, 0x4a3b22ff, 0xf2cc72ff, 0xfffbf0ff, 0xcfc6b2ff}, /* neogeo */
#define EW_TAB_PALETTE(i,f,e,m) {0x101724ff,0x1b2638ff,0x224658ff,0x6cead0ff,0xf4f8ffff,0xb5c6d8ff},
    EW_CONSOLE_PLATFORMS(EW_TAB_PALETTE)
#undef EW_TAB_PALETTE''')
m=change(m,'    } else {\n        /* Neo Geo gold-trimmed 4-button deck */','    } else if (id == 8) {\n        /* Neo Geo gold-trimmed 4-button deck */')
m=change(m,'    }\n#undef PIX','''    } else {
        /* Generic cartridge/handheld badge for newly added systems. */
        PIX(2,4,20,15,ink); PIX(5,6,14,10,cut);
        PIX(7,8,10,5,0x6cead0ff); PIX(6,20,12,2,ink);
    }
#undef PIX''')
m=change(m,'        {M92_SYSTEM, M92_BOOT_DOL, ".zip", NULL,\n         "目前只支持 .zip", "未找到 M92 核心", "M92 preflight", "starting M92 core"},','''        {M92_SYSTEM, M92_BOOT_DOL, ".zip", NULL,
         "目前只支持 .zip", "未找到 M92 核心", "M92 preflight", "starting M92 core"},
#define EW_EXTRA_EMU(i,f,e,m) {#i, DATA_DIR "cores/" f "/boot.dol", ".zip",NULL,"游戏格式不受支持","未找到 " #i " 核心",#i " preflight","starting " #i " core"},
        EW_CONSOLE_PLATFORMS(EW_EXTRA_EMU)
#undef EW_EXTRA_EMU''')
m=change(m,'    const char *ext = strrchr(g->path,\'.\');\n    if (!ext || (strcasecmp(ext,emu->ext) && (!emu->alt_ext || strcasecmp(ext,emu->alt_ext)))) {','''    const char *ext = strrchr(g->path,'.');
    const EwConsole *extra=ew_console_for_system(g->system);
    if (extra ? ew_console_for_path(g->path)!=extra :
        (!ext || (strcasecmp(ext,emu->ext) && (!emu->alt_ext || strcasecmp(ext,emu->alt_ext))))) {''')
m=change(m,'    const size_t read = rom ? fread(header, 1, is_arcade ? sizeof(header) : 1, rom) : 0;','''    const bool zipped = is_arcade || (extra && ext && !strcasecmp(ext,".zip"));
    const size_t read = rom ? fread(header, 1, zipped ? sizeof(header) : 1, rom) : 0;''')
m=change(m,'    if (is_arcade && (read != sizeof(header) || memcmp(header,"PK\\003\\004",sizeof(header)))) {','    if (zipped && (read != sizeof(header) || memcmp(header,"PK\\003\\004",sizeof(header)))) {')
m=change(m,'    if (!is_arcade && !unambiguous_rom(folder, base)) {','    if (!is_arcade && !extra && !unambiguous_rom(folder, base)) {')
m=change(m,'    const enum LaunchMode mode = overridden ? selected_launcher.mode : LAUNCH_SPLIT;','    const enum LaunchMode mode = overridden ? selected_launcher.mode : (extra && extra->full_path ? LAUNCH_PATH : LAUNCH_SPLIT);')
m=change(m,'        , "CPS街机", "Neo Geo"\n#endif','''        , "CPS街机", "Neo Geo"
#define EW_TAB_LABEL(i,f,e,m) , #i
        EW_CONSOLE_PLATFORMS(EW_TAB_LABEL)
#undef EW_TAB_LABEL
#endif''')
m=change(m,'    static const int tab_w[sizeof(tabs) / sizeof(*tabs)] = {48, 42, 46, 48, 50, 50, 82, 74, 84};\n    int tab_x = 38;\n    for (size_t i = 0; i < sizeof(tabs) / sizeof(*tabs); ++i) {\n        const int w = tab_w[i];','''    static const int tab_w[] = {48, 42, 46, 48, 50, 50, 82, 74, 84};
    int tab_x = 38;
    const size_t first_tab=(system_idx/9)*9;
    const size_t last_tab=first_tab+9;
    for (size_t i=first_tab; i<sizeof(tabs)/sizeof(*tabs) && i<last_tab; ++i) {
        const int w = i<sizeof(tab_w)/sizeof(*tab_w)?tab_w[i]:60;''')
m=change(m,'            , "CPS", "Neo Geo"\n#endif','''            , "CPS", "Neo Geo"
#define EW_SCAN_NAME(i,f,e,m) , #i
            EW_CONSOLE_PLATFORMS(EW_SCAN_NAME)
#undef EW_SCAN_NAME
#endif''')
m=change(m,'            const int w = 535 / SCAN_SYSTEMS;\n            const int x = 53 + i * w;\n            const bool active = scan_running && scan_counts.current == i;\n            box(x, 326, w - 4, 45, colors[active ? FOCUS : PANEL]);\n            snprintf(total, sizeof(total), "%s  %zu", names[i], scan_counts.found[i]);\n            label(x + 4, 337, total, 14, colors[active ? EDGE : LIGHT], (unsigned)(w - 8));','''            const int columns=SCAN_SYSTEMS>10?10:SCAN_SYSTEMS;
            const int w=535/columns, x=53+(i%columns)*w;
            const int y=323+(i/columns)*25;
            const bool active=scan_running && scan_counts.current==i;
            box(x,y,w-3,24,colors[active?FOCUS:PANEL]);
            snprintf(total,sizeof(total),"%s %zu",names[i],scan_counts.found[i]);
            label(x+2,y+5,total,11,colors[active?EDGE:LIGHT],(unsigned)(w-5));''')
m=change(m,'    checkpoint("SCAN_COUNTS", status);\n    return added;','''    checkpoint("SCAN_COUNTS", status);
#ifdef EW_UNIFIED_ARCADE
#define EW_COUNT_ONE(i,f,e,m) snprintf(status,sizeof(status),#i "=%zu",scan_counts.found[SCAN_##i]); checkpoint("SCAN_COUNTS",status);
    EW_CONSOLE_PLATFORMS(EW_COUNT_ONE)
#undef EW_COUNT_ONE
#endif
    return added;''')
m=m.replace('已启用 9 机种重绘图标与专属配色','已启用机种图标与专属配色')
h=read('rom_scan.h')
h=change(h,'#include "catalog.h"','#include "catalog.h"\n#include "console_platforms.h"')
h=change(h,'       SCAN_CPS, SCAN_NEOGEO,','''       SCAN_CPS, SCAN_NEOGEO,
#define EW_SCAN_ENUM(i,f,e,m) SCAN_##i,
       EW_CONSOLE_PLATFORMS(EW_SCAN_ENUM)
#undef EW_SCAN_ENUM''')
r=read('rom_scan.c')
r=change(r,'static const char *system_for(const char *path) {\n    const char *ext','''static const char *system_for(const char *path) {
    const EwConsole *extra=ew_console_for_path(path);
    if(extra)return extra->system;
    const char *ext''')
r=change(r,'        , "CPS", "NEOGEO"\n#endif','''        , "CPS", "NEOGEO"
#define EW_SCAN_SYSTEM(i,f,e,m) , #i
        EW_CONSOLE_PLATFORMS(EW_SCAN_SYSTEM)
#undef EW_SCAN_SYSTEM
#endif''')
r=change(r,'const char *system = system_for(name);','const char *system = system_for(relative);')
r=change(r,'const bool readable = ew_arcade_system(system) ?','const bool readable = (ew_arcade_system(system) || (ew_console_for_system(system) && ext && !compare_names(ext,".zip"))) ?')
rp=read('return_policy.c')
rp=change(rp,'#include "return_policy.h"','#include "return_policy.h"\n#include "console_platforms.h"')
rp=change(rp,'!strcmp(system, "CPS") || !strcmp(system, "NEOGEO"));','!strcmp(system, "CPS") || !strcmp(system, "NEOGEO") || ew_console_for_system(system));')
# No CD scanning, no BIOS changes. Source is updated only once all anchor checks pass.
for n,s in [('console_platforms.h',header),('main.c',m),('rom_scan.h',h),('rom_scan.c',r),('return_policy.c',rp)]:write(n,s)
print('Added 12 cartridge platforms')