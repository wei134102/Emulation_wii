#ifndef EMU_ROM_SCAN_H
#define EMU_ROM_SCAN_H

#include "catalog.h"
#include "console_platforms.h"

// Drop absent catalogue paths, preserving metadata for existing files, then append newly discovered ROMs.
// Scan below the ROM root by extension, with bounded depth and count. Recognized arcade ZIPs carry their validation status.
enum { SCAN_FC, SCAN_SFC, SCAN_GBA, SCAN_PGM, SCAN_PSIKYO, SCAN_M92,
#ifdef EW_UNIFIED_ARCADE
       SCAN_FBNEO, SCAN_CPS, SCAN_NEOGEO,
#define EW_SCAN_ENUM(i,f,e,m) SCAN_##i,
       EW_CONSOLE_PLATFORMS(EW_SCAN_ENUM)
#undef EW_SCAN_ENUM
#endif
       SCAN_SYSTEMS };
typedef struct {
    size_t found[SCAN_SYSTEMS], entries, removed;
    int current;
    bool failed;
    bool truncated;
} RomScanProgress;
typedef void (*RomScanReport)(const RomScanProgress *progress);
size_t rom_scan_merge_progress(Catalog *catalog, const char *rom_root, RomScanReport report);
size_t rom_scan_merge(Catalog *catalog, const char *rom_root);
typedef enum { GBA_ARCHIVE_NONE, GBA_ARCHIVE_ZIP } GbaArchive;
GbaArchive gba_archive_kind(const char *relative);
bool gba_archive_valid(const char *absolute, GbaArchive kind);
typedef enum { ROM_DELETE_ERROR, ROM_DELETE_BLOCKED, ROM_DELETE_ABSENT, ROM_DELETE_DONE } RomDeleteResult;
RomDeleteResult rom_delete_file(const char *rom_root, const Game *game);

#endif

