#include "rom_scan.h"
#include "m92_game.h"
#include "arcade_route.h"
#include "title_initials.h"

#include <dirent.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>

typedef struct {
    char *path;
    const char *system;
    const char *title;
    RomStatus status;
} FoundRom;

static unsigned char fold(unsigned char c) {
    return c >= 'A' && c <= 'Z' ? (unsigned char)(c + ('a' - 'A')) : c;
}

static int compare_names(const char *a, const char *b) {
    for (; *a && fold((unsigned char)*a) == fold((unsigned char)*b); ++a, ++b) {}
    return (int)fold((unsigned char)*a) - (int)fold((unsigned char)*b);
}

static int compare_keys(const void *a, const void *b) {
    return compare_names(*(const char *const *)a, *(const char *const *)b);
}

static int compare_found(const void *a, const void *b) {
    return compare_names(((const FoundRom *)a)->path, ((const FoundRom *)b)->path);
}

static bool valid_name(const char *name) {
    if (!*name || *name == '.') return false;
    for (const unsigned char *p = (const unsigned char *)name; *p; ++p)
        if (*p < 32 || *p == 127 || *p == ':' || *p == '/' || *p == '\\') return false;
    return true;
}

static bool make_absolute(char path[768], const char *root, const char *name) {
    const size_t size = strlen(root);
    const int n = snprintf(path, 768, "%s%s%s", root,
                           size && root[size - 1] == '/' ? "" : "/", name);
    return n > 0 && n < 768;
}

/* GBA compressed cartridges are accepted only below gba/. Do not
 * route arbitrary ZIPs (especially arcade sets) to the cartridge emulator. */
GbaArchive gba_archive_kind(const char *relative) {
    if (!relative || strlen(relative) < 5 || fold(relative[0]) != 'g' ||
        fold(relative[1]) != 'b' || fold(relative[2]) != 'a' || relative[3] != '/')
        return GBA_ARCHIVE_NONE;
    const char *ext = strrchr(relative, '.');
    if (!ext) return GBA_ARCHIVE_NONE;
    if (!compare_names(ext, ".zip")) return GBA_ARCHIVE_ZIP;
    return GBA_ARCHIVE_NONE;
}

static uint16_t read_le16(const unsigned char *p) {
    return (uint16_t)(p[0] | (uint16_t)p[1] << 8);
}
static uint32_t read_le32(const unsigned char *p) {
    return read_le16(p) | (uint32_t)read_le16(p+2) << 16;
}
static bool read_at(FILE *f, long pos, void *buf, size_t n) {
    return pos >= 0 && !fseek(f, pos, SEEK_SET) && fread(buf,1,n,f) == n;
}

/* One plain .gba member, stored or deflated, max 32 MiB. Read directory
 * metadata only; no ROM decompression or persistent buffers in the frontend. */
static bool gba_zip(FILE *f, long bytes) {
    unsigned char end[22], central[46], local[30], name[512], localname[512];
    if (bytes < 22 || !read_at(f, bytes-22, end, sizeof end)) return false;
    long endpos = bytes-22;
    if (memcmp(end, "PK\005\006", 4) || read_le16(end+20)) {
        /* ZIP comments are uncommon; bound the fallback to the spec's 64 KiB. */
        const size_t tail = (size_t)(bytes > 65557 ? 65557 : bytes);
        unsigned char *buf = malloc(tail);
        if (!buf) return false;
        bool ok = false;
        if (read_at(f, bytes-(long)tail, buf, tail))
            for (long i=(long)tail-22; i>=0; --i)
                if (!memcmp(buf+i,"PK\005\006",4) && (size_t)i+22+read_le16(buf+i+20)==tail) {
                    memcpy(end,buf+i,22);endpos=bytes-(long)tail+i;ok=true;break;
                }
        free(buf);
        if (!ok) return false;
    }
    if (read_le16(end+4) || read_le16(end+6) || read_le16(end+8)!=1 || read_le16(end+10)!=1)
        return false;
    const uint32_t dirsize=read_le32(end+12), diroff=read_le32(end+16);
    if (dirsize<46 || (uint64_t)diroff+dirsize!=(uint64_t)endpos ||
        !read_at(f,(long)diroff,central,sizeof central) || memcmp(central,"PK\001\002",4)) return false;
    const unsigned flags=read_le16(central+8), method=read_le16(central+10);
    const uint32_t packed=read_le32(central+20), raw=read_le32(central+24);
    const unsigned n=read_le16(central+28), extra=read_le16(central+30), comment=read_le16(central+32);
    if ((flags & 1u) || (method!=0 && method!=8) || !packed || !raw || raw>32u*1024u*1024u ||
        (method==0 && packed!=raw) || n<5 || n>=sizeof name ||
        46u+n+extra+comment!=dirsize || read_le16(central+34) || read_le32(central+42) ||
        !read_at(f,(long)diroff+46,name,n) || memchr(name,0,n)) return false;
    name[n]=0;
    if (compare_names((char *)name+n-4,".gba")) return false;
    if (!read_at(f,0,local,sizeof local) || memcmp(local,"PK\003\004",4) ||
        read_le16(local+6)!=flags || read_le16(local+8)!=method || read_le16(local+26)!=n ||
        !read_at(f,30,localname,n) || memcmp(name,localname,n)) return false;
    return 30ull+n+read_le16(local+28)+packed<=diroff;
}

bool gba_archive_valid(const char *absolute, GbaArchive kind) {
    FILE *f = fopen(absolute, "rb");
    if (!f) return false;
    long bytes = !fseek(f,0,SEEK_END) ? ftell(f) : -1;
    bool ok = false;
    if (kind == GBA_ARCHIVE_ZIP && bytes > 0) ok=gba_zip(f,bytes);
    fclose(f);
    return ok;
}

static const char *system_for(const char *path) {
    const EwConsole *extra=ew_console_for_path(path);
    if(extra)return extra->system;
    const char *ext = strrchr(path, '.');
    if (!ext) return NULL;
    if (!compare_names(ext, ".nes")) return "FC";
    if (!compare_names(ext, ".sfc") || !compare_names(ext, ".smc")) return "SFC";
    if (!compare_names(ext, ".gba") || gba_archive_kind(path)) return "GBA";
    return NULL;
}

typedef struct {
    const char *name, *title;
    long bytes, central;
    uint32_t crc;
    RomStatus status;
    const char *parent;
} VerifiedZip;

#ifdef EW_PSIKYO_TEST_INDEX
#include <psikyo-test-index.h>
#else
#include "psikyo_verified.h"
#endif

#ifdef EW_PSIKYO_TEST_INDEX
#include <pgm-test-index.h>
#else
#include "pgm_verified.h"
#endif

// Only the tested archive directory is fingerprinted; actual members are validated by FBNeo.
static bool same_zip(const VerifiedZip *z, const char *absolute, long size) {
    if (z->bytes <= 0 || size != z->bytes) return false;
    FILE *file = fopen(absolute, "rb");
    if (!file) return false;
    bool ok = !fseek(file, z->central, SEEK_SET);
    unsigned char buf[1024];
    uint32_t crc = 0xffffffffu;
    for (long left = z->bytes - z->central; ok && left; ) {
        size_t n = left > (long)sizeof(buf) ? sizeof(buf) : (size_t)left;
        ok = fread(buf, 1, n, file) == n;
        if (!ok) break;
        for (size_t j = 0; j < n; ++j) {
            crc ^= buf[j];
            for (unsigned bit = 0; bit < 8; ++bit)
                crc = (crc >> 1) ^ ((crc & 1u) ? 0xedb88320u : 0);
        }
        left -= (long)n;
    }
    fclose(file);
    return ok && (crc ^ 0xffffffffu) == z->crc;
}

static const VerifiedZip *lookup_zip(const VerifiedZip *table, size_t count, const char *name) {
    for (size_t i = 0; i < count; ++i)
        if (!strcmp(name, table[i].name)) return &table[i];
    return NULL;
}

#define ARRAY_COUNT(a) (sizeof(a) / sizeof(*(a)))

static bool zip_beside(const char *absolute, const VerifiedZip *z) {
    if (!z) return false;
    const char *base = strrchr(absolute, '/');
    if (!base) return false;
    char path[768];
    const int n = snprintf(path, sizeof(path), "%.*s/%s", (int)(base-absolute), absolute, z->name);
    struct stat st;
    return n > 0 && (size_t)n < sizeof(path) && !stat(path, &st) &&
        S_ISREG(st.st_mode) && same_zip(z, path, st.st_size);
}

#define M92_ZIP(path, title, alias, keys) {path, title, 0, 0, 0, ROM_UNVERIFIED, ""},
static const VerifiedZip m92_zips[] = {M92_GAMES(M92_ZIP)};
#undef M92_ZIP

typedef struct { char *alias, *keys; } M92Search;
#define M92_SEARCH(path, title, alias, keys) {alias, keys},
static const M92Search m92_search[] = {M92_GAMES(M92_SEARCH)};
#undef M92_SEARCH

static const VerifiedZip *match_arcade(const char *relative, const char *absolute, long size,
                                        const char **system, RomStatus *status) {
    const char *base = strrchr(relative, '/');
    if (!base) return NULL;
    const VerifiedZip *m92 = lookup_zip(m92_zips, ARRAY_COUNT(m92_zips), relative);
    if (m92) {
        *system = M92_SYSTEM;
        *status = ROM_UNVERIFIED;
        return m92;
    }
    bool pgm = !strncmp(relative, "pgm/", 4) || !strncmp(relative, "pgm_batch_test/", 15);
    if (!pgm && strncmp(relative, "psikyo/", 7)) return NULL;
    const VerifiedZip *entry = pgm ? lookup_zip(pgm_verified, ARRAY_COUNT(pgm_verified), base + 1) :
        lookup_zip(psikyo_verified, ARRAY_COUNT(psikyo_verified), base + 1);
    if (!entry) return NULL;
    *system = pgm ? "PGM" : "PSIKYO";
    *status = entry->status;
    // An unknown package or missing launch dependency cannot receive a green result.
    if (*status != ROM_UNVERIFIED && !same_zip(entry, absolute, size)) *status = ROM_UNVERIFIED;
    if (pgm && *status == ROM_WII_OK &&
        (!zip_beside(absolute, &pgm_bios) || (*entry->parent &&
         !zip_beside(absolute, lookup_zip(pgm_verified, ARRAY_COUNT(pgm_verified), entry->parent)))))
        *status = ROM_UNVERIFIED;
    return entry;
}

static const char *basename_of(const char *relative) {
    const char *p = strrchr(relative, '/');
    return p ? p + 1 : relative;
}

static size_t base_name_length(const FoundRom *rom) {
    if (rom->title) return strlen(rom->title);
    const char *base = basename_of(rom->path);
    return (size_t)(strrchr(base, '.') - base);
}

/* The variant identity stays the complete ROM path. Add a readable directory
 * label only to newly scanned PGM/Psikyo titles; never rename the ZIP. */
static size_t variant_folder(const FoundRom *rom, const char **start) {
    if (!rom->title || (strcmp(rom->system, "PGM") && strcmp(rom->system, "PSIKYO")))
        return 0;
    const char *first = strchr(rom->path, '/');
    const char *last = strrchr(rom->path, '/');
    if (!first || first == last) return 0;
    *start = first + 1;
    size_t n = (size_t)(last - *start);
    const size_t base = base_name_length(rom);
    /* Cache title is limited to 511 UTF-8 bytes including the suffix. */
    if (base >= 508) return 0;
    const size_t limit = 508 - base;
    if (n > limit) {
        n = limit;
        while (n && ((unsigned char)(*start)[n] & 0xc0) == 0x80) --n;
    }
    return n;
}

static size_t name_length(const FoundRom *rom) {
    const char *folder = NULL;
    size_t n = variant_folder(rom, &folder);
    return base_name_length(rom) + (n ? n + 3 : 0);
}

static void scan_title(const FoundRom *rom, char *title) {
    const char *base = rom->title ? rom->title : basename_of(rom->path);
    size_t len = base_name_length(rom);
    memcpy(title, base, len);
    const char *folder = NULL;
    const size_t n = variant_folder(rom, &folder);
    if (n) {
        memcpy(title + len, " [", 2);
        memcpy(title + len + 2, folder, n);
        len += n + 2;
        title[len++] = ']';
    }
    title[len] = 0;
}

enum { MAX_SCAN_DEPTH = 5, MAX_SCAN_ENTRIES = 48000, MAX_SCAN_DIRS = 1024 };
typedef struct {
    const char *root;
    const char **keys;
    size_t key_count, limit, count, capacity, entries, dirs;
    FoundRom *found;
    RomScanProgress progress;
    RomScanReport report;
} Scan;

static void recognized(Scan *s, const char *system) {
    if (!s->report) return;
    const char *const names[] = {"FC", "SFC", "GBA", "PGM", "PSIKYO", M92_SYSTEM
#ifdef EW_UNIFIED_ARCADE
        , "FBNEO", "CPS", "NEOGEO"
#define EW_SCAN_SYSTEM(i,f,e,m) , #i
        EW_CONSOLE_PLATFORMS(EW_SCAN_SYSTEM)
#undef EW_SCAN_SYSTEM
#endif
    };
    for (int i = 0; i < SCAN_SYSTEMS; ++i) {
        if (strcmp(system, names[i])) continue;
        ++s->progress.found[i];
        s->progress.current = i;
        break;
    }
}

// For the two PGM roots, keep one visible row for a verified-identical ZIP.
static bool duplicate_pgm(const Scan *scan, const char *relative, const char *absolute,
                          long size, const VerifiedZip *entry) {
    const bool batch = !strncmp(relative, "pgm_batch_test/", 15);
    const char *tail = relative + (batch ? 15 : 4);
    if (strchr(tail, '/') || !same_zip(entry, absolute, size)) return false;
    char other[128], path[768];
    if (snprintf(other, sizeof(other), "%s%s", batch ? "pgm/" : "pgm_batch_test/", entry->name) >= (int)sizeof(other) ||
        !make_absolute(path, scan->root, other)) return false;
    struct stat st;
    if (stat(path, &st) || !S_ISREG(st.st_mode) || !same_zip(entry, path, st.st_size)) return false;
    const char *key = other;
    return batch || (scan->key_count && bsearch(&key, scan->keys, scan->key_count, sizeof(*scan->keys), compare_keys));
}

#ifdef EW_UNIFIED_ARCADE
/* A dedicated M92 copy wins only if both on-disk ZIPs are byte-identical. */
static bool duplicate_m92(const Scan *s,const char *rel,const char *absolute,long size) {
    if (strncmp(rel,"mame2003plus/Core",17) && strncmp(rel,"mame2003/Core",13)) return false;
    const char *name=strrchr(rel,'/');
    if (!name || !*++name) return false;
    char candidate[128],path[768];
    if (snprintf(candidate,sizeof(candidate),"mame2003/%s",name)>=(int)sizeof(candidate)
        || !ew_arcade_route(candidate) || !make_absolute(path,s->root,candidate)) return false;
    struct stat st;
    if (stat(path,&st) || !S_ISREG(st.st_mode) || st.st_size!=size) return false;
    FILE *a=fopen(path,"rb"), *b=fopen(absolute,"rb");
    bool same=a && b;
    unsigned char x[4096],y[4096];
    for (long left=size; same && left;) {
        size_t n=left>(long)sizeof(x)?sizeof(x):(size_t)left;
        same=fread(x,1,n,a)==n && fread(y,1,n,b)==n && !memcmp(x,y,n);
        left-=(long)n;
    }
    if (a) fclose(a);
    if (b) fclose(b);
    return same;
}
#endif

static bool collect(Scan *s, const char *folder, unsigned depth) {
    if (depth > MAX_SCAN_DEPTH || s->dirs >= MAX_SCAN_DIRS) return true;
    char absolute[768], relative[512];
    if (!make_absolute(absolute, s->root, folder)) return true;
    DIR *dir = opendir(absolute);
    if (!dir) return false;
    ++s->dirs;
    bool ok = true;
    struct dirent *ent;
    while (s->count < s->limit && s->entries < MAX_SCAN_ENTRIES && (ent = readdir(dir))) {
        ++s->entries;
        if (s->report && !(s->entries & 7u)) {
            s->progress.entries = s->entries;
            s->report(&s->progress);
        }
        const char *name = ent->d_name;
        if (!valid_name(name)) continue;
#if defined(DT_LNK) && !defined(GEKKO) && !defined(_WIN32)
        if (ent->d_type == DT_LNK) continue;
#endif
        const int n = snprintf(relative, sizeof(relative), "%s%s%s", folder, *folder ? "/" : "", name);
        if (n <= 0 || (size_t)n >= sizeof(relative) || !make_absolute(absolute, s->root, relative)) continue;
        struct stat info;
        if (stat(absolute, &info)) {
            if (errno == ENOENT || errno == ENOTDIR) continue;
            ok = false;
            break;
        }
        if (S_ISDIR(info.st_mode)) {
            if (!collect(s, relative, depth + 1)) { ok = false; break; }
            continue;
        }
        if (!S_ISREG(info.st_mode) || info.st_size <= 0) continue;
        const char *system = system_for(relative);
        const GbaArchive gba = gba_archive_kind(relative);
        if (gba && !gba_archive_valid(absolute, gba)) continue;
        const char *ext = strrchr(name, '.');
        const VerifiedZip *entry = NULL;
        RomStatus status = ROM_NO_STATUS;
        if (!system && ext && !compare_names(ext, ".zip")) {
            entry = match_arcade(relative, absolute, info.st_size, &system, &status);
#ifdef EW_UNIFIED_ARCADE
            const ArcadeRoute *route = system ? NULL : ew_arcade_route(relative);
            if (route) { system=route->system; status=ROM_UNVERIFIED; }
#endif
        }
        if (!system) continue;
#ifdef EW_UNIFIED_ARCADE
        if (!strcmp(system,M92_SYSTEM) && duplicate_m92(s,relative,absolute,info.st_size)) continue;
#endif
        if (entry && !strcmp(system, "PGM") && duplicate_pgm(s, relative, absolute, info.st_size, entry)) continue;
        const char *key = relative;
        if (s->key_count && bsearch(&key, s->keys, s->key_count, sizeof(*s->keys), compare_keys)) {
            recognized(s, system);
            continue;
        }
        FILE *f = fopen(absolute, "rb");
        if (!f) continue;
        unsigned char signature[4];
        const bool readable = (ew_arcade_system(system) || (ew_console_for_system(system) && ext && !compare_names(ext,".zip"))) ?
            fread(signature, 1, sizeof(signature), f) == sizeof(signature) &&
            !memcmp(signature, "PK\003\004", sizeof(signature)) : fgetc(f) != EOF;
        fclose(f);
        if (!readable) continue;
        recognized(s, system);

        if (s->count == s->capacity) {
            size_t capacity = s->capacity ? s->capacity * 2 : 32;
            if (capacity > s->limit) capacity = s->limit;
            FoundRom *found = realloc(s->found, capacity * sizeof(*found));
            if (!found) { ok = false; break; }
            s->found = found;
            s->capacity = capacity;
        }
        char *copy = malloc((size_t)n + 1);
        if (!copy) { ok = false; break; }
        memcpy(copy, relative, (size_t)n + 1);
        s->found[s->count++] = (FoundRom){copy, system, entry ? entry->title : NULL,
                                             status};
    }
    closedir(dir);
    return ok;
}

/* The base catalogue is a title/metadata database, not proof a ROM exists.
 * Filter only the working list; never rewrite the metadata database on disk. */
static bool prune_missing(Catalog *catalog, const char *root, size_t *removed) {
    DIR *dir = opendir(root);
    if (!dir) return false;
    closedir(dir);
    if (!catalog->count) return true;
    unsigned char *keep = malloc(catalog->count);
    if (!keep) return false;
    for (size_t i = 0; i < catalog->count; ++i) {
        char path[768];
        struct stat st;
        keep[i] = 0;
        if (!make_absolute(path, root, catalog->games[i].path)) {
            free(keep);
            return false;
        }
        if (!stat(path, &st)) {
            keep[i] = S_ISREG(st.st_mode) && st.st_size > 0;
            const GbaArchive gba = gba_archive_kind(catalog->games[i].path);
            if (keep[i] && gba) keep[i] = gba_archive_valid(path, gba);
        }
        else if (errno != ENOENT && errno != ENOTDIR) {
            free(keep);
            return false;
        }
    }
    size_t n = 0;
    for (size_t i = 0; i < catalog->count; ++i)
        if (keep[i]) catalog->games[n++] = catalog->games[i];
    free(keep);
    *removed = catalog->count - n;
    catalog->count = n;
    return true;
}

size_t rom_scan_merge_progress(Catalog *catalog, const char *rom_root, RomScanReport report) {
    RomScanProgress progress = {.current = -1};
    if (!catalog || !rom_root || !*rom_root || catalog->scan_text ||
        !prune_missing(catalog, rom_root, &progress.removed)) {
        progress.failed = true;
        if (report) report(&progress);
        return 0;
    }
    const char **keys = catalog->count ? malloc(catalog->count * sizeof(*keys)) : NULL;
    if (catalog->count && !keys) {
        progress.failed = true;
        if (report) report(&progress);
        return 0;
    }
    for (size_t i = 0; i < catalog->count; ++i) {
        keys[i] = catalog->games[i].path;
        if (!strcmp(catalog->games[i].system, "PSIKYO") || !strcmp(catalog->games[i].system, "PGM") ||
            !strcmp(catalog->games[i].system, M92_SYSTEM)) {
            char path[768];
            struct stat info;
            catalog->games[i].status = ROM_UNVERIFIED;
            if (make_absolute(path, rom_root, keys[i]) && !stat(path, &info) && S_ISREG(info.st_mode)) {
                const char *system = NULL;
                RomStatus status = ROM_UNVERIFIED;
                if (match_arcade(keys[i], path, info.st_size, &system, &status))
                    catalog->games[i].status = status;
            }
        }
        const char *system = system_for(keys[i]);
        if (system) catalog->games[i].system = (char *)system;
    }
    if (catalog->count) qsort(keys, catalog->count, sizeof(*keys), compare_keys);

    Scan scan = { .root = rom_root, .keys = keys, .key_count = catalog->count,
                  .limit = CATALOG_MAX - catalog->count, .progress = progress, .report = report };
    if (report) report(&scan.progress);
    const bool collected = collect(&scan, "", 0);
    scan.progress.entries = scan.entries;
    scan.progress.failed = !collected;
    scan.progress.truncated = scan.count >= scan.limit || scan.entries >= MAX_SCAN_ENTRIES || scan.dirs >= MAX_SCAN_DIRS;
    FoundRom *found = scan.found;
    const size_t count = scan.count;
    size_t added = 0;
    if (!count) goto done;
    qsort(found, count, sizeof(*found), compare_found);
    size_t bytes = 0, unique = 0;
    for (size_t i = 0; i < count; ++i) {
        if (i && !compare_names(found[i - 1].path, found[i].path)) continue;
        bytes += strlen(found[i].path) + 1 + 2 * (name_length(&found[i]) + 1);
        if (found[i].title) bytes += strlen(basename_of(found[i].path)) + 1;
        ++unique;
    }
    // Allocate backing storage before extending the authoritative catalogue.
    char *storage = malloc(bytes);
    if (!storage) { scan.progress.failed = true; goto done; }
    Game *games = realloc(catalog->games, (catalog->count + unique) * sizeof(*games));
    if (!games) { free(storage); scan.progress.failed = true; goto done; }
    catalog->games = games;
    catalog->scan_text = storage;
    for (size_t i = 0; i < count; ++i) {
        const char *rel = found[i].path;
        if (i && !compare_names(found[i - 1].path, rel)) continue;
        const size_t title_len = name_length(&found[i]);
        const size_t path_len = strlen(rel) + 1;
        char *path = storage;
        memcpy(path, rel, path_len);
        storage += path_len;
        char *title = storage;
        scan_title(&found[i], title);
        storage += title_len + 1;
        char *key = storage;
        storage += title_initials(title, key, title_len + 1) + 1;
        char *empty = storage - 1;
        char *short_name = empty;
        if (found[i].title) {
            const char *name = basename_of(rel);
            const size_t n = (size_t)(strrchr(name, '.') - name);
            short_name = storage;
            memcpy(short_name, name, n);
            short_name[n] = 0;
            storage += n + 1;
        }
        const VerifiedZip *m92 = !strcmp(found[i].system, M92_SYSTEM) ?
            lookup_zip(m92_zips, ARRAY_COUNT(m92_zips), rel) : NULL;
        catalog->games[catalog->count++] = (Game){(char *)found[i].system, title, empty,
                                                empty, key, m92 ? m92_search[m92 - m92_zips].alias : short_name,
                                                m92 ? m92_search[m92 - m92_zips].keys : short_name, path, found[i].status};
        ++added;
    }
done:
    if (report) report(&scan.progress);
    for (size_t i = 0; i < count; ++i) free(found[i].path);
    free(found);
    free(keys);
    return added;
}


/* Only the selected regular game file, never an arbitrary metadata path,
 * directory, companion ZIP, or shared BIOS. Wii FAT has no symbolic links. */
RomDeleteResult rom_delete_file(const char *rom_root, const Game *game) {
    if (!rom_root || !*rom_root || !game || !game->path || !*game->path)
        return ROM_DELETE_BLOCKED;
    const char *p = game->path;
    while (*p) {
        const char *start = p;
        while (*p && *p != '/') {
            if ((unsigned char)*p < 32 || (unsigned char)*p == 127 || *p == ':' || *p == '\\')
                return ROM_DELETE_BLOCKED;
            ++p;
        }
        if (p == start || *start == '.') return ROM_DELETE_BLOCKED;
        if (*p && !*++p) return ROM_DELETE_BLOCKED;
    }
    const char *name = basename_of(game->path);
    const char *ext = strrchr(name, '.');
    if (!ext) return ROM_DELETE_BLOCKED;
    const char *const reserved[] = {"pgm.zip", "pgm2.zip", "neogeo.zip", "neocd.zip", "qsound.zip", "qsound_hle.zip", "cchip.zip", "isgsm.zip", "skns.zip", "konamigx.zip", "decocass.zip", "stvbios.zip", "awbios.zip", "naomi.zip"};
    for (size_t i = 0; i < ARRAY_COUNT(reserved); ++i)
        if (!compare_names(name, reserved[i])) return ROM_DELETE_BLOCKED;
    const char *console = system_for(game->path);
    if (!(console && !strcmp(console, game->system)) &&
        !((ew_arcade_system(game->system) || !strcmp(game->system, "PGM") ||
           !strcmp(game->system, "PSIKYO")) && !compare_names(ext, ".zip")))
        return ROM_DELETE_BLOCKED;
    DIR *root = opendir(rom_root);
    if (!root) return ROM_DELETE_ERROR;
    closedir(root);
    char absolute[768];
    struct stat info;
    if (!make_absolute(absolute, rom_root, game->path)) return ROM_DELETE_BLOCKED;
    if (stat(absolute, &info))
        return errno == ENOENT || errno == ENOTDIR ? ROM_DELETE_ABSENT : ROM_DELETE_ERROR;
    if (!S_ISREG(info.st_mode)) return ROM_DELETE_BLOCKED;
    return remove(absolute) == 0 ? ROM_DELETE_DONE : ROM_DELETE_ERROR;
}

size_t rom_scan_merge(Catalog *catalog, const char *rom_root) {
    return rom_scan_merge_progress(catalog, rom_root, NULL);
}
