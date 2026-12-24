#ifndef EMU_CATALOG_H
#define EMU_CATALOG_H
#include <stddef.h>
#include <stdbool.h>
#include <stdio.h>

#define CATALOG_MAX 12000
#define CATALOG_MAGIC "EMULATION_WII_V1"

typedef enum { ROM_NO_STATUS, ROM_WII_OK, ROM_UNVERIFIED, ROM_ISSUE } RomStatus;

typedef struct {
    char *system, *title, *edition, *pinyin, *initials, *aliases, *alias_keys, *path;
    RomStatus status;
} Game;

typedef struct {
    char *text;
    Game *games;
    size_t count;
    char *scan_text;
} Catalog;

bool catalog_load(Catalog *out, char *owned_text);
bool catalog_load_cache(Catalog *out, char *owned_text);
bool catalog_write_cache(FILE *stream, const Catalog *c);
bool catalog_write_base(FILE *stream, const Catalog *c);
size_t catalog_remove_path(Catalog *c, const char *path);
void catalog_free(Catalog *c);
size_t catalog_search(const Catalog *c, const char *query, const char *system, size_t *indices);
size_t catalog_filter(const Catalog *c, const char *query, size_t *indices, size_t count);

#endif
