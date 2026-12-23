#ifndef EW_CONSOLE_PLATFORMS_H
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
