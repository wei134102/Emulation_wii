#include "catalog.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv) {
    assert(argc == 2);
    FILE *file = fopen(argv[1], "rb");
    assert(file);
    assert(fseek(file, 0, SEEK_END) == 0);
    long size = ftell(file);
    assert(size > 0 && fseek(file, 0, SEEK_SET) == 0);
    char *text = malloc((size_t)size + 1);
    assert(text && fread(text, 1, (size_t)size, file) == (size_t)size);
    fclose(file);
    text[size] = 0;
    Catalog catalog;
    assert(catalog_load(&catalog, text));
    size_t out[6];
    assert(catalog_search(&catalog, "", NULL, out) == 6);
    assert(catalog_search(&catalog, "sed", NULL, out) == 3);
    assert(catalog_search(&catalog, "sai er da", NULL, out) == 3);
    assert(catalog_search(&catalog, "ZELDA", NULL, out) == 3);
    assert(catalog_search(&catalog, "塞尔达", NULL, out) == 3);
    assert(catalog_search(&catalog, "zelda", "GBA", out) == 1);
    assert(strcmp(catalog.games[out[0]].path, "gba/Minish-demo.gba") == 0);
    assert(catalog_search(&catalog, "超级马里奥", NULL, out) == 1);
    assert(catalog_search(&catalog, "chaojimaliao", NULL, out) == 1);
    assert(catalog_search(&catalog, "not found", NULL, out) == 0);
    size_t n = catalog_search(&catalog, "", NULL, out);
    assert(n == 6);
    n = catalog_filter(&catalog, "S", out, n);
    assert(n == catalog_search(&catalog, "S", NULL, out));
    n = catalog_filter(&catalog, "SE", out, n);
    n = catalog_filter(&catalog, "SED", out, n);
    assert(n == 3);
    n = catalog_search(&catalog, "", "GBA", out);
    n = catalog_filter(&catalog, "Z", out, n);
    n = catalog_filter(&catalog, "ZELDA", out, n);
    assert(n == 1 && strcmp(catalog.games[out[0]].path, "gba/Minish-demo.gba") == 0);
    catalog_free(&catalog);
    text = malloc(24);
    assert(text);
    strcpy(text, "EMULATION_WII_V1\nbad");
    assert(!catalog_load(&catalog, text));
    const char valid_cache[] = "EWCACHE1\t1\nPGM\tExample\t\t\t\t\t\tpgm/example.zip\t3\n";
    char *cached = malloc(sizeof valid_cache);
    assert(cached);
    memcpy(cached, valid_cache, sizeof valid_cache);
    assert(catalog_load_cache(&catalog, cached));
    assert(catalog.count == 1 && catalog.games[0].status == ROM_ISSUE);
    assert(strcmp(catalog.games[0].path, "pgm/example.zip") == 0);
    catalog_free(&catalog);
    cached = malloc(sizeof valid_cache);
    assert(cached);
    memcpy(cached, valid_cache, sizeof valid_cache);
    cached[sizeof valid_cache - 2] = 0; // an interrupted write cannot load as a valid cache
    assert(!catalog_load_cache(&catalog, cached));
    cached = malloc(sizeof valid_cache);
    assert(cached);
    memcpy(cached, valid_cache, sizeof valid_cache);
    cached[9] = '2'; // header promises a second row
    assert(!catalog_load_cache(&catalog, cached));
    const char two[] = CATALOG_MAGIC "\nPGM\tA\t\t\t\t\t\tpgm/a/kov.zip\nPGM\tB\t\t\t\t\t\tpgm/b/kov.zip\n";
    text = malloc(sizeof two);
    assert(text);
    memcpy(text, two, sizeof two);
    assert(catalog_load(&catalog, text));
    assert(catalog_remove_path(&catalog, "pgm/A/KOV.zip") == 1);
    assert(catalog.count == 1 && !strcmp(catalog.games[0].path, "pgm/b/kov.zip"));
    assert(catalog_remove_path(&catalog, "pgm/b/kov.zip") == 1 && !catalog.count);
    FILE *empty = tmpfile();
    assert(empty && catalog_write_base(empty, &catalog));
    rewind(empty);
    text = calloc(sizeof CATALOG_MAGIC + 1, 1);
    assert(text && fread(text, 1, sizeof CATALOG_MAGIC, empty) == sizeof CATALOG_MAGIC);
    fclose(empty);
    catalog_free(&catalog);
    assert(catalog_load(&catalog, text) && !catalog.count);
    catalog_free(&catalog);
    puts("Native catalogue/search and cached list integrity passed.");
    return 0;
}
