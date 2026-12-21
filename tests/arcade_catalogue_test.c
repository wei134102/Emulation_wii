#include "arcade_route.h"
#include "catalog.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int argc,char **argv) {
    if (argc!=2) return 2;
    FILE *f=fopen(argv[1],"rb");
    if (!f || fseek(f,0,SEEK_END)) return 3;
    long n=ftell(f);
    if(n<=0 || fseek(f,0,SEEK_SET)) return 4;
    char *buf=malloc((size_t)n+1);
    if(!buf || fread(buf,1,(size_t)n,f)!=(size_t)n) return 5;
    fclose(f); buf[n]=0;
    Catalog c;
    if(!catalog_load(&c,buf)) { fprintf(stderr,"catalogue parser rejected %s\n",argv[1]); return 6; }
    size_t routed=0;
    for(size_t i=0;i<c.count;++i) {
        Game *g=c.games+i;
        if (!ew_arcade_system(g->system)) continue;
        const ArcadeRoute *route=ew_arcade_route(g->path);
        if(!route || strcmp(route->system,g->system)) {
            fprintf(stderr,"no exact route: %s %s\n",g->system,g->path);
            return 7;
        }
        ++routed;
    }
    printf("Catalogue: %zu rows, %zu resolved arcade titles\n",c.count,routed);
    catalog_free(&c);
    return 0;
}

