#include "launcher_config.h"
#include <stddef.h>
#include <string.h>

static bool safe_dol(const char *path, size_t len) {
    const char prefix[] = "sd:/apps/";
    if (len <= sizeof(prefix) + 5 || len >= sizeof(((LaunchOverride *)0)->dol) ||
        memcmp(path,prefix,sizeof(prefix)-1) || memcmp(path+len-4,".dol",4)) return false;
    const char *start = path+sizeof(prefix)-1;
    size_t dirs = 0;
    for (const char *p=start;p<path+len;++p) {
        const char c=*p;
        if (c=='/') {
            if (p==start || *start=='.') return false;
            start=p+1;
            ++dirs;
        } else if (!((c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||
                      c=='_'||c=='-'||c=='.')) return false;
    }
    return dirs>0 && *start!='.';
}

bool launch_override(const char *text,const char *system,LaunchOverride *out) {
    if(!text||!system||!*system||!out) return false;
    if (!strncmp(text, "\xEF\xBB\xBF", 3)) text+=3;
    const size_t count=strlen(system);
    bool found=false;
    for(const char *p=text; *p;) {
        const char *end=strchr(p,'\n');
        if(!end) end=p+strlen(p);
        size_t n=(size_t)(end-p);
        while(n&&(p[n-1]=='\r'||p[n-1]==' '||p[n-1]=='\t')) --n;
        while(n&&(*p==' '||*p=='\t')) {++p;--n;}
        if(n>count+1 && !memcmp(p,system,count) && p[count]=='=') {
            if(found) return false; // duplicate definitions are ambiguous
            const char *value=p+count+1;
            const size_t rem=n-count-1;
            const char *separator=memchr(value,'|',rem);
            if(!separator||!safe_dol(value,(size_t)(separator-value))) return false;
            const size_t mode_len=rem-(size_t)(separator-value)-1;
            const char *mode=separator+1;
            if(mode_len==5 && !memcmp(mode,"split",5)) out->mode=LAUNCH_SPLIT;
            else if(mode_len==4 && !memcmp(mode,"path",4)) out->mode=LAUNCH_PATH;
            else if(mode_len==4 && !memcmp(mode,"menu",4)) out->mode=LAUNCH_MENU;
            else return false;
            memcpy(out->dol,value,(size_t)(separator-value));
            out->dol[separator-value]=0;
            found=true;
        }
        p=*end ? end+1 : end;
    }
    return found;
}

enum LaunchScope launch_for_game(const char *text,const char *system,const char *rom,LaunchOverride *out) {
    char key[516];
    if (rom && *rom && strlen(rom)<=sizeof(key)-5) {
        memcpy(key,"ROM ",4);
        strcpy(key+4,rom);
        if (launch_override(text,key,out)) return LAUNCH_GAME;
    }
    return launch_override(text,system,out) ? LAUNCH_PLATFORM : LAUNCH_DEFAULT;
}
