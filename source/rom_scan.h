#ifndef EMU_ROM_SCAN_H
#define EMU_ROM_SCAN_H

#include "catalog.h"
#include "console_platforms.h"

// Append readable FC/SFC/GBA files not already described in the catalogue.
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
    size_t found[SCAN_SYSTEMS], entries;
    int current;
    bool failed;
    bool truncated;
} RomScanProgress;
typedef void (*RomScanReport)(const RomScanProgress *progress);
size_t rom_scan_merge_progress(Catalog *catalog, const char *rom_root, RomScanReport report);
size_t rom_scan_merge(Catalog *catalog, const char *rom_root);

#endif

