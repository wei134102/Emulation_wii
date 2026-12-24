#include "catalog.h"
#include "title_initials.h"

#include <stdlib.h>
#include <string.h>

static char *split(char **p, char delimiter) {
    char *start = *p;
    if (!start) return NULL;
    char *end = strchr(start, delimiter);
    if (end) *end++ = '\0';
    *p = end;
    return start;
}

static bool load_catalog(Catalog *out, char *text, bool cache) {
    *out = (Catalog){0};
    if (!text) return false;
    char *next = text;
    const char *magic = split(&next, '\n');
    size_t expected = 0;
    if (cache) {
        const char prefix[] = "EWCACHE1\t";
        if (strncmp(magic, prefix, sizeof(prefix) - 1) || !next) goto bad;
        const char *n = magic + sizeof(prefix) - 1;
        if (!*n) goto bad;
        for (; *n; ++n) {
            if (*n < '0' || *n > '9') goto bad;
            expected = 10 * expected + (size_t)(*n - '0');
            if (expected > CATALOG_MAX) goto bad;
        }
    } else if (strcmp(magic, CATALOG_MAGIC) != 0) goto bad;
    size_t capacity = 0, count = 0;
    Game *games = NULL;
    while (next && *next) {
        char *line = split(&next, '\n');
        if (!*line) continue;
        const size_t limits[] = {24, 192, 96, 192, 96, 256, 256, 512};
        if (cache && !next) goto bad_rows;
        char *f[8];
        for (unsigned i = 0; i < 8; ++i) {
            f[i] = split(&line, '\t');
            const size_t cap = cache && (i == 1 || i == 4) ? 512 : limits[i];
            if (!f[i] || strlen(f[i]) >= cap) goto bad_rows;
        }
        RomStatus status = ROM_NO_STATUS;
        if (cache) {
            if (!line || strlen(line) != 1 || *line < '0' || *line > '0' + ROM_ISSUE) goto bad_rows;
            status = (RomStatus)(*line - '0');
            line = NULL;
        }
        if (line || !*f[0] || !*f[1] || !*f[7] || count == CATALOG_MAX) goto bad_rows;
        if (capacity == count) {
            size_t new_cap = capacity ? 2 * capacity : 64;
            if (new_cap > CATALOG_MAX) new_cap = CATALOG_MAX;
            Game *tmp = realloc(games, new_cap * sizeof(*games));
            if (!tmp) goto bad_rows;
            games = tmp;
            capacity = new_cap;
        }
#ifdef EW_UNIFIED_ARCADE
        // Migrate v0.8.4 catalogue/cache rows without changing their paths or manual marks.
        if (!strcmp(f[0], "M92") && !strncmp(f[7], "fbneo_other/", 12)) f[0] = "FBNEO";
#endif
        games[count++] = (Game){f[0], f[1], f[2], f[3], f[4], f[5], f[6], f[7], status};
    }
    if (cache && count != expected) goto bad_rows;
    *out = (Catalog){text, games, count, NULL};
    return true;

bad_rows:
    free(games);
bad:
    free(text);
    return false;
}

bool catalog_load(Catalog *out, char *text) { return load_catalog(out, text, false); }
bool catalog_load_cache(Catalog *out, char *text) { return load_catalog(out, text, true); }

static bool write_catalog(FILE *stream, const Catalog *c, bool cache) {
    if (cache ? fprintf(stream, "EWCACHE1\t%zu\n", c->count) < 0 :
                fputs(CATALOG_MAGIC "\n", stream) < 0) return false;
    for (size_t i = 0; i < c->count; ++i) {
        const Game *g = &c->games[i];
        if (fprintf(stream, "%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s", g->system,
                    g->title, g->edition, g->pinyin, g->initials, g->aliases,
                    g->alias_keys, g->path) < 0) return false;
        if (cache && fprintf(stream, "\t%d", (int)g->status) < 0) return false;
        if (fputc('\n', stream) == EOF) return false;
    }
    return !ferror(stream);
}

bool catalog_write_cache(FILE *stream, const Catalog *c) { return write_catalog(stream, c, true); }
bool catalog_write_base(FILE *stream, const Catalog *c) { return write_catalog(stream, c, false); }

/* FAT treats ASCII case variants as the same path. Never match only a basename. */
static bool same_path(const char *a, const char *b) {
    while (*a && *b) {
        unsigned char x = (unsigned char)*a++, y = (unsigned char)*b++;
        if (x >= 'A' && x <= 'Z') x += 'a' - 'A';
        if (y >= 'A' && y <= 'Z') y += 'a' - 'A';
        if (x != y) return false;
    }
    return !*a && !*b;
}

size_t catalog_remove_path(Catalog *c, const char *path) {
    size_t n = 0, original = c->count;
    for (size_t i = 0; i < original; ++i)
        if (!same_path(c->games[i].path, path)) c->games[n++] = c->games[i];
    c->count = n;
    return original - n;
}

void catalog_free(Catalog *c) {
    free(c->games);
    free(c->text);
    free(c->scan_text);
    *c = (Catalog){0};
}

static char fold(char c) {
    return (c >= 'A' && c <= 'Z') ? (char)(c + ('a' - 'A')) : c;
}

static bool has(const char *field, const char *query) {
    for (; *field; ++field) {
        size_t i = 0;
        while (query[i] && field[i] && fold(query[i]) == fold(field[i])) ++i;
        if (!query[i]) return true;
    }
    return false;
}

static bool ascii_key_char(unsigned char c) {
    return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9');
}

static bool match(const Game *g, const char *query, const char *key) {
    if (!*query) return true;
    if (has(g->title, query) || has(g->aliases, query)) return true;
    if (!*key) return false;
    if (has(g->pinyin, key) || has(g->initials, key) || has(g->alias_keys, key)) return true;
    if (!*g->initials) {
        char fallback[256];
        title_initials(g->title, fallback, sizeof(fallback));
        return has(fallback, key);
    }
    return false;
}

static void make_search_key(const char *query, char *key, size_t cap) {
    size_t n = 0;
    for (const unsigned char *p = (const unsigned char *)query; *p && n + 1 < cap; ++p) {
        if (*p >= 128) { n = 0; break; } // Do not turn a Chinese query into an unrelated ASCII match.
        if (ascii_key_char(*p)) key[n++] = fold((char)*p);
    }
    key[n] = '\0';
}

size_t catalog_search(const Catalog *c, const char *query, const char *system, size_t *indices) {
    char key[128];
    make_search_key(query, key, sizeof(key));

    size_t top = 0;
    for (size_t i = 0; i < c->count; ++i) {
        const Game *g = &c->games[i];
        if ((!system || strcmp(system, g->system) == 0) && match(g, query, key)) indices[top++] = i;
    }
    return top;
}

size_t catalog_filter(const Catalog *c, const char *query, size_t *indices, size_t count) {
    char key[128];
    make_search_key(query, key, sizeof(key));

    size_t top = 0;
    for (size_t i = 0; i < count; ++i) {
        const size_t idx = indices[i];
        if (idx < c->count && match(&c->games[idx], query, key)) indices[top++] = idx;
    }
    return top;
}
