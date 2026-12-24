#include "rom_scan.h"
#include "m92_game.h"
#include "title_initials.h"
#include <assert.h>
#include <stdlib.h>
#include <string.h>

static const char metadata[] = CATALOG_MAGIC "\n"
    "SFC\tCurated title\t\t\t\t\t\tnes/known.NES\n"
    "PGM\tCurated arcade title\t\t\t\t\t\tpgm/kov.zip\n"
    "SFC\t圣火徽章\t\t\t\t\t\tsnes/chinese.sfc\n";

static RomScanProgress final_progress;
static unsigned progress_calls;
static void scan_report(const RomScanProgress *progress) {
    assert(progress->entries >= final_progress.entries);
    for (unsigned i = 0; i < SCAN_SYSTEMS; ++i)
        assert(progress->found[i] >= final_progress.found[i]);
    final_progress = *progress;
    ++progress_calls;
}

int main(int argc, char **argv) {
    assert(argc == 2);
    char *text = malloc(sizeof metadata);
    assert(text);
    memcpy(text, metadata, sizeof metadata);
    Catalog c;
    assert(catalog_load(&c, text));
    assert(rom_scan_merge_progress(&c, argv[1], scan_report) == 14);
    assert(progress_calls >= 3 && final_progress.entries >= 20);
    assert(final_progress.found[SCAN_FC] == 4 && final_progress.found[SCAN_SFC] == 4 &&
           final_progress.found[SCAN_GBA] == 2 && !final_progress.found[SCAN_PGM] &&
           !final_progress.found[SCAN_PSIKYO] && final_progress.found[SCAN_M92] == 6);
    assert(c.count == 16 && final_progress.removed == 1);
    assert(strcmp(c.games[0].title, "Curated title") == 0);
    assert(strcmp(c.games[0].system, "FC") == 0);
    assert(strcmp(c.games[1].path, "snes/chinese.sfc") == 0);
    size_t hit[16];
    assert(catalog_search(&c, "mixedcase42", "GBA", hit) == 1);
    assert(catalog_search(&c, "mixed", "SFC", hit) == 1);
    assert(strcmp(c.games[hit[0]].path, "nes/deeper/mixed.SFC") == 0);
    assert(catalog_search(&c, "nested", "FC", hit) == 1);
    assert(catalog_search(&c, "rootgame", "FC", hit) == 1);
    assert(catalog_search(&c, "wrong", "GBA", hit) == 1);
    assert(catalog_search(&c, "Curated arcade", "PGM", hit) == 0);
    assert(catalog_search(&c, "SHHZ", "SFC", hit) == 1 && hit[0] == 1);
    assert(catalog_search(&c, "忍者棒球", M92_SYSTEM, hit) == 1);
    assert(catalog_search(&c, "renzhebangqiu", M92_SYSTEM, hit) == 1);
    assert(catalog_search(&c, "Ninja Baseball Bat Man", M92_SYSTEM, hit) == 1);
    assert(catalog_search(&c, "nbbatman", M92_SYSTEM, hit) == 1);
    assert(!strcmp(c.games[hit[0]].path, M92_ROM));
    assert(!strcmp(c.games[hit[0]].title, M92_TITLE));
    assert(c.games[hit[0]].status == ROM_UNVERIFIED);
    const char *const added[] = {"hook", "uccops", "gunforc2", "inthunt", "rtypeleo"};
    const char *const aliases[] = {"tiegouchuanzhang", "Undercover Cops", "Gunforce II", "In The Hunt", "R-Type Leo"};
    for (size_t i = 0; i < sizeof added / sizeof *added; ++i) {
        char expected[64];
        snprintf(expected, sizeof expected, "mame2003/%s.zip", added[i]);
        assert(catalog_search(&c, aliases[i], M92_SYSTEM, hit) == 1);
        assert(!strcmp(c.games[hit[0]].path, expected));
        assert(c.games[hit[0]].status == ROM_UNVERIFIED);
    }
    assert(rom_scan_merge(&c, argv[1]) == 0 && c.count == 16);
    // A manual-scan session must survive a boot with automatic scanning disabled.
    FILE *snapshot = tmpfile();
    assert(snapshot && catalog_write_cache(snapshot, &c));
    long bytes = ftell(snapshot);
    assert(bytes > 0);
    rewind(snapshot);
    char *saved = calloc((size_t)bytes + 1, 1);
    assert(saved && fread(saved, 1, (size_t)bytes, snapshot) == (size_t)bytes);
    assert(!fclose(snapshot));
    Catalog cached;
    assert(catalog_load_cache(&cached, saved));
    assert(catalog_search(&cached, "rzbq", M92_SYSTEM, hit) == 1);
    assert(cached.games[hit[0]].status == ROM_UNVERIFIED);
    assert(!strcmp(cached.games[hit[0]].path, M92_ROM));
    assert(cached.count == 16);
    assert(catalog_search(&cached, "Curated arcade", "PGM", hit) == 0);
    catalog_free(&cached);
    // Rescan after deleting a known ROM and adding another: retain metadata
    // for the remaining file, drop the deleted file, and discover the new one.
    char oldrom[1024], newrom[1024], absent[1024];
    snprintf(oldrom, sizeof oldrom, "%s/nes/known.NES", argv[1]);
    snprintf(newrom, sizeof newrom, "%s/nes/New Game.nes", argv[1]);
    snprintf(absent, sizeof absent, "%s/does-not-exist", argv[1]);
    assert(!rename(oldrom, newrom));
    text = malloc(sizeof metadata);
    assert(text);
    memcpy(text, metadata, sizeof metadata);
    Catalog fresh;
    assert(catalog_load(&fresh, text));
    final_progress = (RomScanProgress){0};
    assert(rom_scan_merge_progress(&fresh, absent, scan_report) == 0);
    assert(final_progress.failed && fresh.count == 3);
    final_progress = (RomScanProgress){0};
    assert(rom_scan_merge_progress(&fresh, argv[1], scan_report) == 15);
    assert(!final_progress.failed && final_progress.removed == 2 && fresh.count == 16);
    assert(catalog_search(&fresh, "Curated title", NULL, hit) == 0);
    assert(catalog_search(&fresh, "New Game", "FC", hit) == 1);
    assert(catalog_search(&fresh, "SHHZ", "SFC", hit) == 1);
    catalog_free(&fresh);
    assert(!rename(newrom, oldrom));
    /* Delete only the selected full path; reject directory, traversal and BIOS. */
    Game requested = {.system = "FC", .path = "nes/../outside.nes"};
    assert(rom_delete_file(argv[1], &requested) == ROM_DELETE_BLOCKED);
    requested = (Game){.system = "SFC", .path = "snes/folder.sfc"};
    assert(rom_delete_file(argv[1], &requested) == ROM_DELETE_BLOCKED);
    requested = (Game){.system = "PGM", .path = "pgm/pgm.zip"};
    assert(rom_delete_file(argv[1], &requested) == ROM_DELETE_BLOCKED);
    requested = (Game){.system = "FC", .path = "nes/known.NES"};
    assert(rom_delete_file(argv[1], &requested) == ROM_DELETE_DONE);
    assert(rom_delete_file(argv[1], &requested) == ROM_DELETE_ABSENT);
    assert(catalog_remove_path(&c, "nes/KNOWN.nes") == 1);
    assert(catalog_search(&c, "Curated title", NULL, hit) == 0);
    assert(catalog_search(&c, "Another Game", "FC", hit) == 1);
    FILE *restore = fopen(oldrom, "wb");
    assert(restore && fputs("fixture", restore) >= 0 && !fclose(restore));

    char key[25];
    assert(title_initials("圣火徽章", key, sizeof(key)) == 4 && !strcmp(key, "shhz"));
    assert(title_initials("００３ 圣火徽章 Ａ", key, sizeof(key)) == 8 && !strcmp(key, "003shhza"));
    assert(title_initials("圣火徽章", key, 3) == 2 && !strcmp(key, "sh"));
    catalog_free(&c);
    assert(!c.count && !c.scan_text && !c.games);
    assert(rom_scan_merge(&c, argv[1]) == 16 && c.count == 16);
    assert(catalog_search(&c, "", "PGM", hit) == 0);
    catalog_free(&c);
    char fixture[1024];
    assert(snprintf(fixture, sizeof fixture, "%s/%s", argv[1], M92_ROM) < (int)sizeof fixture);
    FILE *invalid_zip = fopen(fixture, "wb");
    assert(invalid_zip && fputs("not a ZIP", invalid_zip) >= 0 && !fclose(invalid_zip));
    assert(rom_scan_merge(&c, argv[1]) == 15);
    assert(catalog_search(&c, "", M92_SYSTEM, hit) == 5);
    catalog_free(&c);
    return 0;
}

