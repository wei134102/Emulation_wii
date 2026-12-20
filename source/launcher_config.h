#ifndef EW_LAUNCHER_CONFIG_H
#define EW_LAUNCHER_CONFIG_H
#include <stdbool.h>

enum LaunchMode { LAUNCH_SPLIT, LAUNCH_PATH, LAUNCH_MENU };
typedef struct { char dol[192]; enum LaunchMode mode; } LaunchOverride;
enum LaunchScope { LAUNCH_DEFAULT, LAUNCH_PLATFORM, LAUNCH_GAME };
enum LaunchScope launch_for_game(const char *text,const char *system,const char *rom,LaunchOverride *out);
bool launch_override(const char *text, const char *system, LaunchOverride *out);
#endif
