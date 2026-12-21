#include "arcade_route.h"
#include <stddef.h>
#include <string.h>

#define PREFIX "sd:/apps/emulation_wii/cores/"
typedef struct { const char *name; unsigned group; } MameName;
#ifdef EW_UNIFIED_ARCADE
#include "unified_mame_index.h"
#endif
static const ArcadeRoute cps12={"CPS",PREFIX "fbneo_cps12/boot.dol","FBNeo CPS-1 / CPS-2"};
static const ArcadeRoute cps3={"CPS",EW_CPS3_FBA_DOL,"FBA2012 CPS-3 VM"};
static const ArcadeRoute neo={"NEOGEO",PREFIX "fbneo_neogeo/boot.dol","FBNeo Neo Geo"};
static const ArcadeRoute m92={"M92",PREFIX "mame_m92/boot.dol","M92"};

static bool zip(const char *name) {
    const char *p=name;
    while ((*p >= 'a' && *p <= 'z') || (*p >= '0' && *p <= '9') || *p=='_') ++p;
    return p!=name && !strcmp(p,".zip");
}
static const char *after(const char *s,const char *prefix) {
    size_t n=strlen(prefix);
    return !strncmp(s,prefix,n) ? s+n : NULL;
}
static bool m92_set(const char *n) {
    static const char *const names[]={"nbbatman.zip","hook.zip","uccops.zip","gunforc2.zip","inthunt.zip","rtypeleo.zip"};
    for (size_t i=0;i<sizeof(names)/sizeof(*names);++i) if (!strcmp(n,names[i])) return true;
    return false;
}

const ArcadeRoute *ew_arcade_route(const char *relative) {
    if (!relative) return NULL;
    const char *n;
    if ((n=after(relative,"neogeo/"))) return zip(n) && strcmp(n,"neogeo.zip") ? &neo : NULL;
    if ((n=after(relative,"cps/cps1/")) || (n=after(relative,"cps/cps2/"))) return zip(n) ? &cps12 : NULL;
    if ((n=after(relative,"cps/cps3/"))) return zip(n) ? &cps3 : NULL;
    if ((n=after(relative,"mame2003/")) && m92_set(n)) return &m92;
    if ((n=after(relative,"mame2003/M92/"))) return m92_set(n) ? &m92 : NULL;
#ifdef EW_UNIFIED_ARCADE
    if ((n=after(relative,"mame2003plus/")) || (n=after(relative,"mame2003/"))) {
        const char *stem=strchr(n,'/');
        if (!stem || !zip(stem+1)) return NULL;
        size_t a=0,b=sizeof(mame_names)/sizeof(*mame_names);
        while (a<b) {
            size_t middle=a+(b-a)/2;
            int order=strcmp(n,mame_names[middle].name);
            if (order==0) return &mame_routes[mame_names[middle].group];
            if (order<0) b=middle; else a=middle+1;
        }
    }
#endif
    return NULL;
}

bool ew_arcade_system(const char *system) {
    return system && (!strcmp(system,"CPS") || !strcmp(system,"NEOGEO") || !strcmp(system,"M92"));
}

