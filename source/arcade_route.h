#ifndef EW_ARCADE_ROUTE_H
#define EW_ARCADE_ROUTE_H
#include <stdbool.h>
#define EW_CPS3_FBA_DOL "sd:/apps/emulation_wii/cores/fba_cps3/boot.dol"
#define EW_CPS3_FBNEO_DOL "sd:/apps/emulation_wii/cores/fbneo_cps3/boot.dol"
typedef struct { const char *system, *dol, *label; } ArcadeRoute;
const ArcadeRoute *ew_arcade_route(const char *relative);
bool ew_arcade_system(const char *system);
#endif

