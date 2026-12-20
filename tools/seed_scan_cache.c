#include "catalog.h"
#include "rom_scan.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static char *slurp(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) return NULL;
    if (fseek(f, 0, SEEK_END)) { fclose(f); return NULL; }
    long n = ftell(f);
    if (n < 0 || fseek(f, 0, SEEK_SET)) { fclose(f); return NULL; }
    char *s = malloc((size_t)n + 1);
    if (!s || fread(s, 1, (size_t)n, f) != (size_t)n) { fclose(f); free(s); return NULL; }
    s[n] = 0;
    fclose(f);
    return s;
}

int main(int argc, char **argv) {
    if (argc != 4) return 2;
    Catalog c={0}, check={0};
    char *base=slurp(argv[1]);
    if (!catalog_load(&c,base)) return 3;
    const size_t added=rom_scan_merge(&c,argv[2]);
    FILE *f=fopen(argv[3],"wb");
    if (!f) return 4;
    const bool ok=catalog_write_cache(f,&c);
    if (fclose(f) || !ok) return 5;
    if (!catalog_load_cache(&check,slurp(argv[3])) || check.count!=c.count) return 6;
    for(size_t i=0;i<c.count;i++)
        if(strcmp(c.games[i].title,check.games[i].title) || strcmp(c.games[i].path,check.games[i].path) ||
            c.games[i].status!=check.games[i].status) return 7;
    printf("Cache validated: %zu entries, %zu newly indexed.\n",c.count,added);
    catalog_free(&c);
    catalog_free(&check);
    return 0;
}
