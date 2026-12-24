#include <errno.h>
#include <fat.h>
#include <dirent.h>
#include <gccore.h>
#include <ogc/conf.h>
#include <ogc/lwp_watchdog.h>
#include <grrlib.h>
#include <wiiuse/wpad.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/stat.h>
#include <wchar.h>

#include "catalog.h"
#include "arcade_marks.h"
#include "arcade_route.h"
#include "rom_scan.h"
#include "console_platforms.h"
#include "m92_game.h"
#include "launcher_config.h"
#include "assets.h"
#include "navigation.h"
#include "text_fit.h"
#include "diag.h"
#include "chain.h"
#include "user_lists.h"
#ifdef EW_CHANNEL_SCAN_TEST
#include "channel_candidates.h"
#include <malloc.h>
#include <ogc/es.h>
#define CHANNEL_RECORD DATA_DIR "return-candidate.txt"
#endif
#ifdef EW_RETURN_HANDOFF
#include "return_policy.h"
#include "m92_return_arg.h"
#include <ogc/ios.h>
#define RETURN_DISABLED_FILE DATA_DIR "return-disabled.flag"
#endif

#if defined(EW_SD_LAYOUT)
#include "hardware_test_paths.h"
#define DATA_DIR EW_HW_TEST_DIR
#define PGM_BOOT_DOL DATA_DIR "cores/fbneo_pgm/boot.dol"
#define FC_BOOT_DOL DATA_DIR "cores/fc/boot.dol"
#define SFC_BOOT_DOL DATA_DIR "cores/sfc/boot.dol"
#define GBA_BOOT_DOL DATA_DIR "cores/gba/boot.dol"
#define PSIKYO_BOOT_DOL DATA_DIR "cores/fbneo_psikyo/boot.dol"
#else
#define FC_BOOT_DOL "sd:/apps/fceugx/boot.dol"
#define SFC_BOOT_DOL "sd:/apps/snes9xgx/boot.dol"
#define GBA_BOOT_DOL "sd:/apps/vbagx/boot.dol"
#define PSIKYO_BOOT_DOL "sd:/apps/ew_fbneo_psikyo/boot.dol"
#endif

#if defined(EW_SD_LAYOUT)
/* Paths are defined above. */
#elif defined(EW_HARDWARE_RETURN_TEST)
#include "hardware_test_paths.h"
#define DATA_DIR EW_HW_TEST_DIR
#define PGM_BOOT_DOL "sd:/apps/ew_fbneo_pgm_multi_batch/boot.dol"
#elif defined(EW_INPUT_SCAN_TEST)
#define DATA_DIR "sd:/apps/emulation_wii_input_test/"
#define PGM_BOOT_DOL "sd:/apps/ew_fbneo_pgm_multi_batch/boot.dol"
#elif defined(EW_PGM_BATCH_TEST)
#define DATA_DIR "sd:/apps/emulation_wii_pgm_test/"
#define PGM_BOOT_DOL "sd:/apps/ew_fbneo_pgm_multi_batch/boot.dol"
#else
#define DATA_DIR "sd:/apps/emulation_wii/"
#define PGM_BOOT_DOL DATA_DIR "cores/fbalpha2012_pgm_libretro_wii.dol"
#endif
#define ROM_ROOT "sd:/roms/"
#define SCAN_MANUAL DATA_DIR "scan-manual.flag"
#define ARCADE_MARK_FILE DATA_DIR "arcade-status.tsv"
#define ARCADE_MARK_TEMP DATA_DIR "arcade-status.tmp"
#define ARCADE_MARK_BACKUP DATA_DIR "arcade-status.bak"
#define FAV_FILE DATA_DIR "favorites.tsv"
#define FAV_TEMP DATA_DIR "favorites.tmp"
#define FAV_BACKUP DATA_DIR "favorites.bak"
#define RECENT_FILE DATA_DIR "recent.tsv"
#define RECENT_TEMP DATA_DIR "recent.tmp"
#define RECENT_BACKUP DATA_DIR "recent.bak"
#ifdef EW_UNIFIED_ARCADE
#define SCAN_CACHE DATA_DIR "scan-cache-v2.tsv"
#define SCAN_CACHE_PREV DATA_DIR "scan-cache-v2.bak"
#else
#define SCAN_CACHE DATA_DIR "scan-cache.tsv"
#define SCAN_CACHE_PREV DATA_DIR "scan-cache.bak"
#endif
#define SCAN_CACHE_TEMP DATA_DIR "scan-cache.tmp"
#define BASE_CATALOG DATA_DIR "catalog.tsv"
#define BASE_TEMP DATA_DIR "catalog-delete.tmp"
#define BASE_BACKUP DATA_DIR "catalog-delete.bak"
#define TEXT_LIMIT (12u * 1024u * 1024u)
#define FONT_LIMIT (16u * 1024u * 1024u)
#define ROWS 6
#define INFO_LIMIT 4096
#define INFO_PAGE_LINES 5
#define INFO_WIDTH 305
#define INFO_SIZE 16
#define INFO_MAX_LINE 96
#define COVER_W 160
#define COVER_H 208
#define BACK_W 320
#define BACK_H 240
enum { BG, PANEL, FOCUS, EDGE, LIGHT, MUTED, COLOR_COUNT };
static const u32 default_colors[COLOR_COUNT] = {
    0x111b29ff, 0x233449ff, 0x295665ff, 0x7ee4cbff, 0xf5faffff, 0xb9cdd9ff
};
static const u32 rack_colors[COLOR_COUNT] = {
    0x101723ff, 0x202e3fff, 0x394354ff, 0xffd477ff, 0xf6eee0ff, 0xbcc7d4ff
};
static u32 colors[COLOR_COUNT];
static GRRLIB_texImg *cover, *backdrop, *theme_logo;
#define LOGO_W 128
#define LOGO_H 48
#define CUSTOM_THEME_DIR DATA_DIR "themes/custom/"
#define GALLERY_THEME_DIR DATA_DIR "themes/gallery/"
enum { THEME_DEFAULT, THEME_RACK, THEME_CUSTOM, THEME_GALLERY,
       THEME_ARCADE, THEME_DRAGON, THEME_INK, THEME_WUXIA, THEME_COUNT };
#define CURATED_THEME_DIR DATA_DIR "themes/curated/"
_Static_assert(THEME_COUNT <= 10, "single-digit persisted theme IDs");
static const char *const curated_keys[] = {"arcade", "dragon", "ink", "wuxia"};
static const u32 curated_palettes[][COLOR_COUNT] = {
    {0x0b1023ff,0x131f37ff,0x243f62ff,0x6dffddff,0xf5fcffff,0xc1d5e8ff},
    {0x210b10ff,0x37131bff,0x65262aff,0xffc96aff,0xfff2dcff,0xead4baff},
    {0x101e22ff,0x203437ff,0x31575aff,0xa5f0ceff,0xf2f9edff,0xc4d9cfff},
    {0x201711ff,0x302820ff,0x583c29ff,0xf2c783ff,0xfff4deff,0xe0cfb6ff}
};
static unsigned current_theme;
static const char *const theme_names[THEME_COUNT] = {"默认主题", "复古机架", "自定义主题", "经典典藏", "霓虹街机", "金龙贺岁", "水墨山河", "江湖武侠"};
#define THEME_FILE DATA_DIR "theme-choice.txt"
#define THEME_TEMP DATA_DIR "theme-choice.tmp"
#define THEME_BACKUP DATA_DIR "theme-choice.bak"
static char loaded_theme_path[128];
static char loaded_logo_key[48];
enum { COVER_CACHE_SIZE = 8, COVER_DEBOUNCE_MS = 130 };
typedef struct {
    size_t index;
    u32 stamp;
    GRRLIB_texImg *tex;
    bool valid;
    bool has_art;
} CoverSlot;
static CoverSlot cover_cache[COVER_CACHE_SIZE];
static u32 cover_lru_clock;
static size_t cover_index = (size_t)-1;
static size_t cover_pending_index = (size_t)-1;
static u64 cover_pending_tick;
static bool cover_ready, cover_pending, widescreen;
static const unsigned char *const demo_covers[] = {cover_0, cover_1, cover_2, cover_3, cover_4, NULL};

static const char keyboard[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";
#define M92_PATH(path, title, alias, keys) if (!strcmp(relative, path)) return true;
static bool m92_launchable(const char *relative) {
    M92_GAMES(M92_PATH)
    return false;
}
#undef M92_PATH

static const char *const systems[] = {NULL, "FC", "SFC", "GBA", "PGM", "PSIKYO", M92_SYSTEM
#ifdef EW_UNIFIED_ARCADE
, "FBNEO", "CPS", "NEOGEO"
#define EW_TAB_SYSTEM(i,f,e,m) , #i
    EW_CONSOLE_PLATFORMS(EW_TAB_SYSTEM)
#undef EW_TAB_SYSTEM
#endif
};
static const char *const theme_keys[] = {"base", "nes", "snes", "gba", "pgm", "psikyo", "mame"
#ifdef EW_UNIFIED_ARCADE
    , "fbneo", "cps", "neogeo"
#define EW_TAB_THEME(i,f,e,m) , f
    EW_CONSOLE_PLATFORMS(EW_TAB_THEME)
#undef EW_TAB_THEME
#endif
};
static const u32 gallery_palettes[sizeof(theme_keys) / sizeof(*theme_keys)][COLOR_COUNT] = {
    {0x101724ff, 0x1b2638ff, 0x224658ff, 0x6cead0ff, 0xf4f8ffff, 0xb5c6d8ff}, /* base */
    {0x1b1016ff, 0x2b1922ff, 0x592232ff, 0xff8b94ff, 0xfff5f6ff, 0xd9b9bfff}, /* nes */
    {0x141224ff, 0x211e39ff, 0x3b316bff, 0xb3a7ffff, 0xf6f5ffff, 0xc3bee0ff}, /* snes */
    {0x0e1726ff, 0x182740ff, 0x1e4b78ff, 0x6edbffff, 0xf2faffff, 0xb2cbe0ff}, /* gba */
    {0x1e120eff, 0x301e17ff, 0x61331fff, 0xffc26bff, 0xfff7ecff, 0xd8c0adff}, /* pgm */
    {0x0d1b19ff, 0x172e2bff, 0x1b5246ff, 0x73f0b5ff, 0xf2fff9ff, 0xb2d6c8ff}, /* psikyo */
    {0x0e1526ff, 0x182442ff, 0x22427aff, 0xffd466ff, 0xf6f9ffff, 0xb9c9e3ff}, /* mame */
#ifdef EW_UNIFIED_ARCADE
    {0x171627ff, 0x29263dff, 0x49336bff, 0xfca477ff, 0xfff5eeff, 0xd6c6e3ff}, /* fbneo */
    {0x0f1528ff, 0x192344ff, 0x273e80ff, 0x7bb6ffff, 0xf4f8ffff, 0xbacae6ff}, /* cps */
    {0x15141aff, 0x22202aff, 0x4a3b22ff, 0xf2cc72ff, 0xfffbf0ff, 0xcfc6b2ff}, /* neogeo */
#define EW_TAB_PALETTE(i,f,e,m) {0x101724ff,0x1b2638ff,0x224658ff,0x6cead0ff,0xf4f8ffff,0xb5c6d8ff},
    EW_CONSOLE_PLATFORMS(EW_TAB_PALETTE)
#undef EW_TAB_PALETTE
#endif
};
_Static_assert(sizeof(theme_keys) / sizeof(*theme_keys) == sizeof(systems) / sizeof(*systems),
               "theme keys must follow the stable platform order");
static char query[26];
static size_t selection, list_top, matches, system_idx, key_pos;
static bool typing, details, fallback_warning, sample_mode;
static Catalog catalogue;
static ArcadeMarks arcade_marks;
static bool mark_menu;
static unsigned delete_stage, delete_choice;
static char delete_path[512], delete_title[512];
static const char *delete_note;
static unsigned mark_choice;
static const char *mark_note;
static const RomStatus mark_choices[] = {ROM_NO_STATUS, ROM_UNVERIFIED, ROM_WII_OK, ROM_ISSUE};

static size_t *results;
static GRRLIB_ttfFont *font;
static unsigned char *custom_font;
static Diag debug_log;
static bool sd_mounted, via_entry;
static bool scan_menu, scan_auto = true;
enum { SETTINGS_CLOSED, SETTINGS_INDEX, SETTINGS_THEME, SETTINGS_ABOUT, SETTINGS_INPUT, SETTINGS_MEDIA, SETTINGS_FILTER };
enum { FILTER_ALL, FILTER_FAV, FILTER_RECENT, FILTER_PLAYABLE, FILTER_HIDE_ISSUE, FILTER_COUNT };
static const char *const filter_names[FILTER_COUNT] = {"全部游戏", "我的收藏", "最近游玩", "仅看可玩", "隐藏有问题"};
static unsigned view_filter, filter_row;
static UserList favorites = {.limit = 500}, recent_list = {.limit = 30};
static unsigned settings_view, settings_page, settings_row, theme_row;
static const char *theme_note;
static u32 input_test_held;
static char input_test_devs[96];
static unsigned media_ok, media_missing, media_bad;
static bool media_scanned;
static const char *media_scope_name = "全部";
static unsigned scan_choice;
static char scan_message[132];
static RomScanProgress scan_counts = {.current = -1};
static bool scan_running, scan_counts_visible;
static u64 scan_progress_tick;
static void draw_scan_settings(void);
static char *launcher_config;
static const char *launch_error;
static char *info_data;
static const char *info_fields[5];
static wchar_t info_text[INFO_LIMIT + 1];
static struct { u16 start, len; } info_lines[INFO_LIMIT];
static size_t info_count, info_page;

static u64 start_ticks;

static void checkpoint(const char *event, const char *detail) {
    if (debug_log.path)
        diag_write(&debug_log, (unsigned)ticks_to_millisecs(gettime() - start_ticks), event, detail);
}

static unsigned char *read_asset(const char *name, size_t limit, size_t *length) {
    FILE *file = fopen(name, "rb");
    if (!file) return NULL;
    if (fseek(file, 0, SEEK_END) != 0) goto bad;
    long size = ftell(file);
    if (size <= 0 || (unsigned long)size > limit || fseek(file, 0, SEEK_SET) != 0) goto bad;
    unsigned char *p = malloc((size_t)size + 1);
    if (!p) goto bad;
    if (fread(p, 1, (size_t)size, file) != (size_t)size) { free(p); goto bad; }
    fclose(file);
    p[size] = 0;
    *length = (size_t)size;
    return p;
bad:
    fclose(file);
    return NULL;
}

static GRRLIB_texImg *new_texture(unsigned w, unsigned h) {
    GRRLIB_texImg *t = GRRLIB_CreateEmptyTexture(w, h);
    if (t && !t->data) {
        GRRLIB_FreeTexture(t);
        return NULL;
    }
    return t;
}

static bool read_theme_style(const char *path, u32 *palette, GRRLIB_texImg **image, bool quiet_missing) {
    const size_t head = 4 + 4 * COLOR_COUNT, pixels = BACK_W * BACK_H * 4;
    unsigned char data[4 + 4 * COLOR_COUNT];
    FILE *file = fopen(path, "rb");
    if (!file) {
        if (!quiet_missing || errno != ENOENT)
            checkpoint("THEME", errno == ENOENT ? "missing asset" : "open failed");
        return false;
    }
    long length = -1;
    if (!fseek(file, 0, SEEK_END)) length = ftell(file);
    if ((length != (long)head && length != (long)(head + pixels)) ||
        fseek(file, 0, SEEK_SET) || fread(data, 1, head, file) != head ||
        memcmp(data, "EWT1", 4)) {
        checkpoint("THEME", "invalid asset");
        fclose(file);
        return false;
    }
    if (length == (long)(head + pixels)) {
        GRRLIB_texImg *candidate = new_texture(BACK_W, BACK_H);
        if (!candidate || fread(candidate->data, 1, pixels, file) != pixels) {
            checkpoint("THEME", candidate ? "short texture read" : "texture allocation failed");
            if (candidate) GRRLIB_FreeTexture(candidate);
            fclose(file);
            return false;
        }
        GRRLIB_FlushTex(candidate);
        *image = candidate;
    }
    fclose(file);
    for (size_t i = 0; i < COLOR_COUNT; ++i) {
        const unsigned char *v = data + 4 + i * 4;
        palette[i] = ((u32)v[0] << 24) | ((u32)v[1] << 16) | ((u32)v[2] << 8) | 255u;
    }
    return true;
}

static GRRLIB_texImg *read_theme_logo_from(const char *dir, const char *key) {
    char path[128];
    snprintf(path, sizeof(path), "%s%s.gx", dir, key);
    FILE *file = fopen(path, "rb");
    if (!file) return NULL;
    GRRLIB_texImg *logo = NULL;
    if (!fseek(file, 0, SEEK_END) && ftell(file) == LOGO_W * LOGO_H * 4 &&
        !fseek(file, 0, SEEK_SET)) {
        logo = new_texture(LOGO_W, LOGO_H);
        if (logo && fread(logo->data, 1, LOGO_W * LOGO_H * 4, file) != LOGO_W * LOGO_H * 4) {
            GRRLIB_FreeTexture(logo);
            logo = NULL;
        }
    }
    fclose(file);
    if (logo) {
        GRRLIB_FlushTex(logo);
        checkpoint("THEME_LOGO", key);
    } else checkpoint("THEME_LOGO_INVALID", key);
    return logo;
}

static bool try_reuse_theme_file(unsigned target_theme, const char *path) {
    return current_theme == target_theme && loaded_theme_path[0] &&
           strcmp(loaded_theme_path, path) == 0;
}

static bool apply_theme(unsigned choice) {
    GRRLIB_texImg *image = NULL, *logo = NULL;
    u32 palette[COLOR_COUNT];
    bool reuse_backdrop = false, reuse_logo = false;
    char resolved_path[128] = "";
    char logo_id[sizeof(loaded_logo_key)] = "";
    memcpy(palette, choice == THEME_RACK ? rack_colors :
           choice == THEME_GALLERY ? gallery_palettes[system_idx] : default_colors, sizeof(palette));
    if (choice >= THEME_ARCADE && choice < THEME_COUNT) {
        const char *key = theme_keys[system_idx];
        const unsigned idx = choice - THEME_ARCADE;
        snprintf(resolved_path, sizeof(resolved_path), "%s%s.ewt",
                 CURATED_THEME_DIR, curated_keys[idx]);
        if (try_reuse_theme_file(choice, resolved_path)) reuse_backdrop = true;
        else if (!read_theme_style(resolved_path, palette, &image, false)) return false;
        snprintf(logo_id, sizeof(logo_id), "K%u:%s", idx, key);
        if (current_theme == choice && !strcmp(loaded_logo_key, logo_id)) reuse_logo = true;
        else {
            char curated_dir[128];
            snprintf(curated_dir, sizeof(curated_dir), "%s%s/", CURATED_THEME_DIR, curated_keys[idx]);
            logo = read_theme_logo_from(curated_dir, key);
            if (!logo) logo = read_theme_logo_from(GALLERY_THEME_DIR, key);
        }
        checkpoint("THEME_CURATED", curated_keys[idx]);
    } else if (choice == THEME_CUSTOM || choice == THEME_GALLERY) {
        const bool is_gallery = choice == THEME_GALLERY;
        const char *dir = is_gallery ? GALLERY_THEME_DIR : CUSTOM_THEME_DIR;
        const char *key = theme_keys[system_idx];
        char path[sizeof(GALLERY_THEME_DIR) + 24];
        bool pack_ok = false;
        if (system_idx || is_gallery) {
            snprintf(path, sizeof(path), "%s%s.ewt", dir, key);
            if (try_reuse_theme_file(choice, path)) {
                pack_ok = reuse_backdrop = true;
                snprintf(resolved_path, sizeof(resolved_path), "%s", path);
            } else if (read_theme_style(path, palette, &image, true)) {
                pack_ok = true;
                snprintf(resolved_path, sizeof(resolved_path), "%s", path);
            }
        }
        if (!pack_ok) {
            snprintf(path, sizeof(path), "%sbase.ewt", dir);
            if (try_reuse_theme_file(choice, path)) {
                pack_ok = reuse_backdrop = true;
                snprintf(resolved_path, sizeof(resolved_path), "%s", path);
            } else if (read_theme_style(path, palette, &image, true)) {
                pack_ok = true;
                snprintf(resolved_path, sizeof(resolved_path), "%s", path);
            }
        }
        if (!pack_ok && !is_gallery) {
            const char *legacy_path = DATA_DIR "theme.ewt";
            if (try_reuse_theme_file(choice, legacy_path)) {
                reuse_backdrop = true;
                snprintf(resolved_path, sizeof(resolved_path), "%s", legacy_path);
            } else if (read_theme_style(legacy_path, palette, &image, false)) {
                snprintf(resolved_path, sizeof(resolved_path), "%s", legacy_path);
            } else {
                return false;
            }
        }
        if (pack_ok || is_gallery) {
            checkpoint("THEME_PLATFORM", key);
            snprintf(logo_id, sizeof(logo_id), "%c:%s", is_gallery ? 'G' : 'C', key);
            if (current_theme == choice && strcmp(loaded_logo_key, logo_id) == 0) {
                reuse_logo = true;
            } else {
                logo = read_theme_logo_from(dir, key);
            }
        }
    }
    if (!reuse_backdrop || !reuse_logo) GX_DrawDone();
    if (!reuse_backdrop) {
        if (backdrop) GRRLIB_FreeTexture(backdrop);
        backdrop = image;
        memcpy(colors, palette, sizeof(palette));
        snprintf(loaded_theme_path, sizeof(loaded_theme_path), "%s", resolved_path);
    }
    if (!reuse_logo) {
        if (theme_logo) GRRLIB_FreeTexture(theme_logo);
        theme_logo = logo;
        snprintf(loaded_logo_key, sizeof(loaded_logo_key), "%s", logo_id);
    }
    current_theme = choice;
    checkpoint("THEME", choice >= THEME_ARCADE ? curated_keys[choice - THEME_ARCADE] :
               choice == THEME_RACK ? "retro rack" :
               choice == THEME_GALLERY ? "classic gallery" :
               choice == THEME_CUSTOM ? (backdrop ? "custom backdrop" : "custom palette") : "default");
    return true;
}

static void refresh_platform_theme(void) {
    if (current_theme >= THEME_CUSTOM && !apply_theme(current_theme))
        apply_theme(THEME_DEFAULT);
}

static int read_theme_choice(const char *path) {
    size_t length;
    unsigned char *record = read_asset(path, 2, &length);
    if (!record) return -1;
    int choice = length == 2 && record[1] == '\n' && record[0] >= '0' &&
                 record[0] < '0' + THEME_COUNT ? record[0] - '0' : -1;
    free(record);
    return choice;
}

static void load_theme(void) {
    int choice = read_theme_choice(THEME_FILE);
    if (choice < 0) choice = read_theme_choice(THEME_TEMP);
    if (choice < 0) choice = read_theme_choice(THEME_BACKUP);
    // With no saved preference, preserve the previous theme.ewt behavior.
    if (!apply_theme(choice < 0 ? THEME_CUSTOM : (unsigned)choice))
        apply_theme(THEME_DEFAULT);
}

static bool write_theme_choice(const char *path, unsigned choice) {
    FILE *f = fopen(path, "wb");
    if (!f) return false;
    const int written = fprintf(f, "%u\n", choice);
    return !fclose(f) && written == 2 && read_theme_choice(path) == (int)choice;
}

static bool save_theme_choice(unsigned choice) {
    if (!sd_mounted || !write_theme_choice(THEME_TEMP, choice)) return false;
    const int old = read_theme_choice(THEME_FILE);
    if (old >= 0 && old != (int)choice && !write_theme_choice(THEME_BACKUP, (unsigned)old))
        return false;
    /* Keep a validated journal until the primary is readable; FAT rename can lose the long name. */
    if (!write_theme_choice(THEME_FILE, choice)) return false;
    remove(THEME_TEMP);
    checkpoint("THEME_PREF", "saved");
    return true;
}

static bool safe_cover_path(const char *path) {
    if (*path == '/') return false;
    for (const char *p = path; *p;) {
        const char *start = p;
        for (; *p && *p != '/'; ++p)
            if ((unsigned char)*p < 32 || *p == ':' || *p == '\\') return false;
        if (p == start || (p - start == 1 && *start == '.') ||
            (p - start == 2 && start[0] == '.' && start[1] == '.')) return false;
        if (*p && !*++p) return false;
    }
    return *path != 0;
}

static void reset_cover_cache(void) {
    for (unsigned i = 0; i < COVER_CACHE_SIZE; ++i) {
        cover_cache[i].valid = false;
        cover_cache[i].has_art = false;
        cover_cache[i].stamp = 0;
        cover_cache[i].index = (size_t)-1;
    }
    cover_lru_clock = 0;
    cover = NULL;
    cover_index = (size_t)-1;
    cover_pending_index = (size_t)-1;
    cover_ready = false;
    cover_pending = false;
}

static void free_cover_cache(void) {
    for (unsigned i = 0; i < COVER_CACHE_SIZE; ++i) {
        if (cover_cache[i].tex) {
            GRRLIB_FreeTexture(cover_cache[i].tex);
            cover_cache[i].tex = NULL;
        }
    }
    reset_cover_cache();
}

static CoverSlot *find_cover_slot(size_t index) {
    for (unsigned i = 0; i < COVER_CACHE_SIZE; ++i) {
        if (cover_cache[i].valid && cover_cache[i].index == index)
            return &cover_cache[i];
    }
    return NULL;
}

static void load_cover_now(size_t index) {
    cover_index = index;
    cover_pending = false;
    cover_pending_index = (size_t)-1;
    CoverSlot *hit = find_cover_slot(index);
    if (hit) {
        hit->stamp = ++cover_lru_clock;
        cover = hit->has_art ? hit->tex : NULL;
        cover_ready = hit->has_art;
        return;
    }
    CoverSlot *slot = &cover_cache[0];
    for (unsigned i = 0; i < COVER_CACHE_SIZE; ++i) {
        if (!cover_cache[i].valid) { slot = &cover_cache[i]; break; }
        if (cover_cache[i].stamp < slot->stamp) slot = &cover_cache[i];
    }
    const bool reused_tex = slot->tex != NULL;
    if (!slot->tex) slot->tex = new_texture(COVER_W, COVER_H);
    cover = NULL;
    cover_ready = false;
    if (!slot->tex) return;
    const size_t pixels = COVER_W * COVER_H * 4;
    bool loaded = false;
    if (sample_mode) {
        if (index < sizeof(demo_covers) / sizeof(*demo_covers) && demo_covers[index]) {
            memcpy(slot->tex->data, demo_covers[index], pixels);
            loaded = true;
        }
    } else if (safe_cover_path(catalogue.games[index].path)) {
        char file[576];
        snprintf(file, sizeof(file), DATA_DIR "covers/%s.gx", catalogue.games[index].path);
        FILE *in = fopen(file, "rb");
        if (in) {
            loaded = fread(slot->tex->data, 1, pixels, in) == pixels &&
                     fgetc(in) == EOF && !ferror(in);
            fclose(in);
        }
    }
    slot->index = index;
    slot->stamp = ++cover_lru_clock;
    slot->valid = true;
    slot->has_art = loaded;
    if (loaded) {
        GRRLIB_FlushTex(slot->tex);
        if (reused_tex) GX_InvalidateTexAll();
        cover = slot->tex;
        cover_ready = true;
    }
}

static void update_cover(size_t index, bool immediate) {
    if (index == cover_index && !cover_pending) return;
    CoverSlot *hit = find_cover_slot(index);
    if (hit) {
        cover_index = index;
        cover_pending = false;
        cover_pending_index = (size_t)-1;
        hit->stamp = ++cover_lru_clock;
        cover = hit->has_art ? hit->tex : NULL;
        cover_ready = hit->has_art;
        return;
    }
    if (immediate || sample_mode) {
        load_cover_now(index);
        return;
    }
    cover_index = index;
    cover = NULL;
    cover_ready = false;
    cover_pending = true;
    cover_pending_index = index;
    cover_pending_tick = gettime();
}

static bool scan_root_ready(void) {
    DIR *root = opendir(ROM_ROOT);
    if (!root) return false;
    closedir(root);
    return true;
}

static void report_scan_progress(const RomScanProgress *progress) {
    scan_counts = *progress;
    const u64 now = gettime();
    if (font && ticks_to_millisecs(now - scan_progress_tick) >= 160u) {
        scan_progress_tick = now;
        draw_scan_settings();
    }
}

static size_t scan_roms(Catalog *c) {
    checkpoint("SCAN", "begin");
    scan_counts = (RomScanProgress){.current = -1};
    scan_counts_visible = scan_running = true;
    scan_progress_tick = gettime();
    if (font) draw_scan_settings();
    const size_t added = rom_scan_merge_progress(c, ROM_ROOT, report_scan_progress);
    scan_running = false;
    char status[128];
    snprintf(status, sizeof(status), "%zu new ROMs, %zu removed%s", added, scan_counts.removed,
             scan_counts.failed ? " (failed)" : scan_counts.truncated ? " (limit)" : "");
    checkpoint("SCAN", status);
#ifdef EW_UNIFIED_ARCADE
    snprintf(status, sizeof(status), "FC=%zu SFC=%zu GBA=%zu PGM=%zu PSIKYO=%zu M92=%zu FBNEO=%zu CPS=%zu NEOGEO=%zu entries=%zu",
             scan_counts.found[SCAN_FC], scan_counts.found[SCAN_SFC], scan_counts.found[SCAN_GBA],
             scan_counts.found[SCAN_PGM], scan_counts.found[SCAN_PSIKYO], scan_counts.found[SCAN_M92],
             scan_counts.found[SCAN_FBNEO], scan_counts.found[SCAN_CPS], scan_counts.found[SCAN_NEOGEO], scan_counts.entries);
#else
    snprintf(status, sizeof(status), "FC=%zu SFC=%zu GBA=%zu PGM=%zu PSIKYO=%zu M92=%zu entries=%zu",
             scan_counts.found[SCAN_FC], scan_counts.found[SCAN_SFC], scan_counts.found[SCAN_GBA],
             scan_counts.found[SCAN_PGM], scan_counts.found[SCAN_PSIKYO], scan_counts.found[SCAN_M92], scan_counts.entries);
#endif
    checkpoint("SCAN_COUNTS", status);
#ifdef EW_UNIFIED_ARCADE
#define EW_COUNT_ONE(i,f,e,m) snprintf(status,sizeof(status),#i "=%zu",scan_counts.found[SCAN_##i]); checkpoint("SCAN_COUNTS",status);
    EW_CONSOLE_PLATFORMS(EW_COUNT_ONE)
#undef EW_COUNT_ONE
#endif
    return added;
}

static bool preserve_catalog(const Catalog *c, const char *path, const char *temp, const char *backup, bool cache) {
    FILE *f = fopen(temp, "wb");
    if (!f) return false;
    const bool wrote = cache ? catalog_write_cache(f, c) : catalog_write_base(f, c);
    const int closed = fclose(f);
    if (!wrote || closed) goto failed;
    /* FAT rename may not replace existing files. Keep the last good list on interruption. */
    FILE *current = fopen(path, "rb");
    const bool had_current = current != NULL;
    if (had_current) {
        fclose(current);
        if (remove(backup) && errno != ENOENT) goto failed;
        if (rename(path, backup)) goto failed;
    }
    if (!rename(temp, path)) return true;
    if (had_current) (void)rename(backup, path);
failed:
    (void)remove(temp);
    return false;
}

static bool preserve_list(const Catalog *c) {
    return preserve_catalog(c, SCAN_CACHE, SCAN_CACHE_TEMP, SCAN_CACHE_PREV, true);
}

static bool read_cached_list(Catalog *c, const char *path) {
    size_t len;
    char *text = (char *)read_asset(path, TEXT_LIMIT, &len);
    return text && catalog_load_cache(c, text);
}

static bool read_base_list(Catalog *c, bool *invalid) {
    size_t len;
    char *text = (char *)read_asset(BASE_CATALOG, TEXT_LIMIT, &len);
    if (!text) { *invalid = false; return false; }
    const bool loaded = catalog_load(c, text);
    *invalid = !loaded;
    return loaded;
}

static void load_ui_font(void) {
    size_t len;
    if (font) return;
    custom_font = read_asset(DATA_DIR "font.ttf", FONT_LIMIT, &len);
    if (custom_font) {
        font = GRRLIB_LoadTTF(custom_font, (s32)len);
        if (!font) {
            free(custom_font);
            custom_font = NULL;
        }
    }
    if (!font) font = GRRLIB_LoadTTF(demo_font, (s32)sizeof(demo_font));
}

static bool load_catalogue(void) {
    size_t len = 0;
    sd_mounted = fatInitDefault();
    if (sd_mounted) {
        diag_open(&debug_log, DATA_DIR "debug.enable", DATA_DIR "debug.log");
        checkpoint("SESSION", "Emulation Wii " EMU_VERSION);
        checkpoint("VIDEO", widescreen ? "ready widescreen" : "ready standard");
        checkpoint("SD", "mounted");
        if (via_entry) checkpoint("ENTRY", "separate SD launcher");
        load_theme();
        if (arcade_marks_load(&arcade_marks, ARCADE_MARK_FILE, ARCADE_MARK_BACKUP))
            checkpoint("MARK", "loaded overrides");
        launcher_config = (char *)read_asset(DATA_DIR "emulators.cfg", 16384, &len);
        if (user_list_load(&favorites, FAV_FILE, FAV_BACKUP)) checkpoint("LISTS", "favorites loaded");
        if (user_list_load(&recent_list, RECENT_FILE, RECENT_BACKUP)) checkpoint("LISTS", "recent loaded");
        FILE *manual = fopen(SCAN_MANUAL, "rb");
        if (manual) { fclose(manual); scan_auto = false; }
        bool cached = !scan_auto && (read_cached_list(&catalogue, SCAN_CACHE) ||
                                      read_cached_list(&catalogue, SCAN_CACHE_PREV));
        bool loaded = cached || read_base_list(&catalogue, &fallback_warning);
        if (cached) checkpoint("CATALOG", "loaded saved scan list; automatic scan off");
        else if (loaded) checkpoint("CATALOG", "custom catalog");
        if (scan_auto && scan_root_ready()) {
            load_ui_font();
            (void)scan_roms(&catalogue);
            if (!scan_counts.failed) {
                loaded = true; /* An empty scan is a valid library. */
                if (!preserve_list(&catalogue)) checkpoint("SCAN", "cache write failed");
            } else {
                catalog_free(&catalogue);
                loaded = read_cached_list(&catalogue, SCAN_CACHE) ||
                         read_cached_list(&catalogue, SCAN_CACHE_PREV);
                checkpoint("SCAN", "failed; kept previous list");
            }
        } else if (!scan_auto && !cached) checkpoint("CATALOG", "automatic scan off; no saved list");
        if (loaded || !scan_auto) {
            load_ui_font();
            return font != NULL;
        }
    }

    checkpoint("CATALOG", "built-in demo");
    sample_mode = true;
    const size_t size = sizeof(demo_catalogue);
    char *demo = malloc(size + 1);
    if (!demo) return false;
    memcpy(demo, demo_catalogue, size);
    demo[size] = 0;
    if (!catalog_load(&catalogue, demo)) return false;
    if (!font) font = GRRLIB_LoadTTF(demo_font, (s32)sizeof(demo_font));
    return font != NULL;
}

// GRRLIB has a wide-text entrypoint: decode UTF-8 regardless of newlib locale.
static void wide_text(const char *text, wchar_t *out, size_t cap) {
    const unsigned char *s = (const unsigned char *)text;
    size_t i = 0;
    while (*s && i + 1 < cap) {
        unsigned a = *s++, code = a, left = 0;
        if ((a & 0xe0) == 0xc0) { code = a & 31; left = 1; }
        else if ((a & 0xf0) == 0xe0) { code = a & 15; left = 2; }
        else if ((a & 0xf8) == 0xf0) { code = a & 7; left = 3; }
        else if (a >= 128) code = 0xfffd;
        unsigned bytes = left;
        while (left && (*s & 0xc0) == 0x80) {
            code = (code << 6) | (*s++ & 63);
            --left;
        }
        if (left || (bytes == 1 && code < 0x80) || (bytes == 2 && code < 0x800) ||
            (bytes == 3 && code < 0x10000) || code > 0x10ffff ||
            (code >= 0xd800 && code <= 0xdfff)) code = 0xfffd;
        out[i++] = (wchar_t)code;
    }
    out[i] = L'\0';
}

static unsigned measure_label(const wchar_t *text, void *context) {
    return GRRLIB_WidthTTFW(font, text, *(const unsigned *)context);
}

static void fit_wide(wchar_t *wide, unsigned size, unsigned maxw) {
    (void)ew_fit_title(wide, maxw, measure_label, &size);
}

static void label(int x, int y, const char *text, unsigned size, u32 color, unsigned maxw) {
    wchar_t wide[256];
    wide_text(text, wide, sizeof(wide) / sizeof(*wide));
    fit_wide(wide, size, maxw);
    GRRLIB_PrintfTTFW(x, y, font, wide, size, color);
}

/* Only persistent catalogue titles go here; menu buffer labels remain uncached. */
enum { TITLE_LAYOUT_COUNT = 64 };
typedef struct {
    const char *source;
    unsigned size, limit, original;
    wchar_t fitted[256];
} TitleLayout;
static TitleLayout title_layouts[TITLE_LAYOUT_COUNT];
static unsigned next_title_layout;

static const TitleLayout *layout_title(const char *title, unsigned size, unsigned limit) {
    for (unsigned i = 0; i < TITLE_LAYOUT_COUNT; ++i) {
        const TitleLayout *e = &title_layouts[i];
        if (e->source == title && e->size == size && e->limit == limit) return e;
    }
    TitleLayout *e = &title_layouts[next_title_layout++ % TITLE_LAYOUT_COUNT];
    e->source = title;
    e->size = size;
    e->limit = limit;
    wide_text(title, e->fitted, sizeof(e->fitted) / sizeof(*e->fitted));
    e->original = ew_fit_title(e->fitted, limit, measure_label, &size);
    return e;
}

static void title_label(int x, int y, const char *title, unsigned size, u32 color, unsigned limit) {
    GRRLIB_PrintfTTFW(x, y, font, layout_title(title, size, limit)->fitted, size, color);
}

/* Animate only the highlighted title, clipped before the platform label. */
/* Status colors deliberately stay consistent across themes. */
static bool arcade_editable(const Game *g) {
    // New arcade cores opt in here; this never applies to console lists.
    return g && (!strcmp(g->system, "PGM") || !strcmp(g->system, "PSIKYO")
#ifdef EW_UNIFIED_ARCADE
      || ew_arcade_system(g->system)
#endif
      );
}

static RomStatus display_status(const Game *g) {
    if (!arcade_editable(g)) return g && !strcmp(g->system, M92_SYSTEM) ? ROM_UNVERIFIED : ROM_NO_STATUS;
    const RomStatus mark = arcade_marks_get(&arcade_marks, g->path);
    return mark ? mark : (g->status ? g->status : ROM_UNVERIFIED);
}

static const char *rom_status_label(RomStatus status) {
    switch (status) {
        case ROM_WII_OK: return "可玩";
        case ROM_UNVERIFIED: return "待测";
        case ROM_ISSUE: return "有问题";
        default: return "";
    }
}
static u32 rom_status_color(RomStatus status) {
    return status == ROM_WII_OK ? 0x79eda7ffu :
           status == ROM_ISSUE ? 0xff8585ffu : 0xffd377ffu;
}

static const char *marquee_title;
static wchar_t marquee_wide[256];
static unsigned marquee_overflow, marquee_last;
static uint64_t marquee_start;

static unsigned marquee_offset(void) {
    if (!marquee_overflow) return 0;
    enum { MARQUEE_PAUSE = 1200, MARQUEE_FRAME_MS = 67, MARQUEE_SPEED = 32 };
    const unsigned travel = (marquee_overflow * 1000u + MARQUEE_SPEED - 1) / MARQUEE_SPEED;
    const unsigned tick = ticks_to_millisecs(gettime() - marquee_start) % (MARQUEE_PAUSE + travel + 1000u);
    if (tick < MARQUEE_PAUSE) return 0;
    if (tick - MARQUEE_PAUSE >= travel) return marquee_overflow;
    return ((tick - MARQUEE_PAUSE) / MARQUEE_FRAME_MS) * MARQUEE_FRAME_MS * MARQUEE_SPEED / 1000u;
}

static void selected_title(int x, int y, const char *title, unsigned width) {
    const TitleLayout *layout = layout_title(title, 21, width);
    if (marquee_title != title) {
        marquee_title = title;
        wide_text(title, marquee_wide, sizeof(marquee_wide) / sizeof(*marquee_wide));
        marquee_overflow = layout->original > width ? layout->original - width + 2 : 0;
        marquee_start = gettime();
    }
    marquee_last = marquee_offset();
    if (marquee_last) {
        GX_SetScissor(x, y, width, 30);
        GRRLIB_PrintfTTFW(x - (int)marquee_last, y, font, marquee_wide, 21, colors[LIGHT]);
        GX_SetScissor(0, 0, 640, 480);
    } else {
        GRRLIB_PrintfTTFW(x, y, font, layout->fitted, 21, colors[LIGHT]);
    }
}

static const char *detail_title_src;
static wchar_t detail_title_line1[512];
static wchar_t detail_title_line2[512];
static bool detail_title_two_lines;
#ifdef EW_UNIFIED_ARCADE
static char detail_core_text[96];
#endif

static void prepare_detail_title(const char *text) {
    if (detail_title_src == text) return;
    detail_title_src = text;
    wchar_t title[512];
    wide_text(text, title, sizeof(title) / sizeof(*title));
    const unsigned size = 21, width = 307;
    if (GRRLIB_WidthTTFW(font, title, size) <= width) {
        wcscpy(detail_title_line1, title);
        detail_title_line2[0] = 0;
        detail_title_two_lines = false;
        return;
    }
    size_t low = 1, high = wcslen(title);
    while (low < high) {
        const size_t mid = (low + high + 1) / 2;
        wchar_t saved = title[mid];
        title[mid] = 0;
        const bool fits = GRRLIB_WidthTTFW(font, title, size) <= width;
        title[mid] = saved;
        if (fits) low = mid;
        else high = mid - 1;
    }
    wmemcpy(detail_title_line1, title, low);
    detail_title_line1[low] = 0;
    const wchar_t *second = title + low;
    while (*second == L' ') ++second;
    wcscpy(detail_title_line2, second);
    fit_wide(detail_title_line2, size, width);
    detail_title_two_lines = true;
}

static void detail_title(const char *text) {
    prepare_detail_title(text);
    if (!detail_title_two_lines) {
        GRRLIB_PrintfTTFW(53, 181, font, detail_title_line1, 21, colors[LIGHT]);
        return;
    }
    GRRLIB_PrintfTTFW(53, 168, font, detail_title_line1, 21, colors[LIGHT]);
    GRRLIB_PrintfTTFW(53, 191, font, detail_title_line2, 21, colors[LIGHT]);
}

static size_t info_pages(void) {
    return info_count ? (info_count + INFO_PAGE_LINES - 1) / INFO_PAGE_LINES : 1;
}

static void wrap_info(const char *summary) {
    wide_text(summary, info_text, INFO_LIMIT + 1);
    const size_t len = wcslen(info_text);
    size_t i = 0;
    while (i < len && info_count < INFO_LIMIT) {
        while (i < len && info_text[i] == L' ') ++i;
        if (i == len) break;
        size_t high = len - i;
        if (high > INFO_MAX_LINE) high = INFO_MAX_LINE;
        size_t low = 1;
        while (low < high) {
            const size_t mid = (low + high + 1) / 2;
            wchar_t saved = info_text[i + mid];
            info_text[i + mid] = 0;
            const bool fits = GRRLIB_WidthTTFW(font, info_text + i, INFO_SIZE) <= INFO_WIDTH;
            info_text[i + mid] = saved;
            if (fits) low = mid;
            else high = mid - 1;
        }
        if (i + low < len && info_text[i + low] != L' ' &&
            info_text[i + low - 1] != L' ' && info_text[i + low] < 128 &&
            info_text[i + low - 1] < 128) {
            size_t word = low;
            while (word > low / 2 && info_text[i + word - 1] != L' ') --word;
            if (word > low / 2) low = word;
        }
        info_lines[info_count].start = (u16)i;
        size_t used = low;
        while (used && info_text[i + used - 1] == L' ') --used;
        info_lines[info_count++].len = (u16)used;
        i += low;
    }
}

static void load_info(const Game *g) {
    free(info_data);
    info_data = NULL;
    info_count = info_page = 0;
    prepare_detail_title(g->title);
#ifdef EW_UNIFIED_ARCADE
    detail_core_text[0] = 0;
    const ArcadeRoute *active_core = ew_arcade_route(g->path);
    if (active_core) {
        LaunchOverride override_cfg;
        const bool overridden = launch_for_game(launcher_config, g->system, g->path, &override_cfg) != LAUNCH_DEFAULT;
        snprintf(detail_core_text, sizeof(detail_core_text), "使用核心：%s",
                 overridden ? "自定义核心" : active_core->label);
    }
#endif
    if (sample_mode || !safe_cover_path(g->path)) return;
    char path[576];
    snprintf(path, sizeof(path), DATA_DIR "details/%s.ewd", g->path);
    size_t len;
    char *data = (char *)read_asset(path, INFO_LIMIT, &len);
    if (!data) {
        checkpoint("INFO", "not available");
        return;
    }
    if (len < 10 || memcmp(data, "EWD1\n", 5) || memchr(data, 0, len)) goto invalid;
    char *cursor = data + 5;
    for (size_t i = 0; i < 5; ++i) {
        char *end = strchr(cursor, '\n');
        if (!end || end - cursor > 160) goto invalid;
        *end = 0;
        info_fields[i] = cursor;
        cursor = end + 1;
    }
    if (strlen(cursor) > 2400 || strchr(cursor, '\n') || strchr(cursor, '\r')) goto invalid;
    info_data = data;
    wrap_info(cursor);
    checkpoint("INFO", "loaded");
    return;
invalid:
    free(data);
    checkpoint("INFO", "invalid data");
}

static void draw_info(void) {
    char row[384];
    static const char *const fields[] = {"开发", "发行", "类型", "日期", "人数"};
    size_t n = 0;
    for (size_t i = 0; i < 5; ++i) {
        if (!*info_fields[i]) continue;
        snprintf(row, sizeof(row), "%s  %s", fields[i], info_fields[i]);
        label(53 + (int)(n % 2) * 154, 217 + (int)(n / 2) * 20,
              row, 16, colors[MUTED], 146);
        ++n;
    }
    label(53, 278, "游戏简介", 17, colors[EDGE], 150);
    if (!info_count) label(53, 304, "暂无简介", 17, colors[MUTED], 305);
    else {
        snprintf(row, sizeof(row), "%u / %u", (unsigned)info_page + 1, (unsigned)info_pages());
        label(275, 278, row, 16, colors[MUTED], 85);
        for (size_t r = 0; r < INFO_PAGE_LINES; ++r) {
            const size_t line = info_page * INFO_PAGE_LINES + r;
            if (line >= info_count) break;
            wchar_t tmp[INFO_MAX_LINE + 1];
            wmemcpy(tmp, info_text + info_lines[line].start, info_lines[line].len);
            tmp[info_lines[line].len] = 0;
            GRRLIB_PrintfTTFW(53, 304 + (int)r * 17, font, tmp, INFO_SIZE, colors[LIGHT]);
        }
    }
}

static size_t apply_view_filter(size_t count) {
    if (view_filter == FILTER_ALL) return count;
    size_t kept = 0;
    if (view_filter == FILTER_RECENT) {
        /* Newest launch first; only games still in the current result set. */
        size_t *ordered = malloc((count ? count : 1) * sizeof(*ordered));
        if (!ordered) return count;
        for (size_t r = 0; r < recent_list.count; ++r)
            for (size_t i = 0; i < count; ++i)
                if (!strcmp(catalogue.games[results[i]].path, recent_list.paths[r])) {
                    ordered[kept++] = results[i];
                    break;
                }
        memcpy(results, ordered, kept * sizeof(*ordered));
        free(ordered);
        return kept;
    }
    for (size_t i = 0; i < count; ++i) {
        const Game *g = &catalogue.games[results[i]];
        const bool keep = view_filter == FILTER_FAV ? user_list_has(&favorites, g->path) :
                          view_filter == FILTER_HIDE_ISSUE ? display_status(g) != ROM_ISSUE :
                          display_status(g) == ROM_WII_OK;
        if (keep) results[kept++] = results[i];
    }
    return kept;
}

static void refresh(void) {
    matches = apply_view_filter(catalog_search(&catalogue, query, systems[system_idx], results));
    selection = list_top = 0;
    details = false;
}

static void refresh_near(size_t old_selection) {
    refresh();
    selection = matches ? (old_selection < matches ? old_selection : matches - 1) : 0;
    list_top = selection >= ROWS ? selection - ROWS + 1 : 0;
}

static void toggle_favorite(void) {
    if (!matches || !sd_mounted || sample_mode) return;
    const char *path = catalogue.games[results[selection]].path;
    if (!user_list_toggle(&favorites, path, FAV_FILE, FAV_TEMP, FAV_BACKUP)) {
        checkpoint("LISTS", "favorite save failed");
        return;
    }
    checkpoint("LISTS", user_list_has(&favorites, path) ? "favorite added" : "favorite removed");
    if (view_filter == FILTER_FAV) {
        const size_t keep = selection;
        refresh();
        selection = matches ? (keep < matches ? keep : matches - 1) : 0;
        list_top = selection >= ROWS ? selection - ROWS + 1 : 0;
    }
}

static u32 alpha_color(u32 color, u8 alpha) {
    return (color & 0xffffff00u) | (u32)alpha;
}

static void box(int x, int y, int w, int h, u32 color) {
    GRRLIB_Rectangle(x, y, w, h, color, true);
}

static void draw_theme_ornaments(int x, int y, int w, int h, int len) {
    if (current_theme == THEME_ARCADE) {
        /* Neon cyan outer L-brackets + subtle magenta inner corner ticks */
        const u32 c = colors[EDGE], m = 0xe866d8c0u;
        box(x, y, len, 2, c); box(x, y, 2, len, c);
        box(x + w - len, y, len, 2, c); box(x + w - 2, y, 2, len, c);
        box(x, y + h - 2, len, 2, c); box(x, y + h - len, 2, len, c);
        box(x + w - len, y + h - 2, len, 2, c); box(x + w - 2, y + h - len, 2, len, c);
        box(x + 3, y + 3, 2, 2, m); box(x + w - 5, y + 3, 2, 2, m);
        box(x + 3, y + h - 5, 2, 2, m); box(x + w - 5, y + h - 5, 2, 2, m);
    } else if (current_theme == THEME_DRAGON) {
        /* Imperial double gold corner blocks */
        const u32 g = colors[EDGE], d = 0xb87630ccu;
        GRRLIB_Rectangle(x + 3, y + 3, w - 6, h - 6, d, false);
        box(x, y, 5, 5, g); box(x + w - 5, y, 5, 5, g);
        box(x, y + h - 5, 5, 5, g); box(x + w - 5, y + h - 5, 5, 5, g);
        box(x + 2, y + 2, 2, 2, 0x36121affu); box(x + w - 4, y + 2, 2, 2, 0x36121affu);
        box(x + 2, y + h - 4, 2, 2, 0x36121affu); box(x + w - 4, y + h - 4, 2, 2, 0x36121affu);
    } else if (current_theme == THEME_INK) {
        /* Scroll jade end bars + tiny vermilion artist seal */
        const u32 j = alpha_color(colors[EDGE], 0xb8u);
        box(x - 1, y + 10, 2, h - 20, j);
        box(x + w - 1, y + 10, 2, h - 20, j);
        box(x + 6, y + 1, w - 12, 1, alpha_color(colors[EDGE], 0x70u));
        box(x + 6, y + h - 2, w - 12, 1, alpha_color(colors[EDGE], 0x70u));
        box(x + w - 8, y + 4, 4, 4, 0xc84534e8u);
    } else if (current_theme == THEME_WUXIA) {
        /* Antique bronze plaque double border & 4 brass rivets */
        const u32 b = colors[EDGE], dk = 0x5c3d22d8u;
        GRRLIB_Rectangle(x + 1, y + 1, w - 2, h - 2, alpha_color(b, 0x80u), false);
        GRRLIB_Rectangle(x + 3, y + 3, w - 6, h - 6, dk, false);
        box(x + 2, y + 2, 4, 4, dk); box(x + 3, y + 3, 2, 2, b);
        box(x + w - 6, y + 2, 4, 4, dk); box(x + w - 5, y + 3, 2, 2, b);
        box(x + 2, y + h - 6, 4, 4, dk); box(x + 3, y + h - 5, 2, 2, b);
        box(x + w - 6, y + h - 6, 4, 4, dk); box(x + w - 5, y + h - 5, 2, 2, b);
    }
}

static void draw_panel(int x, int y, int w, int h) {
    box(x + 2, y + 3, w, h, 0x00000050u);
    if (current_theme == THEME_ARCADE) {
        box(x, y, w, h, backdrop ? alpha_color(colors[PANEL], 0xa6u) : colors[PANEL]);
        GRRLIB_Rectangle(x, y, w, h, alpha_color(colors[EDGE], 0x90u), false);
        GRRLIB_Rectangle(x + 1, y + 1, w - 2, h - 2, 0xe866d845u, false);
        draw_theme_ornaments(x, y, w, h, 10);
    } else if (current_theme == THEME_DRAGON) {
        box(x, y, w, h, backdrop ? alpha_color(colors[PANEL], 0xa6u) : colors[PANEL]);
        GRRLIB_Rectangle(x, y, w, h, alpha_color(colors[EDGE], 0xb0u), false);
        draw_theme_ornaments(x, y, w, h, 8);
    } else if (current_theme == THEME_INK) {
        box(x, y, w, h, backdrop ? alpha_color(colors[PANEL], 0xa0u) : colors[PANEL]);
        GRRLIB_Rectangle(x, y, w, h, alpha_color(colors[EDGE], 0x68u), false);
        draw_theme_ornaments(x, y, w, h, 8);
    } else if (current_theme == THEME_WUXIA) {
        box(x, y, w, h, backdrop ? alpha_color(colors[PANEL], 0xa4u) : colors[PANEL]);
        GRRLIB_Rectangle(x, y, w, h, alpha_color(colors[EDGE], 0x9au), false);
        draw_theme_ornaments(x, y, w, h, 8);
    } else {
        box(x, y, w, h, backdrop ? alpha_color(colors[PANEL], 0xd8u) : colors[PANEL]);
        GRRLIB_Rectangle(x, y, w, h, alpha_color(colors[EDGE], backdrop ? 0x50u : 0x38u), false);
        box(x + 1, y + 1, w - 2, 1, alpha_color(colors[LIGHT], 0x22u));
    }
}

static void draw_art(GRRLIB_texImg *tex, int x, int y, int w, int h) {
    const guVector quad[4] = {{x, y, 0}, {x + w, y, 0}, {x + w, y + h, 0}, {x, y + h, 0}};
    GRRLIB_DrawImgQuad(quad, tex, 0xffffffff);
}

/* Original platform silhouettes on a 24x24 grid for fallback and Retro Rack mode. */
static void platform_icon(unsigned id, int x, int y, int scale, u32 ink, u32 cut) {
#define PIX(X,Y,W,H,C) box(x+(X)*scale,y+(Y)*scale,(W)*scale,(H)*scale,C)
    if (!id) {
        PIX(3,3,8,8,0xe85a68ff); PIX(13,3,8,8,0x998ef2ff);
        PIX(3,13,8,8,0x52c2f2ff); PIX(13,13,8,8,0xf2c252ff);
    } else if (id == 1) {
        PIX(1,5,22,14,0x8c1e2eff); PIX(3,7,18,10,0xe8cb80ff);
        PIX(5,9,2,6,cut); PIX(3,11,6,2,cut);
        PIX(14,11,2,2,cut); PIX(17,9,2,2,cut);
    } else if (id == 2) {
        PIX(1,7,22,10,ink); PIX(3,5,18,14,ink);
        PIX(6,9,2,6,cut); PIX(4,11,6,2,cut);
        PIX(16,8,2,2,0x3a7be8ff); PIX(14,11,2,2,0x27b562ff);
        PIX(18,11,2,2,0xe8404dff); PIX(16,14,2,2,0xf2c42eff);
    } else if (id == 3) {
        PIX(1,5,22,14,0x5d52ccff); PIX(7,7,10,9,0x55d8ffff);
        PIX(3,10,2,4,cut); PIX(2,11,4,2,cut);
        PIX(18,11,2,2,0xe2e6f5ff); PIX(20,9,2,2,0xe2e6f5ff);
    } else if (id == 4) {
        /* PGM cartridge PCB */
        PIX(3,3,18,14,0xcf3f30ff); PIX(5,5,14,10,0x261814ff);
        PIX(7,7,10,6,0xf2b54eff); PIX(5,18,2,4,0xffd66bff);
        PIX(9,18,2,4,0xffd66bff); PIX(13,18,2,4,0xffd66bff); PIX(17,18,2,4,0xffd66bff);
    } else if (id == 5) {
        /* Psikyo vertical fighter */
        PIX(11,2,2,16,0xf2faffff); PIX(9,6,6,8,0x73f0b5ff);
        PIX(3,11,18,3,0xf2faffff); PIX(5,14,4,2,0x27b887ff);
        PIX(15,14,4,2,0x27b887ff); PIX(10,18,4,4,0x73f0b5ff);
    } else if (id == 6) {
        /* MAME upright arcade cabinet */
        PIX(5,2,14,3,0xf5b842ff); PIX(5,5,14,9,ink);
        PIX(7,7,10,5,0x45b8f5ff); PIX(4,14,16,3,0x263a5eff);
        PIX(6,17,12,5,ink); PIX(15,18,2,2,0xff5252ff);
    } else if (id == 7) {
        /* FBNeo arcade PCB */
        PIX(2,4,20,15,0x49336bff); PIX(5,6,14,10,0xfca477ff);
        PIX(8,8,8,6,cut); PIX(5,19,14,2,0xfca477ff);
    } else if (id == 8) {
        /* CPS 6-button stick deck */
        PIX(2,6,20,13,0x1d4ea3ff); PIX(3,7,18,11,cut);
        PIX(6,4,4,4,0xe83b46ff); PIX(7,8,2,6,0xe2eaf6ff);
        PIX(12,9,2,2,0x4da0ffff); PIX(15,8,2,2,0xf7c93bff); PIX(18,9,2,2,0xf24854ff);
        PIX(12,13,2,2,0x4da0ffff); PIX(15,12,2,2,0xf7c93bff); PIX(18,13,2,2,0xf24854ff);
    } else if (id == 9) {
        /* Neo Geo gold-trimmed 4-button deck */
        PIX(2,6,20,13,0xe6c068ff); PIX(3,7,18,11,0x1c1d24ff);
        PIX(6,4,4,4,0xe6c068ff); PIX(7,8,2,6,0xd8c290ff);
        PIX(11,13,2,2,0xe83845ff); PIX(13,11,2,2,0xf2c029ff);
        PIX(16,10,2,2,0x22b86aff); PIX(19,10,2,2,0x2b86f0ff);
    } else {
        /* Generic cartridge/handheld badge for newly added systems. */
        PIX(2,4,20,15,ink); PIX(5,6,14,10,cut);
        PIX(7,8,10,5,0x6cead0ff); PIX(6,20,12,2,ink);
    }
#undef PIX
}

static void draw_cover(const Game *g, int x, int y, bool compact) {
    const float scale_y = compact ? 0.52f : 1.25f;
    const float scale_x = scale_y * (widescreen ? 0.75f : 1.0f);
    const int w = (int)(COVER_W * scale_x), h = (int)(COVER_H * scale_y);
    if (cover_ready) {
        box(x - w / 2 + 2, y + 3, w, h, 0x00000060u);
        GRRLIB_Rectangle(x - w / 2 - 1, y - 1, w + 2, h + 2, alpha_color(colors[EDGE], 0x68u), false);
        draw_art(cover, x - w / 2, y, w, h);
        if (current_theme >= THEME_ARCADE)
            draw_theme_ornaments(x - w / 2 - 2, y - 2, w + 4, h + 4, 8);
    } else {
        const int bx = x - w / 2 + 6, by = y + 4, bw = w - 12, bh = h - 8;
        box(bx + 2, by + 3, bw, bh, 0x00000048u);
        box(bx, by, bw, bh, alpha_color(colors[BG], 0xecu));
        box(bx, by, bw, compact ? 4 : 6, alpha_color(colors[EDGE], 0xd8u));
        GRRLIB_Rectangle(bx, by, bw, bh, alpha_color(colors[EDGE], 0x60u), false);
        if (current_theme >= THEME_ARCADE)
            draw_theme_ornaments(bx, by, bw, bh, 7);
        unsigned id = 1;
        while (id < sizeof(systems) / sizeof(*systems) && strcmp(g->system, systems[id])) ++id;
        if (id >= sizeof(systems) / sizeof(*systems)) id = 0;
        if (!compact && theme_logo && system_idx == id && current_theme >= THEME_CUSTOM) {
            const int lw = widescreen ? 76 : 100;
            const int lh = 38;
            draw_art(theme_logo, x - lw / 2, y + h / 2 - 42, lw, lh);
        } else if (current_theme == THEME_RACK || current_theme >= THEME_GALLERY) {
            const int scale = compact ? 1 : 2;
            platform_icon(id, x - 12 * scale, y + (compact ? 32 : h / 2 - 48), scale, colors[EDGE], colors[BG]);
        } else {
            label(x - 18, y + h / 2 - 28, g->system, 17, colors[EDGE], 60);
        }
        if (!compact) {
            label(x - 36, y + h / 2 + 12, "暂无封面", 18, colors[MUTED], 90);
            label(x - 24, y + h / 2 + 38, g->system, 13, alpha_color(colors[EDGE], 0xccu), 56);
        }
    }
}

#define RESUME_LIMIT 768
#define RESUME_FILE DATA_DIR "resume.txt"
#define RESUME_BACKUP DATA_DIR "resume.bak"
#define RESUME_TEMP DATA_DIR "resume.tmp"
static bool resume_from_backup;

static bool restore_selection_from(const char *path, const char *note) {
    size_t size;
    char *state = (char *)read_asset(path, RESUME_LIMIT, &size);
    if (!state) return false;
    bool restored = false;
    const char header[] = "EWRET1\n";
    if (size < sizeof(header) + 4 || memchr(state, 0, size) ||
        memcmp(state, header, sizeof(header) - 1)) goto end;
    char *tab = state + sizeof(header) - 1;
    size_t tab_index = 0;
    unsigned digits = 0;
    while (*tab >= '0' && *tab <= '9' && digits < 3) {
        tab_index = tab_index * 10 + (size_t)(*tab++ - '0');
        ++digits;
    }
    if (!digits || *tab != '\n' || tab_index >= sizeof(systems) / sizeof(*systems)) goto end;
    char *search = tab + 1;
    char *rom = strchr(search, '\n');
    if (!rom || (size_t)(rom - search) >= sizeof(query)) goto end;
    *rom++ = 0;
    for (char *q = search; *q; ++q)
        if (!((*q >= 'A' && *q <= 'Z') || (*q >= '0' && *q <= '9'))) goto end;
    char *last = strchr(rom, '\n');
    if (!last || last[1]) goto end;
    *last = 0;
    if (!*rom || !safe_cover_path(rom)) goto end;
    if (tab_index) {
        for (size_t i = 0; i < catalogue.count; ++i) {
            const Game *g = &catalogue.games[i];
            if (strcmp(g->path, rom)) continue;
            for (size_t j = 1; j < sizeof(systems)/sizeof(*systems); ++j)
                if (!strcmp(g->system, systems[j])) { tab_index = j; break; }
            break;
        }
    }
    const size_t count = catalog_search(&catalogue, search, systems[tab_index], results);
    for (size_t i = 0; i < count; ++i) {
        if (!strcmp(catalogue.games[results[i]].path, rom)) {
            system_idx = tab_index;
            refresh_platform_theme();
            strcpy(query, search);
            matches = count;
            selection = i;
            list_top = i >= ROWS ? i - ROWS + 1 : 0;
            checkpoint("RESUME", note);
            restored = true;
            break;
        }
    }
end:
    free(state);
    return restored;
}

static void restore_selection(void) {
    if (!sd_mounted || sample_mode) return;
    if (restore_selection_from(RESUME_FILE, "restored selection")) return;
    resume_from_backup = restore_selection_from(RESUME_BACKUP, "restored selection from backup");
    if (!resume_from_backup)
        refresh();  // A stale resume may have replaced the result index while searching.
}

static bool save_selection(const Game *g) {
    char record[RESUME_LIMIT + 1];
    const int length = snprintf(record, sizeof(record), "EWRET1\n%u\n%s\n%s\n",
                                (unsigned)system_idx, query, g->path);
    if (length < 0 || (size_t)length >= sizeof(record)) {
        checkpoint("RESUME", "state too long");
        return false;
    }
    FILE *state = fopen(RESUME_TEMP, "wb");
    if (!state) {
        checkpoint("RESUME", "cannot open temporary state");
        return false;
    }
    const bool written = fwrite(record, 1, (size_t)length, state) == (size_t)length;
    if (fclose(state) || !written) goto failed;
    if (resume_from_backup) {
        // Do not replace a usable backup with the stale or damaged live record.
        if (remove(RESUME_FILE) && errno != ENOENT) goto failed;
    } else if (rename(RESUME_FILE, RESUME_BACKUP) != 0 && errno != ENOENT) {
        // FAT may not replace the destination. The live state is still intact.
        if (errno != EEXIST || remove(RESUME_BACKUP) || rename(RESUME_FILE, RESUME_BACKUP))
            goto failed;
    }
    if (rename(RESUME_TEMP, RESUME_FILE) != 0) goto failed;
    checkpoint("RESUME", "selection saved");
    return true;
failed:
    remove(RESUME_TEMP);
    checkpoint("RESUME", "state write failed");
    return false;
}

typedef struct {
    const char *system, *dol, *ext, *alt_ext;
    const char *format_error, *missing_error, *preflight, *handoff;
} Emulator;

static const Emulator *emulator_for(const Game *g) {
    static const Emulator emulators[] = {
        {"FC", FC_BOOT_DOL, ".nes", NULL,
         "目前仅支持 .nes 文件", "未找到 FCE Ultra GX", "FC preflight", "starting FC emulator"},
        {"SFC", SFC_BOOT_DOL, ".sfc", ".smc",
         "目前仅支持 .sfc / .smc", "未找到 Snes9x GX", "SFC preflight", "starting SFC emulator"},
        {"GBA", GBA_BOOT_DOL, ".gba", ".zip",
         "支持 .gba / .zip", "未找到 Visual Boy Advance GX", "GBA preflight", "starting GBA emulator"},
        {"PGM", PGM_BOOT_DOL, ".zip", NULL,
         "街机只支持 .zip", "未找到 PGM 核心", "PGM preflight", "starting PGM core"},
        {"PSIKYO", PSIKYO_BOOT_DOL, ".zip", NULL,
         "街机只支持 .zip", "未找到彩京核心", "PSIKYO preflight", "starting PSIKYO core"},
        {M92_SYSTEM, M92_BOOT_DOL, ".zip", NULL,
         "目前只支持 .zip", "未找到 M92 核心", "M92 preflight", "starting M92 core"},
#define EW_EXTRA_EMU(i,f,e,m) {#i, DATA_DIR "cores/" f "/boot.dol", ".zip",NULL,"游戏格式不受支持","未找到 " #i " 核心",#i " preflight","starting " #i " core"},
        EW_CONSOLE_PLATFORMS(EW_EXTRA_EMU)
#undef EW_EXTRA_EMU
    };
#ifdef EW_UNIFIED_ARCADE
    static const Emulator generic_arcade = {NULL, NULL, ".zip", NULL, "街机游戏需要 ZIP 文件",
          "没有找到对应核心", "arcade preflight", "starting arcade core"};
    if (g && !sample_mode && ew_arcade_system(g->system)) return &generic_arcade;
#endif
    if (g && !sample_mode) for (size_t i = 0; i < sizeof(emulators) / sizeof(*emulators); ++i)
        if (!strcmp(g->system, emulators[i].system)) return &emulators[i];
    return NULL;
}

static bool unambiguous_rom(const char *folder, const char *base) {
    // Both emulators accept partial file names; don't launch a sibling by accident.
    DIR *dir = opendir(folder);
    if (!dir) return false;
    const size_t size = strlen(base);
    unsigned found = 0;
    for (struct dirent *entry; found < 2 && (entry = readdir(dir));) {
        if (entry->d_name[0] == '.') continue;
        for (const char *p = entry->d_name; *p; ++p) {
            if (!strncasecmp(p, base, size)) { ++found; break; }
        }
    }
    closedir(dir);
    return found == 1;
}

static bool arcade_path(const char *path, const char *prefix) {
    if (strncmp(path, prefix, strlen(prefix))) return false;
    const char *slash = strrchr(path, '/');
    const char *base = slash ? slash + 1 : path;
    if (!strcasecmp(base, "pgm.zip")) return false;  // BIOS, not a playable set
    const char *p = base;
    for (; (*p >= 'a' && *p <= 'z') || (*p >= '0' && *p <= '9') || *p == '_'; ++p) {}
    return p != base && !strcmp(p, ".zip");
}

#ifdef EW_RETURN_HANDOFF
static bool return_disabled(void) {
    FILE *f = fopen(RETURN_DISABLED_FILE, "rb");
    if (!f) return errno != ENOENT;
    fclose(f);
    return true;
}

static uint64_t configured_return(const Game *g, bool overridden) {
    if (!ew_return_launcher(g->system) || return_disabled()) {
        checkpoint("RETURN", "global return off or unsupported platform");
        return 0;
    }
    size_t len;
    char *record = (char *)read_asset(CHANNEL_RECORD, 17, &len);
    uint64_t candidate = 0;
    if (record) { channel_read(record, len, &candidate); free(record); }
    if (!candidate) {
        checkpoint("RETURN", "no selected channel");
        return 0;
    }
    u32 title_bytes = 0, ticket_views = 0;
    const bool found = ES_GetStoredTMDSize(candidate, &title_bytes) >= 0 && title_bytes &&
                       ES_GetNumTicketViews(candidate, &ticket_views) >= 0;
    if (ew_return_policy(candidate, IOS_GetVersion(), found, ticket_views) != EW_RETURN_READY) {
        checkpoint("RETURN", "selected channel unavailable; keeping existing exit");
        return 0;
    }
    char event[80];
    snprintf(event, sizeof(event), "configured channel callback for %s %s",
             overridden ? "custom" : "default", g->system);
    checkpoint("RETURN", event);
    return candidate;
}
#endif

static void launch_game(const Game *g) {
    const Emulator *emu = emulator_for(g);
    if (!emu) return;
    checkpoint("LAUNCH", emu->preflight);
    const bool m92 = !strcmp(g->system, M92_SYSTEM);
#ifdef EW_UNIFIED_ARCADE
    const bool routed = ew_arcade_system(g->system);
    const ArcadeRoute *route = routed ? ew_arcade_route(g->path) : NULL;
#else
    const bool routed = false;
    const ArcadeRoute *route = NULL;
#endif
    const char *arcade = !strcmp(g->system,"PGM") ? "pgm/" :
        (!strcmp(g->system,"PSIKYO") ? "psikyo/" : m92 ? "mame2003/" : NULL);
    const bool is_arcade = arcade || routed;
    if (!safe_cover_path(g->path)) {
        launch_error = "游戏路径无效";
        checkpoint("LAUNCH_FAIL", "unsafe ROM path");
        return;
    }
    const char *ext = strrchr(g->path,'.');
    const EwConsole *extra=ew_console_for_system(g->system);
    const bool gba_system = !strcmp(g->system, "GBA");
    const GbaArchive gba = gba_system ? gba_archive_kind(g->path) : GBA_ARCHIVE_NONE;
    const bool regular_format = ext && (!strcasecmp(ext,emu->ext) ||
        (emu->alt_ext && !strcasecmp(ext,emu->alt_ext)));
    if (extra ? ew_console_for_path(g->path)!=extra :
        gba_system ? (!gba && (!ext || strcasecmp(ext, ".gba"))) : !regular_format) {
        launch_error = emu->format_error;
        checkpoint("LAUNCH_FAIL", "unsupported ROM extension");
        return;
    }
    bool arcade_ok = !arcade || arcade_path(g->path,arcade);
#ifdef EW_PGM_LIBRARY_TEST
    if (!arcade_ok && !strcmp(g->system, "PGM"))
        arcade_ok = arcade_path(g->path, "pgm_batch_test/");
#endif
    if (routed ? (!route || strcmp(route->system,g->system)) : (!arcade_ok || (m92 && !m92_launchable(g->path)))) {
        launch_error = "保留原集合的小写 ZIP 文件名";
        checkpoint("LAUNCH_FAIL", "invalid arcade set path");
        return;
    }
    char folder[544];
    snprintf(folder,sizeof(folder),ROM_ROOT "%s",g->path);
    if (gba && !gba_archive_valid(folder, gba)) {
        launch_error = "压缩包无效，请检查 ROM";
        checkpoint("LAUNCH_FAIL", "invalid GBA archive");
        return;
    }
    FILE *rom = fopen(folder,"rb");
    unsigned char header[4];
    const bool zipped = gba == GBA_ARCHIVE_ZIP || is_arcade || (extra && ext && !strcasecmp(ext,".zip"));
    const size_t read = rom ? fread(header, 1, zipped ? sizeof(header) : 1, rom) : 0;
    const bool found = read != 0;
    if (rom) fclose(rom);
    if (!found) {
        launch_error = "找不到游戏文件";
        checkpoint("LAUNCH_FAIL", "ROM missing or empty under sd:/roms");
        return;
    }

    if (zipped && (read != sizeof(header) || memcmp(header,"PK\003\004",sizeof(header)))) {
        launch_error = "文件不是可读的 ZIP";
        checkpoint("LAUNCH_FAIL", "invalid arcade ZIP header");
        return;
    }

    // The upstream autoboot argument pair is the ROM's actual directory and basename.
    char *base = strrchr(folder, '/');
    if (!base) {
        launch_error = "游戏路径无效";
        checkpoint("LAUNCH_FAIL", "missing path separator");
        return;
    }
    *base++ = 0;
    if (!is_arcade && !extra && !unambiguous_rom(folder, base)) {
        launch_error = "游戏文件名重复或相似";
        checkpoint("LAUNCH_FAIL", "directory could not confirm unique ROM name");
        return;
    }
    LaunchOverride selected_launcher;
    const enum LaunchScope scope = launch_for_game(launcher_config, g->system, g->path, &selected_launcher);
    const bool overridden = scope != LAUNCH_DEFAULT;
    const char *boot = overridden ? selected_launcher.dol : route ? route->dol : emu->dol;
    if (!boot) return;
    const enum LaunchMode mode = overridden ? selected_launcher.mode : (extra && extra->full_path ? LAUNCH_PATH : LAUNCH_SPLIT);
    char full_path[544];
    snprintf(full_path, sizeof(full_path), ROM_ROOT "%s", g->path);
    const char *args[] = {boot, mode == LAUNCH_SPLIT ? folder : full_path, base, NULL};
    unsigned argc = mode == LAUNCH_MENU ? 1u : mode == LAUNCH_PATH ? 2u : 3u;
#ifdef EW_RETURN_HANDOFF
    const bool explicit_return = argc == 3 && (route ?
        ((!strcmp(boot,route->dol) && strcmp(boot,EW_CPS3_FBA_DOL)) ||
         (!strcmp(route->dol,EW_CPS3_FBA_DOL) && !strcmp(boot,EW_CPS3_FBNEO_DOL))) :
        ((!strcmp(g->system, M92_SYSTEM) && !strcmp(boot, M92_BOOT_DOL))
#ifdef EW_TOKEN_PGM_PSIKYO
          || (!strcmp(g->system,"PGM") && !strcmp(boot,PGM_BOOT_DOL))
          || (!strcmp(g->system,"PSIKYO") && !strcmp(boot,PSIKYO_BOOT_DOL))
#endif
        ));
    char m92_return[sizeof(EW_M92_RETURN_PREFIX) + 16];
    const bool selection_saved = explicit_return && save_selection(g);
    if (selection_saved) {
        const uint64_t target = configured_return(g, overridden);
        if (target) {
            memcpy(m92_return, EW_M92_RETURN_PREFIX, sizeof(EW_M92_RETURN_PREFIX)-1);
            channel_hex(target, m92_return + sizeof(EW_M92_RETURN_PREFIX)-1);
            args[argc++] = m92_return;
            checkpoint("RETURN", "arcade exit argument armed");
        }
    }
#endif
    if (overridden) checkpoint("LAUNCHER", scope == LAUNCH_GAME ? "custom emulator selected for game" : "custom emulator selected for platform");
    const ChainResult result = chain_prepare(args,argc);
    switch (result) {
        case CHAIN_READY: break;
        case CHAIN_MISSING:
            launch_error = overridden ? "自定义模拟器文件不存在" : emu->missing_error;
            checkpoint("LAUNCH_FAIL","emulator DOL missing");
            return;
        case CHAIN_INVALID:
            launch_error = "此模拟器文件不兼容";
            checkpoint("LAUNCH_FAIL","invalid or unsupported emulator DOL");
            return;
        default:
            launch_error = "无法准备启动数据";
            checkpoint("LAUNCH_FAIL","staging or argument failure");
            return;
    }
#ifdef EW_RETURN_HANDOFF
    const bool saved = explicit_return ? selection_saved : save_selection(g);
    if (!saved) checkpoint("RETURN", "selection not saved; keeping existing exit");
    const uint64_t return_target = saved && !explicit_return ? configured_return(g, overridden) : 0;
#else
    (void)save_selection(g);
#endif
    checkpoint("HANDOFF", emu->handoff);
    if (sd_mounted && !sample_mode &&
        !user_list_touch(&recent_list, g->path, RECENT_FILE, RECENT_TEMP, RECENT_BACKUP))
        checkpoint("LISTS", "recent save failed");
    WPAD_Shutdown();
    GRRLIB_Exit();
    fatUnmount("sd:");
#ifdef EW_RETURN_HANDOFF
    chain_boot_return(return_target);
#else
    chain_boot();
#endif
}

#ifdef EW_CHANNEL_SCAN_TEST
#define CHANNEL_TEMP DATA_DIR "return-candidate.tmp"
#define CHANNEL_LIMIT 4096u
#define CHANNEL_ROWS 6
static bool channel_menu;
static uint64_t *channel_ids;
static size_t channel_count, channel_selected, channel_top;
static uint64_t channel_saved;
static const char *channel_note;
static s32 channel_error;
#ifdef EW_RETURN_HANDOFF
static bool channel_return_off;
static void toggle_global_return(void) {
    if (!sd_mounted) return;
    if (channel_return_off) {
        if (remove(RETURN_DISABLED_FILE) && errno != ENOENT) goto fail;
    } else {
        FILE *f = fopen(RETURN_DISABLED_FILE, "wb");
        if (!f) goto fail;
        if (fclose(f)) goto fail;
    }
    channel_return_off = return_disabled();
    channel_note = channel_return_off ? "退出后返回已关闭" : "退出后返回已开启";
    return;
fail:
    channel_note = "无法保存，请检查 SD 卡";
}
#endif

static void scan_channels(void) {
    free(channel_ids);
    channel_ids = NULL;
    channel_count = channel_selected = channel_top = 0;
    channel_saved = 0;
    channel_error = 0;
    channel_note = NULL;
#ifdef EW_RETURN_HANDOFF
    channel_return_off = return_disabled();
#endif
    if (sd_mounted) {
        size_t bytes;
        char *record = (char *)read_asset(CHANNEL_RECORD, 17, &bytes);
        if (record) {
            channel_read(record, bytes, &channel_saved);
            free(record);
        }
    }

    u32 count = 0;
    channel_error = ES_GetNumTitles(&count);
    if (channel_error < 0) goto fail;
    if (count > CHANNEL_LIMIT) { channel_note = "频道数量超出上限"; goto fail; }
    if (count) {
        const size_t bytes = ((size_t)count * sizeof(*channel_ids) + 31u) & ~(size_t)31u;
        channel_ids = memalign(32, bytes);
        if (!channel_ids) { channel_note = "内存不足"; goto fail; }
        channel_error = ES_GetTitles(channel_ids, count);
        if (channel_error < 0) { free(channel_ids); channel_ids = NULL; goto fail; }
        channel_count = channel_filter(channel_ids, count);
    }
    for (size_t i = 0; i < channel_count; ++i) {
        if (channel_ids[i] != channel_saved) continue;
        channel_selected = i;
        channel_top = i >= CHANNEL_ROWS ? i - CHANNEL_ROWS + 1 : 0;
        break;
    }
    checkpoint("CHANNEL_SCAN", channel_count ? "installed candidates available" : "no application channels");
    return;
fail:
    checkpoint("CHANNEL_SCAN", "read denied or unavailable");
}

static void select_channel(void) {
    if (!channel_count || !sd_mounted) return;
    const uint64_t id = channel_ids[channel_selected];
    char hex[17];
    channel_hex(id, hex);
    FILE *out = fopen(CHANNEL_TEMP, "wb");
    if (!out) goto fail;
    const int written = fprintf(out, "%s\n", hex);
    if (fclose(out) || written != 17) goto fail;
    if (rename(CHANNEL_TEMP, CHANNEL_RECORD) &&
        (errno != EEXIST || remove(CHANNEL_RECORD) || rename(CHANNEL_TEMP, CHANNEL_RECORD)))
        goto fail;
    channel_saved = id;
#ifdef EW_RETURN_HANDOFF
    channel_note = "已保存返回频道";
#else
    channel_note = "已保存候选，未启用自动返回";
#endif
    checkpoint("CHANNEL_SCAN", "candidate saved to SD only");
    return;
fail:
    remove(CHANNEL_TEMP);
    channel_note = "无法保存，请检查 SD 卡";
    checkpoint("CHANNEL_SCAN", "candidate save failed");
}

static void draw_channels(void) {
    char line[120];
    GRRLIB_FillScreen(colors[BG]);
    label(38, 34, "已安装频道", 29, colors[LIGHT], 564);
    label(38, 80, "只读扫描。候选频道不一定是转发器。", 17, colors[MUTED], 564);
    box(38, 116, 564, 270, colors[PANEL]);
    if (channel_error < 0) {
        snprintf(line, sizeof(line), "无法读取频道 (%d)", (int)channel_error);
        label(54, 135, line, 22, colors[EDGE], 530);
    } else if (!channel_count) {
        label(54, 135, channel_note ? channel_note : "没有找到候选频道", 22, colors[LIGHT], 530);
    }
    for (size_t i = channel_top; i < channel_count && i - channel_top < CHANNEL_ROWS; ++i) {
        const int y = 121 + (int)(i - channel_top) * 42;
        char code[5], hex[17];
        channel_code(channel_ids[i], code);
        channel_hex(channel_ids[i], hex);
        if (i == channel_selected) box(43, y, 554, 38, colors[FOCUS]);
        snprintf(line, sizeof(line), "%s     %s%s", code, hex,
                 channel_ids[i] == channel_saved ? "    [已选]" : "");
        label(54, y + 5, line, 20, colors[LIGHT], 530);
    }
    if (channel_note && channel_count) label(38, 396, channel_note, 17, colors[EDGE], 564);
    else if (!sd_mounted) label(38, 396, "没有 SD 卡，无法保存", 17, colors[EDGE], 564);
    label(38, 427, "方向键 选择    A 保存频道    1 / X 重扫    B 返回", 17, colors[LIGHT], 564);
#ifdef EW_RETURN_HANDOFF
    label(38, 451, channel_return_off ? "减号 / L：退出后返回（关闭）" :
          (channel_saved ? "减号 / L：退出后返回（开启）" : "减号 / L：退出后返回（待选择频道）"),
          15, colors[MUTED], 564);
#endif
    GRRLIB_Render();
    GX_DrawDone();
}
#endif

static void draw_scan_settings(void) {
    marquee_title = NULL;
    GRRLIB_FillScreen(colors[BG]);
    if (backdrop) draw_art(backdrop, 0, 0, 640, 480);
    label(48, 37, "游戏库扫描", 27, colors[LIGHT], 545);
    box(42, 118, 556, 167, colors[PANEL]);
    const char *rows[] = { "立即扫描", scan_auto ? "启动自动扫描：开" : "启动自动扫描：关" };
    for (unsigned i = 0; i < 2; ++i) {
        const int y = 136 + 64 * (int)i;
        if (scan_choice == i) box(53, y, 533, 52, colors[FOCUS]);
        label(68, y + 10, rows[i], 22, scan_choice == i ? colors[EDGE] : colors[LIGHT], 503);
    }
    if (scan_counts_visible) {
        const char *const names[] = {"FC", "SFC", "GBA", "PGM", "彩京", "MAME"
#ifdef EW_UNIFIED_ARCADE
            , "FBNeo", "CPS", "Neo Geo"
#define EW_SCAN_NAME(i,f,e,m) , #i
            EW_CONSOLE_PLATFORMS(EW_SCAN_NAME)
#undef EW_SCAN_NAME
#endif
        };
        label(53, 301, "已识别 ROM", 16, colors[MUTED], 130);
        char total[88];
        for (int i = 0; i < SCAN_SYSTEMS; ++i) {
            const int columns=SCAN_SYSTEMS>20?11:(SCAN_SYSTEMS>10?10:SCAN_SYSTEMS);
            const int w=535/columns, x=53+(i%columns)*w;
            const int y=323+(i/columns)*25;
            const bool active=scan_running && scan_counts.current==i;
            box(x,y,w-3,24,colors[active?FOCUS:PANEL]);
            snprintf(total,sizeof(total),"%s %zu",names[i],scan_counts.found[i]);
            label(x+2,y+5,total,11,colors[active?EDGE:LIGHT],(unsigned)(w-5));
        }
        snprintf(total, sizeof(total), "已检查 %zu 项%s", scan_counts.entries,
                 scan_running ? "，正在扫描..." : "");
        label(53, 383, scan_running ? total : (*scan_message ? scan_message : total),
              16, colors[MUTED], 535);
    } else {
        label(53, 313, *scan_message ? scan_message : "关闭后读取上次列表，新 ROM 使用立即扫描", 17, colors[MUTED], 535);
    }
    if (!scan_running) label(53, 427, "上下 选项    A 确认    B 返回", 17, colors[LIGHT], 535);
    GRRLIB_Render();
    GX_DrawDone();
}

static void toggle_scan_auto(void) {
    if (!sd_mounted) {
        snprintf(scan_message, sizeof(scan_message), "没有 SD 卡，无法保存");
        return;
    }
    if (!scan_auto) {
        if (remove(SCAN_MANUAL) && errno != ENOENT) goto failed;
    } else {
        if (!sample_mode && !preserve_list(&catalogue)) goto failed;
        FILE *f = fopen(SCAN_MANUAL, "wb");
        if (!f) goto failed;
        const bool wrote = fputs("manual\n", f) >= 0;
        const int closed = fclose(f);
        if (!wrote || closed) {
            (void)remove(SCAN_MANUAL);
            goto failed;
        }
    }
    scan_auto = !scan_auto;
    checkpoint("SCAN_MODE", scan_auto ? "on" : "off");
    snprintf(scan_message, sizeof(scan_message), "设置已保存");
    return;
failed:
    snprintf(scan_message, sizeof(scan_message), "保存失败，原设置不变");
}

static void scan_now(void) {
    if (!sd_mounted || !scan_root_ready()) {
        snprintf(scan_message, sizeof(scan_message), "找不到 SD 卡的 ROM 目录");
        return;
    }
    char selected[512] = "";
    if (matches) snprintf(selected, sizeof(selected), "%s", catalogue.games[results[selection]].path);
    snprintf(scan_message, sizeof(scan_message), "正在扫描，请稍候...");
    Catalog fresh = {0};
    bool invalid = false;
    (void)read_base_list(&fresh, &invalid);
    if (invalid) {
        snprintf(scan_message, sizeof(scan_message), "当前目录清单无效，保留上次列表");
        return;
    }
    (void)scan_roms(&fresh);
    if (scan_counts.failed) {
        catalog_free(&fresh);
        snprintf(scan_message, sizeof(scan_message), "扫描失败，保留上次列表");
        checkpoint("SCAN", "failed; kept previous list");
        return;
    }
    const bool saved = preserve_list(&fresh);
    memset(title_layouts, 0, sizeof(title_layouts));
    next_title_layout = 0;
    detail_title_src = NULL;
    catalog_free(&catalogue);
    catalogue = fresh;
    sample_mode = false;
    reset_cover_cache();
    marquee_title = NULL;
    refresh();
    for (size_t i = 0; *selected && i < matches; ++i) {
        if (strcmp(catalogue.games[results[i]].path, selected)) continue;
        selection = i;
        list_top = i >= ROWS ? i - (ROWS - 1) : 0;
        break;
    }
    snprintf(scan_message, sizeof(scan_message), saved ? "扫描完成：%zu 项，已保存" :
             "扫描完成：%zu 项，未能保存", catalogue.count);
    checkpoint("SCAN_CACHE", saved ? "saved" : "write failed");
}

static void open_delete_game(const Game *g) {
    if (!g || !sd_mounted || sample_mode || !safe_cover_path(g->path)) return;
    snprintf(delete_path, sizeof(delete_path), "%s", g->path);
    snprintf(delete_title, sizeof(delete_title), "%s", g->title);
    delete_choice = 0;
    delete_stage = 1;
    delete_note = NULL;
    checkpoint("DELETE", "first confirmation");
}

static void commit_delete_game(void) {
    if (!matches || !sd_mounted || sample_mode ||
        strcmp(catalogue.games[results[selection]].path, delete_path)) {
        delete_note = "游戏已变更，取消删除";
        goto result;
    }
    Catalog base = {0};
    bool invalid = false;
    const bool has_base = read_base_list(&base, &invalid);
    struct stat st;
    if (invalid || (!has_base && (!stat(BASE_CATALOG, &st) || errno != ENOENT))) {
        delete_note = "目录清单读取失败，未删除";
        goto result;
    }
    const RomDeleteResult outcome = rom_delete_file(ROM_ROOT, &catalogue.games[results[selection]]);
    if (outcome != ROM_DELETE_DONE && outcome != ROM_DELETE_ABSENT) {
        catalog_free(&base);
        delete_note = "删除失败，原文件保留";
        checkpoint("DELETE", "refused or file error");
        goto result;
    }
    bool saved = true;
    if (has_base && catalog_remove_path(&base, delete_path))
        saved = preserve_catalog(&base, BASE_CATALOG, BASE_TEMP, BASE_BACKUP, false);
    catalog_free(&base);
    (void)catalog_remove_path(&catalogue, delete_path);
    saved = preserve_list(&catalogue) && saved;
    if (user_list_has(&favorites, delete_path))
        saved = user_list_toggle(&favorites, delete_path, FAV_FILE, FAV_TEMP, FAV_BACKUP) && saved;
    if (user_list_has(&recent_list, delete_path))
        saved = user_list_toggle(&recent_list, delete_path, RECENT_FILE, RECENT_TEMP, RECENT_BACKUP) && saved;
    if (arcade_marks_get(&arcade_marks, delete_path))
        saved = arcade_marks_edit(&arcade_marks, delete_path, ROM_NO_STATUS, ARCADE_MARK_FILE, ARCADE_MARK_TEMP, ARCADE_MARK_BACKUP) && saved;
    memset(title_layouts, 0, sizeof(title_layouts));
    next_title_layout = 0;
    detail_title_src = NULL;
    reset_cover_cache();
    marquee_title = NULL;
    launch_error = NULL;
    refresh_near(selection);
    delete_note = saved ? "已删除游戏和对应记录" : "文件已删除，记录保存失败，请重新扫描";
    checkpoint("DELETE", saved ? "ROM and lists updated" : "ROM removed; list write failed");
result:
    delete_stage = 3;
}

static void draw_delete_game(void) {
    marquee_title = NULL;
    GRRLIB_FillScreen(colors[BG]);
    if (backdrop) draw_art(backdrop, 0, 0, 640, 480);
    box(38, 55, 564, 370, colors[PANEL]);
    label(54, 74, delete_stage == 1 ? "删除游戏  1 / 2" :
          delete_stage == 2 ? "再次确认  2 / 2" : "删除结果", 26, colors[EDGE], 530);
    title_label(54, 120, delete_title, 22, colors[LIGHT], 530);
    const char *filename = strrchr(delete_path, '/');
    char parent[512];
    snprintf(parent, sizeof(parent), "%.*s", filename ? (int)(filename-delete_path) : 0, delete_path);
    label(54, 158, parent, 16, colors[MUTED], 530);
    label(54, 181, filename ? filename+1 : delete_path, 17, colors[LIGHT], 530);
    if (delete_stage == 3) {
        label(54, 243, delete_note, 19, colors[EDGE], 530);
        label(54, 384, "A / B 返回", 17, colors[LIGHT], 530);
    } else {
        label(54, 215, delete_stage == 1 ? "仅删除选中 ROM，保留存档" :
              "文件删除后无法恢复！", 18, 0xf6aa92ff, 530);
        for (unsigned i = 0; i < 2; ++i) {
            int y = 258 + 57*(int)i;
            if (delete_choice == i) box(54, y, 532, 47, colors[FOCUS]);
            label(66, y+10, i ? "确认删除" : "取消", 23, i ? 0xf6aa92ff : colors[LIGHT], 510);
        }
        label(54, 384, "上下 选择    A 确认    B 取消", 17, colors[LIGHT], 530);
    }
    GRRLIB_Render();
    GX_DrawDone();
}

static void handle_delete_game(u32 b) {
    if (delete_stage == 3) {
        if (b & (KEY_A | KEY_B | KEY_HOME)) delete_stage = 0;
    } else if (b & (KEY_B | KEY_HOME)) delete_stage = 0;
    else if (b & KEY_UP) delete_choice = 0;
    else if (b & KEY_DOWN) delete_choice = 1;
    else if (b & KEY_A) {
        if (!delete_choice) delete_stage = 0;
        else if (delete_stage == 1) {
            delete_stage = 2;
            delete_choice = 0; /* Both confirmations default to cancel. */
            checkpoint("DELETE", "second confirmation");
        } else if (delete_stage == 2) commit_delete_game();
    }
}

static void draw_arcade_marks(void) {
    marquee_title = NULL;
    GRRLIB_FillScreen(colors[BG]);
    if (backdrop) draw_art(backdrop, 0, 0, 640, 480);
    label(48, 37, "修改街机状态", 26, colors[LIGHT], 545);
    if (matches) {
        const Game *g = &catalogue.games[results[selection]];
        title_label(48, 85, g->title, 19, colors[MUTED], 540);
    }
    box(42, 124, 556, 225, colors[PANEL]);
    for (unsigned i = 0; i < sizeof(mark_choices)/sizeof(*mark_choices); ++i) {
        const int y = 134 + (int)i * 52;
        const RomStatus status = mark_choices[i];
        if (i == mark_choice) box(53, y, 533, 46, colors[FOCUS]);
        label(68, y + 8, status ? rom_status_label(status) : "恢复自动判定",
              20, status ? rom_status_color(status) : colors[LIGHT], 505);
    }
    label(53, 373, mark_note ? mark_note : "只修改当前游戏，重新扫描后仍保留",
          16, mark_note ? colors[EDGE] : colors[MUTED], 535);
    label(53, 426, "上下 选项    A 保存    B 取消", 17, colors[LIGHT], 535);
    GRRLIB_Render();
    GX_DrawDone();
}

static void open_arcade_marks(const Game *g) {
    const RomStatus saved = arcade_marks_get(&arcade_marks, g->path);
    mark_choice = 0;
    for (unsigned i = 1; i < sizeof(mark_choices)/sizeof(*mark_choices); ++i)
        if (mark_choices[i] == saved) mark_choice = i;
    mark_note = NULL;
    mark_menu = true;
    checkpoint("MARK", "selected game");
}

static void save_arcade_mark(void) {
    if (!matches) { mark_menu = false; return; }
    const Game *g = &catalogue.games[results[selection]];
    if (!arcade_editable(g)) { mark_menu = false; return; }
    const RomStatus status = mark_choices[mark_choice];
    if (!sd_mounted || !arcade_marks_edit(&arcade_marks, g->path, status,
                                           ARCADE_MARK_FILE, ARCADE_MARK_TEMP, ARCADE_MARK_BACKUP)) {
        mark_note = "保存失败，原状态不变";
        checkpoint("MARK", "save failed");
        return;
    }
    checkpoint("MARK", status == ROM_ISSUE ? "saved problem" :
        status == ROM_WII_OK ? "saved playable" : status == ROM_UNVERIFIED ? "saved pending" : "reset to automatic");
    mark_menu = false;
    if (view_filter == FILTER_HIDE_ISSUE || view_filter == FILTER_PLAYABLE) refresh_near(selection);
}

enum { SET_THEME, SET_SCAN,
#ifdef EW_CHANNEL_SCAN_TEST
       SET_RETURN,
#endif
       SET_ABOUT, SETTINGS_MAIN_COUNT };

static void audit_media_covers(void) {
    media_ok = media_missing = media_bad = 0;
    media_scope_name = systems[system_idx] ? systems[system_idx] : "全部";
    media_scanned = true;
    if (sample_mode || !sd_mounted) return;
    const size_t expected = COVER_W * COVER_H * 4;
    for (size_t i = 0; i < catalogue.count; ++i) {
        const Game *g = &catalogue.games[i];
        if (systems[system_idx] && strcmp(g->system, systems[system_idx])) continue;
        if (!safe_cover_path(g->path)) { ++media_bad; continue; }
        char file[576];
        snprintf(file, sizeof(file), DATA_DIR "covers/%s.gx", g->path);
        FILE *in = fopen(file, "rb");
        if (!in) { ++media_missing; continue; }
        if (!fseek(in, 0, SEEK_END) && (size_t)ftell(in) == expected) ++media_ok;
        else ++media_bad;
        fclose(in);
    }
}

static void draw_settings(void) {
    marquee_title = NULL;
    GRRLIB_FillScreen(colors[BG]);
    if (backdrop) draw_art(backdrop, 0, 0, 640, 480);
    const char *title = settings_view == SETTINGS_THEME ? "主题" :
        settings_view == SETTINGS_ABOUT ? "关于" :
        settings_view == SETTINGS_INPUT ? "手柄设置" :
        settings_view == SETTINGS_MEDIA ? "封面管理" :
        settings_view == SETTINGS_FILTER ? "游戏列表" : "设置";
    box(42, 40, 4, 35, colors[EDGE]);
    label(56, 38, title, 29, colors[LIGHT], 450);
    draw_panel(42, 104, 556, 291);
    if (settings_view == SETTINGS_INDEX) {
        label(475, 47, settings_page ? "2 / 2" : "1 / 2", 19, colors[MUTED], 92);
        const char *const names[] = {"主题", "游戏库扫描",
#ifdef EW_CHANNEL_SCAN_TEST
            "返回频道",
#endif
            "关于"};
        const char *const values[] = {theme_names[current_theme], scan_auto ? "自动扫描：开" : "自动扫描：关",
#ifdef EW_CHANNEL_SCAN_TEST
            "选择频道及开关",
#endif
            "Emulation Wii"};
        unsigned count = settings_page ? 3 : SETTINGS_MAIN_COUNT;
        for (unsigned i = 0; i < count; ++i) {
            int y = 119 + i * 64;
            if (i == settings_row) { box(52, y, 536, 53, colors[FOCUS]); box(52, y, 4, 53, colors[EDGE]); }
            static const char *const page2_names[] = {"手柄设置", "封面管理", "游戏列表"};
            static const char *const page2_hints[] = {"按键与测试", "只读检测封面", "收藏、最近、筛选"};
            label(68, y + 11, settings_page ? page2_names[i] : names[i],
                  23, colors[LIGHT], 253);
            label(350, y + 13, settings_page ? page2_hints[i] : values[i], 17, colors[MUTED], 221);
        }
        label(48, 426, "上下 选择    左右 翻页    A 打开    B 返回", 17, colors[LIGHT], 544);
    } else if (settings_view == SETTINGS_THEME) {
        const unsigned page = theme_row / 4;
        label(475, 47, page ? "2 / 2" : "1 / 2", 19, colors[MUTED], 92);
        for (unsigned i = page * 4; i < page * 4 + 4 && i < THEME_COUNT; ++i) {
            int y = 116 + (int)(i % 4) * 56;
            if (i == theme_row) {
                box(52, y, 536, 48, colors[FOCUS]);
                box(52, y, 4, 48, colors[EDGE]);
            }
            const u32 *sw = i >= THEME_ARCADE ? curated_palettes[i - THEME_ARCADE] :
                            i == THEME_GALLERY ? gallery_palettes[system_idx] :
                            i == THEME_RACK ? rack_colors : default_colors;
            for (unsigned c = 0; c < 4; ++c) {
                int sx = 68 + (int)c * 14;
                box(sx, y + 15, 11, 18, sw[c]);
                GRRLIB_Rectangle(sx, y + 15, 11, 18, 0xffffff55u, false);
            }
            label(136, y + 10, theme_names[i], 22, colors[LIGHT], 220);
            if (i == current_theme) {
                box(474, y + 11, 86, 26, alpha_color(colors[EDGE], 0x38u));
                GRRLIB_Rectangle(474, y + 11, 86, 26, colors[EDGE], false);
                label(488, y + 15, "使用中", 16, colors[EDGE], 64);
            }
        }
        if (theme_note) label(62, 354, theme_note, 17, colors[EDGE], 509);
        else label(62, 354, current_theme == THEME_GALLERY ? "已启用机种图标与专属配色" :
                   "按 A 立即切换并保存主题偏好", 16, colors[MUTED], 509);
        label(48, 426, "上下 选择    左右 翻页    A 应用    B 返回", 17, colors[LIGHT], 544);
    } else if (settings_view == SETTINGS_INPUT) {
        static const char *const guide[][4] = {
            {"操作", "Wii 直柄", "经典手柄", "NGC 手柄"},
            {"移动 / 翻页", "方向键", "方向键/摇杆", "方向键/摇杆"},
            {"确认 / 返回", "A / B", "A / B", "A / B"},
            {"切换机种", "+ / -", "+ / -", "L / R"},
            {"收藏", "1", "X", "X"},
            {"设置 / 标记", "2", "Y", "Y"},
            {"退出", "HOME", "HOME", "START"}
        };
        static const int xs[] = {64, 194, 313, 443};
        static const unsigned ws[] = {124, 113, 124, 132};
        for (unsigned r = 0; r < sizeof(guide) / sizeof(*guide); ++r) {
            if (r == 0) box(58, 119, 524, 25, colors[FOCUS]);
            else if (r & 1) box(58, 119 + (int)r * 24, 524, 23, 0xffffff09u);
            for (unsigned c = 0; c < 4; ++c)
                label(xs[c], 123 + (int)r * 24, guide[r][c], 15,
                      r == 0 ? colors[EDGE] : colors[LIGHT], ws[c]);
        }
        label(64, 298, "鸡腿柄：摇杆移动，C 确认，Z 返回", 15, colors[MUTED], 500);
        char line[160];
        snprintf(line, sizeof(line), "已连接：%s", input_test_devs[0] ? input_test_devs : "未检测");
        label(64, 322, line, 15, colors[MUTED], 500);
        snprintf(line, sizeof(line), "当前按键：%s",
                 (input_test_held & KEY_A) ? "A" : (input_test_held & KEY_B) ? "B" :
                 (input_test_held & KEY_UP) ? "上" : (input_test_held & KEY_DOWN) ? "下" :
                 (input_test_held & KEY_LEFT) ? "左" : (input_test_held & KEY_RIGHT) ? "右" :
                 (input_test_held & KEY_PLUS) ? "+" : (input_test_held & KEY_MINUS) ? "-" :
                 (input_test_held & KEY_CLEAR) ? "1 / X" : (input_test_held & KEY_DELETE) ? "2 / Y" : "无");
        label(64, 348, line, 16, colors[EDGE], 500);
        label(64, 375, "以上为前端操作，游戏内按键由核心决定。", 13, colors[MUTED], 500);
        label(48, 426, "任意按键测试    B / HOME 返回", 17, colors[LIGHT], 544);
    } else if (settings_view == SETTINGS_FILTER) {
        for (unsigned i = 0; i < FILTER_COUNT; ++i) {
            int y = 104 + (int)i * 53;
            if (i == filter_row) { box(52, y, 536, 52, colors[FOCUS]); box(52, y, 4, 52, colors[EDGE]); }
            label(68, y + 12, filter_names[i], 23, colors[LIGHT], 260);
            if (i == view_filter) {
                box(474, y + 13, 86, 26, alpha_color(colors[EDGE], 0x38u));
                GRRLIB_Rectangle(474, y + 13, 86, 26, colors[EDGE], false);
                label(488, y + 17, "使用中", 16, colors[EDGE], 64);
            }
        }
        char line[96];
        snprintf(line, sizeof(line), "收藏 %u 款    最近 %u 款", (unsigned)favorites.count, (unsigned)recent_list.count);
        label(62, 379, line, 16, colors[MUTED], 509);
        label(48, 426, "上下 选择    A 应用    B 返回", 17, colors[LIGHT], 544);
    } else if (settings_view == SETTINGS_MEDIA) {
        char line[160];
        snprintf(line, sizeof(line), "当前主题：%s", theme_names[current_theme]);
        label(64, 128, line, 20, colors[LIGHT], 500);
        snprintf(line, sizeof(line), "游戏总数：%zu 项    缓存模式：%s",
                 catalogue.count, scan_auto ? "自动扫描" : "手动缓存");
        label(64, 166, line, 18, colors[MUTED], 500);
        snprintf(line, sizeof(line), "当前机种：%s", systems[system_idx] ? systems[system_idx] : "全部");
        label(64, 204, line, 18, colors[MUTED], 500);
        if (media_scanned) {
            box(60, 248, 520, 96, alpha_color(colors[BG], 0x99u));
            GRRLIB_Rectangle(60, 248, 520, 96, alpha_color(colors[EDGE], 0x55u), false);
            snprintf(line, sizeof(line), "检测范围：%s（只读统计，不修改文件）", media_scope_name);
            label(76, 260, line, 16, colors[EDGE], 490);
            snprintf(line, sizeof(line), "完整封面：%u    缺失：%u    异常：%u",
                     media_ok, media_missing, media_bad);
            label(76, 298, line, 20, media_bad ? 0xff8585ffu : colors[LIGHT], 490);
        } else {
            label(64, 268, "按 A 只读检测当前机种的封面完整性。", 18, colors[EDGE], 500);
        }
        label(48, 426, "A 检测封面    B 返回", 17, colors[LIGHT], 544);
    } else {
        label(66, 129, "Emulation Wii", 30, colors[LIGHT], 497);
        label(66, 173, "版本 " EMU_VERSION, 18, colors[EDGE], 497);
        label(66, 205, "by:86年复古游戏厅", 22, colors[LIGHT], 497);
        label(66, 242, "本程序由 AI 主导编译", 18, colors[EDGE], 497);
        label(66, 278, "Wii 复古游戏前端", 22, colors[LIGHT], 497);
        label(66, 315, "按机种查看，支持中文名称、封面和游戏资料。", 18, colors[MUTED], 497);
        label(66, 348, "游戏由各机种的模拟器运行。", 18, colors[MUTED], 497);
        label(48, 426, "B 返回", 17, colors[LIGHT], 544);
    }
    GRRLIB_Render();
    GX_DrawDone();
}

static void handle_settings(u32 b) {
    if (settings_view == SETTINGS_INPUT) {
        input_test_held = b;
        if (b & (KEY_B | KEY_HOME)) settings_view = SETTINGS_INDEX;
        return;
    }
    if (settings_view == SETTINGS_FILTER) {
        if (b & (KEY_B | KEY_HOME)) settings_view = SETTINGS_INDEX;
        else if ((b & KEY_UP) && filter_row) --filter_row;
        else if ((b & KEY_DOWN) && filter_row + 1 < FILTER_COUNT) ++filter_row;
        else if (b & KEY_A) {
            view_filter = filter_row;
            refresh();
            settings_view = SETTINGS_CLOSED;
            checkpoint("FILTER", filter_names[view_filter]);
        }
        return;
    }
    if (settings_view == SETTINGS_MEDIA) {
        if (b & (KEY_B | KEY_HOME)) settings_view = SETTINGS_INDEX;
        else if (b & KEY_A) audit_media_covers();
        return;
    }
    if (b & (KEY_B | KEY_HOME)) {
        settings_view = settings_view == SETTINGS_INDEX ? SETTINGS_CLOSED : SETTINGS_INDEX;
    } else if (settings_view == SETTINGS_THEME) {
        if ((b & KEY_LEFT) && theme_row >= 4) theme_row -= 4;
        else if ((b & KEY_RIGHT) && theme_row < 4) theme_row += 4;
        else if ((b & KEY_UP) && theme_row) --theme_row;
        else if ((b & KEY_DOWN) && theme_row + 1 < THEME_COUNT) ++theme_row;
        else if (b & KEY_A) {
            if (!apply_theme(theme_row)) theme_note = "无法读取自定义主题";
            else if (!save_theme_choice(theme_row)) theme_note = "当前已切换，无法保存到 SD 卡";
            else theme_note = "已保存，下次启动继续使用";
        }
    } else if (settings_view == SETTINGS_INDEX) {
        if (b & (KEY_LEFT | KEY_RIGHT)) {
            unsigned page = (b & KEY_RIGHT) != 0;
            if (page != settings_page) {
                settings_page = page;
                settings_row = 0;
                checkpoint("SETTINGS", page ? "page 2" : "page 1");
            }
        } else if ((b & KEY_UP) && settings_row) --settings_row;
        else if ((b & KEY_DOWN) && settings_row + 1 < (settings_page ? 3 : SETTINGS_MAIN_COUNT)) ++settings_row;
        else if (b & KEY_A) {
            if (settings_page) {
                if (settings_row == 0) {
                    input_test_held = 0;
                    settings_view = SETTINGS_INPUT;
                    checkpoint("SETTINGS", "input test");
                } else if (settings_row == 1) {
                    media_scanned = false;
                    settings_view = SETTINGS_MEDIA;
                    checkpoint("SETTINGS", "media audit");
                } else {
                    filter_row = view_filter;
                    settings_view = SETTINGS_FILTER;
                    checkpoint("SETTINGS", "list filter");
                }
            } else switch (settings_row) {
            case SET_THEME:
                theme_row = current_theme;
                theme_note = NULL;
                settings_view = SETTINGS_THEME;
                break;
            case SET_SCAN:
                scan_choice = 0;
                scan_message[0] = 0;
                scan_menu = true;
                break;
#ifdef EW_CHANNEL_SCAN_TEST
            case SET_RETURN:
                channel_menu = true;
                scan_channels();
                break;
#endif
            case SET_ABOUT:
                settings_view = SETTINGS_ABOUT;
                checkpoint("SETTINGS", "about");
                break;
            }
        }
    }
}

static void draw(void) {
    if (delete_stage) { draw_delete_game(); return; }
    if (mark_menu) { draw_arcade_marks(); return; }
    if (scan_menu) { draw_scan_settings(); return; }
#ifdef EW_CHANNEL_SCAN_TEST
    if (channel_menu) { marquee_title = NULL; draw_channels(); return; }
#endif
    if (settings_view) { draw_settings(); return; }
    if (details || typing || !matches) marquee_title = NULL;
    char buf[544];
    GRRLIB_FillScreen(colors[BG]);
    if (backdrop) draw_art(backdrop, 0, 0, 640, 480);
    box(38, 33, 5, 36, colors[EDGE]);
    label(52, 35, "Emulation Wii", 26, colors[LIGHT], 200);
    if (!typing && !details) {
        box(488, 34, 114, 34, backdrop ? alpha_color(colors[PANEL], 0xd8u) : colors[PANEL]);
        GRRLIB_Rectangle(488, 34, 114, 34, alpha_color(colors[EDGE], 0x70u), false);
        label(500, 41, "2 / Y 设置", 16, colors[EDGE], 96);
        if (fallback_warning) label(332, 43, "目录读取失败", 16, colors[EDGE], 140);
        else if (sample_mode) label(434, 43, "演示", 15, colors[EDGE], 48);
    } else if (fallback_warning) label(402, 43, "目录读取失败", 19, colors[EDGE], 199);
    else {
        label(402, 43, "中文游戏库", 20, colors[MUTED], 130);
        if (sample_mode) label(545, 44, "演示", 16, colors[EDGE], 55);
    }
    box(38, 79, 564, 1, alpha_color(colors[EDGE], 0x44u));

    static const char *const tabs[] = {"全部", "FC", "SFC", "GBA", "PGM", "彩京", "MAME"
#ifdef EW_UNIFIED_ARCADE
        , "FBNeo", "CPS街机", "Neo Geo"
#define EW_TAB_LABEL(i,f,e,m) , #i
        EW_CONSOLE_PLATFORMS(EW_TAB_LABEL)
#undef EW_TAB_LABEL
#endif
    };
#ifdef EW_UNIFIED_ARCADE
    if (!typing && !details && current_theme != THEME_DEFAULT && !fallback_warning) {
        box(226, 31, 174, 40, backdrop ? alpha_color(colors[PANEL], current_theme >= THEME_ARCADE ? 0xb8u : 0xdau) : colors[PANEL]);
        GRRLIB_Rectangle(226, 31, 174, 40, alpha_color(colors[EDGE], current_theme >= THEME_ARCADE ? 0x99u : 0x68u), false);
        box(226, 31, 4, 40, colors[EDGE]);
        if (current_theme >= THEME_ARCADE)
            draw_theme_ornaments(226, 31, 174, 40, 7);
        if (theme_logo) {
            const int lw = widescreen ? 76 : 100;
            const int lh = 36;
            draw_art(theme_logo, 232 + (102 - lw) / 2, 33, lw, lh);
            label(336, 43, tabs[system_idx], 13, colors[LIGHT], 60);
        } else {
            platform_icon(system_idx, 240, 39, 1, colors[EDGE], colors[PANEL]);
            label(272, 41, tabs[system_idx], 16, colors[LIGHT], 122);
        }
    }
    static const int tab_w[] = {45, 37, 40, 40, 42, 44, 66, 66, 66, 72};
    int tab_x = 38;
    const size_t first_tab=system_idx<10 ? 0 : 10+((system_idx-10)/9)*9;
    const size_t last_tab=first_tab ? first_tab+9 : 10;
    for (size_t i=first_tab; i<sizeof(tabs)/sizeof(*tabs) && i<last_tab; ++i) {
        const int w = i<sizeof(tab_w)/sizeof(*tab_w)?tab_w[i]:60;
        const bool active = i == system_idx;
        box(tab_x, 89, w, 33, active ? colors[FOCUS] : (backdrop ? alpha_color(colors[PANEL], current_theme >= THEME_ARCADE ? 0xb4u : 0xc8u) : colors[PANEL]));
        GRRLIB_Rectangle(tab_x, 89, w, 33, alpha_color(active ? colors[EDGE] : colors[LIGHT], active ? 0xa8u : 0x26u), false);
        if (active) {
            if (current_theme == THEME_ARCADE) {
                box(tab_x, 89, w, 2, 0xe866d8d8u);
                box(tab_x, 119, w, 3, colors[EDGE]);
            } else if (current_theme == THEME_DRAGON) {
                box(tab_x, 89, w, 2, colors[EDGE]);
                box(tab_x, 119, w, 3, colors[EDGE]);
                box(tab_x + 2, 92, 3, 3, colors[EDGE]);
                box(tab_x + w - 5, 92, 3, 3, colors[EDGE]);
            } else if (current_theme == THEME_INK) {
                box(tab_x + 4, 119, w - 8, 2, colors[EDGE]);
                box(tab_x + w - 6, 92, 3, 3, 0xc84534e0u);
            } else if (current_theme == THEME_WUXIA) {
                box(tab_x, 89, w, 2, alpha_color(colors[EDGE], 0xb0u));
                box(tab_x, 118, w, 4, colors[EDGE]);
            } else {
                box(tab_x, 119, w, 3, colors[EDGE]);
            }
        }
        wchar_t tw[32];
        wide_text(tabs[i], tw, 32);
        const unsigned tsz = 14;
        const int text_w = (int)GRRLIB_WidthTTFW(font, tw, tsz);
        const int tx = tab_x + (text_w < w ? (w - text_w) / 2 : 3);
        GRRLIB_PrintfTTFW(tx, 97, font, tw, tsz, colors[active ? EDGE : LIGHT]);
        tab_x += w + 5;
    }
#else
    for (size_t i = 0; i < sizeof(tabs) / sizeof(*tabs); ++i) {
        if (current_theme == THEME_RACK) {
            int x = 38 + (int)i * 58;
            u32 tile = colors[i == system_idx ? FOCUS : PANEL];
            box(x, 89, 56, 34, tile);
            if (i == system_idx) box(x, 121, 56, 2, colors[EDGE]);
            platform_icon(i, x + 2, 93, 1, colors[i == system_idx ? EDGE : LIGHT], tile);
            label(x + 24, 96, tabs[i], 15, colors[i == system_idx ? EDGE : LIGHT], 31);
        } else {
            int x = 38 + (int)i * 53;
            if (i == system_idx) box(x, 92, 49, 27, colors[FOCUS]);
            label(x + 7, 95, tabs[i], 18, colors[i == system_idx ? EDGE : MUTED], 48);
        }
    }
#endif
    if (*query || typing) snprintf(buf, sizeof(buf), "搜索  %s", *query ? query : "拼音 / 首字母");
    else if (matches) snprintf(buf, sizeof(buf), "%u / %u", (unsigned)(selection + 1), (unsigned)matches);
    else snprintf(buf, sizeof(buf), "0 / 0");
#ifdef EW_UNIFIED_ARCADE
    if (!typing && !details) label(406, 43, buf, 14, colors[MUTED], 78);
    else label(404, 62, buf, 13, colors[MUTED], 198);
#else
    label(current_theme == THEME_RACK ? 448 : 421, 94, buf, 17, colors[MUTED], current_theme == THEME_RACK ? 154 : 174);
#endif

    const int top = 131, left = 38, right = 602;
    // Keep the cover size; give the unused horizontal space to the list.
    const int split = right - (int)(COVER_W * 1.25f * (widescreen ? 0.75f : 1.0f)) - 12;
    const int bottom = typing ? 263 : 412;
    const Game *g = NULL;
    if (matches) {
        const size_t index = results[selection];
        g = &catalogue.games[index];
        update_cover(index, details);
    } else {
        cover_pending = false;
    }

    draw_panel(left, top, split - left - 10, bottom - top);
    draw_panel(split, top, right - split, bottom - top);
    if (details && g) {
        label(53, 144, "游戏资料", 18, colors[EDGE], 302);
        detail_title(g->title);
        if (info_data) draw_info();
        else {
            snprintf(buf, sizeof(buf), "%s   %s", g->system, g->edition);
            label(53, 225, buf, 18, colors[MUTED], 307);
            snprintf(buf, sizeof(buf), "拼音  %s", g->pinyin);
            label(53, 260, buf, 17, colors[MUTED], 307);
            snprintf(buf, sizeof(buf), "首字母  %s", g->initials);
            label(53, 288, buf, 17, colors[MUTED], 307);
            label(53, 331, "游戏文件", 17, colors[EDGE], 307);
            label(53, 356, g->path, 16, colors[MUTED], 307);
        }
#ifdef EW_UNIFIED_ARCADE
        if (detail_core_text[0] && !launch_error)
            label(53, 395, detail_core_text, 15, colors[MUTED], 307);
#endif
        if (launch_error) label(53, 395, launch_error, 15, colors[EDGE], 307);
    } else {
        const size_t rows = typing ? 3 : ROWS;
        const size_t start = typing ? selection / rows * rows : list_top;
        const int step = typing ? 39 : 44;
        const int list_w = split - left - 18;
        const unsigned title_w = split - left - 101;
        for (size_t r = 0; r < rows && start + r < matches; ++r) {
            const size_t i = start + r;
            const Game *row = &catalogue.games[results[i]];
            const int y = top + 7 + (int)r * step;
            if (i == selection) {
                box(left + 4, y, list_w, step - 4, colors[FOCUS]);
                if (current_theme == THEME_ARCADE) {
                    box(left + 4, y, 4, step - 4, colors[EDGE]);
                    box(left + 4, y, list_w, 1, alpha_color(colors[EDGE], 0x95u));
                    box(left + 4, y + step - 5, list_w, 1, 0xe866d890u);
                    box(left + 4 + list_w - 3, y + 6, 3, step - 16, colors[EDGE]);
                } else if (current_theme == THEME_DRAGON) {
                    box(left + 4, y, 5, step - 4, colors[EDGE]);
                    box(left + 4, y, list_w, 1, alpha_color(colors[EDGE], 0x90u));
                    box(left + 4, y + step - 5, list_w, 1, alpha_color(colors[EDGE], 0x90u));
                    box(left + 10, y + (step - 4) / 2 - 2, 4, 4, 0xffe59cffu);
                } else if (current_theme == THEME_INK) {
                    box(left + 4, y + 4, 3, step - 12, colors[EDGE]);
                    box(left + 4, y + step - 5, list_w - 12, 1, alpha_color(colors[EDGE], 0x70u));
                    box(left + 8, y + (step - 4) / 2 - 2, 3, 4, 0xc84534e0u);
                } else if (current_theme == THEME_WUXIA) {
                    box(left + 4, y, 5, step - 4, colors[EDGE]);
                    box(left + 4, y, list_w, 1, alpha_color(colors[EDGE], 0x85u));
                    box(left + 4, y + step - 5, list_w, 2, 0xb0804890u);
                    box(left + 4 + list_w - 6, y + 2, 6, 2, colors[EDGE]);
                } else {
                    box(left + 4, y, 4, step - 4, colors[EDGE]);
                    box(left + 4, y, list_w, 1, alpha_color(colors[EDGE], 0x70u));
                    box(left + 4, y + step - 5, list_w, 1, alpha_color(colors[EDGE], 0x45u));
                }
            } else if (r % 2 == 1) {
                box(left + 4, y, list_w, step - 4, 0xffffff09u);
            }
            if (i == selection && !typing) selected_title(left + 15, y + 6, row->title, title_w);
            else title_label(left + 15, y + 6, row->title, 21, colors[LIGHT], title_w);
            const RomStatus status = display_status(row);
            if (user_list_has(&favorites, row->path)) {
                const int fx = split - 78, fy = y + 14;
                box(fx + 3, fy, 2, 10, 0xffd24aff);
                box(fx + 1, fy + 2, 6, 6, 0xffd24aff);
                box(fx, fy + 4, 8, 2, 0xffd24aff);
            }
            if (status) {
                const u32 sc = rom_status_color(status);
                box(split - 69, y + 9, 50, 20, alpha_color(sc, 0x2au));
                GRRLIB_Rectangle(split - 69, y + 9, 50, 20, alpha_color(sc, 0x99u), false);
                label(split - 63, y + 11, rom_status_label(status), 13, sc, 42);
            } else {
                label(split - 65, y + 9, row->system, 15, colors[i == selection ? EDGE : MUTED], 44);
            }
        }
        if (!typing && matches > ROWS) {
            const int bar_h = bottom - top - 16;
            const int thumb_h = bar_h * (int)ROWS / (int)matches;
            const int th = thumb_h < 18 ? 18 : thumb_h;
            const int thumb_y = top + 8 + (int)((bar_h - th) * list_top / (matches - ROWS));
            box(split - 15, top + 8, 3, bar_h, 0xffffff18u);
            box(split - 15, thumb_y, 3, th, alpha_color(colors[EDGE], 0xc0u));
        }
        if (!g) {
            label(53, 152, "没有找到游戏", 21, colors[LIGHT], 305);
            label(53, 186, view_filter == FILTER_FAV ? "还没有收藏，选中游戏按 1 / X 添加" :
                  view_filter == FILTER_RECENT ? "启动过的游戏会出现在这里" :
                  view_filter == FILTER_PLAYABLE ? "这里没有标记为可玩的游戏" : "试试拼音或首字母",
                  17, colors[MUTED], 305);
        }
    }

    if (g) {
        draw_cover(g, (split + right) / 2, top + 10, typing);
    } else label(split + 10, top + 27, "封面预览", 18, colors[MUTED], right - split - 20);

    if (typing) {
        for (size_t i = 0; i < sizeof(keyboard) - 1; ++i) {
            const int x = 38 + (int)(i % 12) * 47;
            const int y = 277 + (int)(i / 12) * 36;
            box(x, y, 43, 31, colors[i == key_pos ? FOCUS : PANEL]);
            if (i == key_pos) box(x + 3, y + 27, 37, 2, colors[EDGE]);
            const wchar_t letter[2] = {(wchar_t)keyboard[i], 0};
            GRRLIB_PrintfTTFW(x + 14, y + 4, font, letter, 19, colors[LIGHT]);
        }
        label(38, 398, "方向键 选字    A 输入    1 清空    2 删除    B 返回", 17, colors[LIGHT], 564);
    } else {
        box(38, 420, 564, 1, colors[FOCUS]);
        const char *help = details ? (info_pages() > 1 ?
            (emulator_for(g) ? "方向键 翻简介    A 启动    B 返回" : "方向键 翻简介    B 返回") : (emulator_for(g) ? "A 启动游戏    B 返回列表    HOME 退出" : "B 返回列表    HOME 退出"))
            : "上下 逐项    左右 翻页    A 资料    B 搜索    +/- 平台    HOME 退出";
        label(38, 434, help, 17, colors[LIGHT], 564);
        if (details && g) {
            snprintf(buf, sizeof(buf), arcade_editable(g) ?
                "1 / X 删除    2 / Y 状态 %s" : "1 / X 删除游戏",
                rom_status_label(display_status(g)));
            label(38, 454, buf, 14, colors[EDGE], 355);
        } else if (!details) {
            char note[96];
            snprintf(note, sizeof(note), "1 / X 收藏    列表：%s", filter_names[view_filter]);
            label(38, 454, note, 14, view_filter ? colors[EDGE] : colors[MUTED], 330);
        }
    }
    // Keep the author credit and build version together at the right of the footer.
    label(402, 454, "by:86年复古游戏厅  v" EMU_VERSION, 14, colors[MUTED], 200);
    GRRLIB_Render();
    // Finish the queued XFB copy before waiting for input.
    GX_DrawDone();
}

typedef struct {
    u32 action, remote, classic, gc, nunchuk;
} KeyBinding;

static u32 input(void) {
    static NavInput state;
    static const KeyBinding bindings[] = {
        {KEY_UP,     WPAD_BUTTON_UP,    WPAD_CLASSIC_BUTTON_UP,    PAD_BUTTON_UP, 0},
        {KEY_DOWN,   WPAD_BUTTON_DOWN,  WPAD_CLASSIC_BUTTON_DOWN,  PAD_BUTTON_DOWN, 0},
        {KEY_LEFT,   WPAD_BUTTON_LEFT,  WPAD_CLASSIC_BUTTON_LEFT,  PAD_BUTTON_LEFT, 0},
        {KEY_RIGHT,  WPAD_BUTTON_RIGHT, WPAD_CLASSIC_BUTTON_RIGHT, PAD_BUTTON_RIGHT, 0},
        {KEY_PLUS,   WPAD_BUTTON_PLUS,  WPAD_CLASSIC_BUTTON_PLUS,  PAD_TRIGGER_R, 0},
        {KEY_MINUS,  WPAD_BUTTON_MINUS, WPAD_CLASSIC_BUTTON_MINUS, PAD_TRIGGER_L, 0},
        {KEY_A,      WPAD_BUTTON_A,     WPAD_CLASSIC_BUTTON_A,     PAD_BUTTON_A, WPAD_NUNCHUK_BUTTON_C},
        {KEY_B,      WPAD_BUTTON_B,     WPAD_CLASSIC_BUTTON_B,     PAD_BUTTON_B, WPAD_NUNCHUK_BUTTON_Z},
        {KEY_CLEAR,  WPAD_BUTTON_1,     WPAD_CLASSIC_BUTTON_X,     PAD_BUTTON_X, 0},
        {KEY_DELETE, WPAD_BUTTON_2,     WPAD_CLASSIC_BUTTON_Y,     PAD_BUTTON_Y, 0},
        {KEY_HOME,   WPAD_BUTTON_HOME,  WPAD_CLASSIC_BUTTON_HOME,  PAD_BUTTON_START, 0},
    };
    static u32 wii_stick[WPAD_MAX_WIIMOTES], gc_stick[PAD_CHANMAX];
    static u32 previous_ext[WPAD_MAX_WIIMOTES];
    static bool wii_active[WPAD_MAX_WIIMOTES], gc_active[PAD_CHANMAX];
    const u32 dpad = KEY_UP | KEY_DOWN | KEY_LEFT | KEY_RIGHT;
    WPAD_ScanPads();
    const u32 gc_ready = PAD_ScanPads();
    u32 held = 0;
    input_test_devs[0] = 0;
    for (int chan = 0; chan < WPAD_MAX_WIIMOTES; ++chan) {
        u32 ext = WPAD_EXP_UNKNOWN;
        if (WPAD_Probe(chan, &ext) != WPAD_ERR_NONE) {
            wii_active[chan] = false;
            wii_stick[chan] = 0;
            continue;
        }
        const u32 wii = WPAD_ButtonsHeld(chan);
        const bool classic = ext == WPAD_EXP_CLASSIC;
        const bool nunchuk = ext == WPAD_EXP_NUNCHUK;
        if (strlen(input_test_devs) < sizeof(input_test_devs) - 24)
            strcat(input_test_devs, classic ? "经典手柄 " : nunchuk ? "遥控+双截棍 " : "Wii遥控器 ");
        if (!wii_active[chan] || previous_ext[chan] != ext) {
            checkpoint("INPUT", classic ? "Classic Controller" :
                        nunchuk ? "Wii Remote + Nunchuk" : "Wii Remote");
            wii_stick[chan] = 0;
            previous_ext[chan] = ext;
            wii_active[chan] = true;
        }
        u32 keys = 0;
        for (size_t i = 0; i < sizeof(bindings) / sizeof(*bindings); ++i) {
            const KeyBinding *key = &bindings[i];
            if ((wii & key->remote) || (classic && (wii & key->classic))
                || (nunchuk && (wii & key->nunchuk)))
                keys |= key->action;
        }
        if (classic || nunchuk) {
            struct expansion_t expansion = {0};
            WPAD_Expansion(chan, &expansion);
            if ((u32)expansion.type == ext) {
                const joystick_t *stick = classic ? &expansion.classic.ljs : &expansion.nunchuk.js;
                wii_stick[chan] = nav_stick(wii_stick[chan],
                    nav_axis(stick->pos.x, stick->min.x, stick->center.x, stick->max.x),
                    nav_axis(stick->pos.y, stick->min.y, stick->center.y, stick->max.y));
            } else wii_stick[chan] = 0;
        }
        held |= keys | ((keys & dpad) ? 0 : wii_stick[chan]);
    }
    for (int chan = 0; chan < PAD_CHANMAX; ++chan) {
        if (!(gc_ready & (1u << chan))) {
            gc_active[chan] = false;
            gc_stick[chan] = 0;
            continue;
        }
        if (!gc_active[chan]) {
            checkpoint("INPUT", "GameCube Controller");
            gc_active[chan] = true;
        }
        if (strlen(input_test_devs) < sizeof(input_test_devs) - 16)
            strcat(input_test_devs, "GC手柄 ");
        const u16 gc = PAD_ButtonsHeld(chan);
        u32 keys = 0;
        for (size_t i = 0; i < sizeof(bindings) / sizeof(*bindings); ++i)
            if (gc & bindings[i].gc) keys |= bindings[i].action;
        gc_stick[chan] = nav_stick(gc_stick[chan], PAD_StickX(chan), PAD_StickY(chan));
        held |= keys | ((keys & dpad) ? 0 : gc_stick[chan]);
    }
    return nav_press(&state, held, (u32)ticks_to_millisecs(gettime()));
}

int main(int argc, char **argv) {
    via_entry = argc == 2 && argv[1] && !strcmp(argv[1], "--ew-via-entry");
    start_ticks = gettime();
    if (GRRLIB_Init() < 0) return 1;
    widescreen = CONF_GetAspectRatio() == CONF_ASPECT_16_9;
    WPAD_Init();
    PAD_Init();
    for (int i = 0; i < WPAD_MAX_WIIMOTES; ++i) WPAD_SetDataFormat(i, WPAD_FMT_BTNS);
    memcpy(colors, default_colors, sizeof(colors));
    if (!load_catalogue()) {
        checkpoint("ERROR", "catalog load failed");
        goto end;
    }
    results = malloc(CATALOG_MAX * sizeof(*results));
    if (!results) {
        checkpoint("ERROR", "cannot allocate search results");
        goto end;
    }
    refresh();
    restore_selection();
    if (matches) load_cover_now(results[selection]);
    checkpoint("UI", "first draw begin");
    draw();
    checkpoint("UI", "first draw complete");

    for (;;) {
        u32 b = input();
        if (!b) {
            bool need_draw = false;
            if (cover_pending && matches && !details && !delete_stage && !mark_menu && !scan_menu && !settings_view
#ifdef EW_CHANNEL_SCAN_TEST
                && !channel_menu
#endif
                && ticks_to_millisecs(gettime() - cover_pending_tick) >= COVER_DEBOUNCE_MS) {
                load_cover_now(cover_pending_index);
                need_draw = true;
            }
            if (marquee_title && marquee_overflow && marquee_offset() != marquee_last)
                need_draw = true;
            if (need_draw) draw();
            else VIDEO_WaitVSync();
            continue;
        }
        if (delete_stage) {
            handle_delete_game(b);
            draw();
            continue;
        }
        if (mark_menu) {
            if (b & (KEY_B | KEY_HOME)) mark_menu = false;
            else if ((b & KEY_UP) && mark_choice) --mark_choice;
            else if ((b & KEY_DOWN) && mark_choice+1 < sizeof(mark_choices)/sizeof(*mark_choices)) ++mark_choice;
            else if (b & KEY_A) save_arcade_mark();
            draw();
            continue;
        }
        if (scan_menu) {
            if (b & (KEY_B | KEY_HOME)) scan_menu = false;
            else if (b & KEY_UP) scan_choice = 0;
            else if (b & KEY_DOWN) scan_choice = 1;
            else if (b & KEY_A) {
                if (scan_choice) toggle_scan_auto();
                else scan_now();
            }
            draw();
            continue;
        }
#ifdef EW_CHANNEL_SCAN_TEST
        if (channel_menu) {
            if (b & (KEY_B | KEY_HOME)) channel_menu = false;
            else if (b & KEY_CLEAR) scan_channels();
#ifdef EW_RETURN_HANDOFF
            else if (b & KEY_MINUS) toggle_global_return();
#endif
            else if (b & KEY_A) select_channel();
            else nav_list(&channel_selected, &channel_top, channel_count, CHANNEL_ROWS, b);
            draw();
            continue;
        }
#endif
        if (settings_view) {
            handle_settings(b);
            draw();
            continue;
        }
        if (!details && !typing && (b & KEY_DELETE) && !(b & KEY_HOME)) {
            settings_view = SETTINGS_INDEX;
            settings_page = settings_row = 0;
            draw();
            continue;
        }
        if (b & KEY_HOME) {
            checkpoint("EXIT", "home requested");
            break;
        }

        if (details) {
            if (b & KEY_B) {
                details = false;
                launch_error = NULL;
            } else if ((b & KEY_CLEAR) && matches)
                open_delete_game(&catalogue.games[results[selection]]);
            else if ((b & KEY_DELETE) && matches && arcade_editable(&catalogue.games[results[selection]]))
                open_arcade_marks(&catalogue.games[results[selection]]);
            else if ((b & KEY_A) && matches) launch_game(&catalogue.games[results[selection]]);
            else if ((b & (KEY_DOWN | KEY_RIGHT)) && info_page + 1 < info_pages()) {
                ++info_page;
                checkpoint("INFO", "next page");
            } else if ((b & (KEY_UP | KEY_LEFT)) && info_page) {
                --info_page;
                checkpoint("INFO", "previous page");
            }
        } else if (typing) {
            if (b & KEY_B) typing = false;
            else if (b & KEY_LEFT) key_pos = (key_pos / 12) * 12 + (key_pos + 11) % 12;
            else if (b & KEY_RIGHT) key_pos = (key_pos / 12) * 12 + (key_pos + 1) % 12;
            else if (b & KEY_UP) key_pos = (key_pos + 24) % 36;
            else if (b & KEY_DOWN) key_pos = (key_pos + 12) % 36;
            else if (b & KEY_CLEAR) { query[0] = 0; refresh(); }
            else if (b & KEY_DELETE) {
                size_t n = strlen(query);
                if (n) { query[n - 1] = 0; refresh(); }
            } else if (b & KEY_A) {
                size_t n = strlen(query);
                if (n + 1 < sizeof(query)) {
                    query[n] = keyboard[key_pos];
                    query[n + 1] = 0;
                    matches = catalog_filter(&catalogue, query, results, matches);
                    selection = list_top = 0;
                    details = false;
                }
            }
        } else if (b & KEY_B) typing = true;
        else if ((b & KEY_CLEAR) && matches) toggle_favorite();
        else if (b & (KEY_PLUS | KEY_MINUS)) {
            size_t tab = nav_platform(system_idx, sizeof(systems) / sizeof(*systems), b);
            if (tab != system_idx) {
                system_idx = tab;
                refresh_platform_theme();
                refresh();
                checkpoint("PLATFORM", systems[system_idx] ? systems[system_idx] : "ALL");
            }
        } else if (matches) {
            if (b & KEY_A) {
                details = true;
                checkpoint("DETAILS", "opened");
                load_info(&catalogue.games[results[selection]]);
            } else nav_list(&selection, &list_top, matches, ROWS, b);
        }
        draw();
    }

end:
    free(info_data);
    free_cover_cache();
    if (backdrop) GRRLIB_FreeTexture(backdrop);
    if (theme_logo) GRRLIB_FreeTexture(theme_logo);
    free(results);
    catalog_free(&catalogue);
    arcade_marks_free(&arcade_marks);
    user_list_free(&favorites);
    user_list_free(&recent_list);
    if (font) GRRLIB_FreeTTF(font);
    free(custom_font);
    free(launcher_config);
#ifdef EW_CHANNEL_SCAN_TEST
    free(channel_ids);
#endif
    GRRLIB_Exit();
    checkpoint("EXIT", "frontend done");
    if (sd_mounted) fatUnmount("sd:");
    return 0;
}
