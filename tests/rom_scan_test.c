#include "rom_scan.h"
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
    assert(rom_scan_merge_progress(&c, argv[1], scan_report) == 8);
    assert(progress_calls >= 3 && final_progress.entries >= 20);
    assert(final_progress.found[SCAN_FC] == 4 && final_progress.found[SCAN_SFC] == 3 &&
           final_progress.found[SCAN_GBA] == 2 && !final_progress.found[SCAN_PGM] &&
           !final_progress.found[SCAN_PSIKYO]);
    assert(c.count == 11);
    assert(strcmp(c.games[0].title, "Curated title") == 0);
    assert(strcmp(c.games[0].system, "FC") == 0);
    assert(strcmp(c.games[1].path, "pgm/kov.zip") == 0);
    size_t hit[16];
    assert(catalog_search(&c, "mixedcase42", "GBA", hit) == 1);
    assert(catalog_search(&c, "mixed", "SFC", hit) == 1);
    assert(strcmp(c.games[hit[0]].path, "nes/deeper/mixed.SFC") == 0);
    assert(catalog_search(&c, "nested", "FC", hit) == 1);
    assert(catalog_search(&c, "rootgame", "FC", hit) == 1);
    assert(catalog_search(&c, "wrong", "GBA", hit) == 1);
    assert(catalog_search(&c, "Curated arcade", "PGM", hit) == 1 && hit[0] == 1);
    assert(catalog_search(&c, "SHHZ", "SFC", hit) == 1 && hit[0] == 2);
    assert(rom_scan_merge(&c, argv[1]) == 0 && c.count == 11);
    char key[25];
    assert(title_initials("圣火徽章", key, sizeof(key)) == 4 && !strcmp(key, "shhz"));
    assert(title_initials("００３ 圣火徽章 Ａ", key, sizeof(key)) == 8 && !strcmp(key, "003shhza"));
    assert(title_initials("圣火徽章", key, 3) == 2 && !strcmp(key, "sh"));
    catalog_free(&c);
    assert(!c.count && !c.scan_text && !c.games);
    assert(rom_scan_merge(&c, argv[1]) == 9 && c.count == 9);
    assert(catalog_search(&c, "", "PGM", hit) == 0);
    catalog_free(&c);
    return 0;
}

