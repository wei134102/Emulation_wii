#include "rom_scan.h"
#include <assert.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv) {
    assert(argc == 2);
    Catalog c = {0};
    assert(rom_scan_merge(&c, argv[1]) == 4);
    size_t hits[4];
    assert(catalog_search(&c, "kov", "PGM", hits) == 3);
    assert(catalog_search(&c, "hack_a", "PGM", hits) == 1);
    const Game *a = &c.games[hits[0]];
    assert(!strcmp(a->path, "pgm/hack_a/kov.zip"));
    assert(strstr(a->title, " [hack_a]") && a->status == ROM_UNVERIFIED);
    assert(catalog_search(&c, "hack_b", "PGM", hits) == 1);
    assert(!strcmp(c.games[hits[0]].path, "pgm/hack_b/kov.zip"));
    assert(catalog_search(&c, "variant", "PSIKYO", hits) == 1);
    assert(strstr(c.games[hits[0]].title, " [variant]"));
    for (size_t i = 0; i < c.count; ++i)
        if (!strcmp(c.games[i].path, "pgm/kov.zip")) assert(!strchr(c.games[i].title, '['));
    FILE *f = tmpfile();
    assert(f && catalog_write_cache(f, &c));
    long n = ftell(f);
    assert(n > 0);
    rewind(f);
    char *data = calloc((size_t)n + 1, 1);
    assert(data && fread(data, 1, (size_t)n, f) == (size_t)n);
    fclose(f);
    Catalog cached;
    assert(catalog_load_cache(&cached, data));
    assert(catalog_search(&cached, "hack_b", "PGM", hits) == 1);
    assert(strstr(cached.games[hits[0]].title, " [hack_b]"));
    catalog_free(&cached);
    catalog_free(&c);
    return 0;
}
