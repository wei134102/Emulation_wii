#include <assert.h>
#include <string.h>
#include "launcher_config.h"
int main(void) {
 LaunchOverride v;
 assert(launch_override("# comment\r\nFC=sd:/apps/other_fc/boot.dol|split\r\n", "FC", &v) && v.mode==LAUNCH_SPLIT && !strcmp(v.dol,"sd:/apps/other_fc/boot.dol"));
 assert(launch_override("GBA=sd:/apps/alt/entry.dol|path\n", "GBA", &v) && v.mode==LAUNCH_PATH);
 assert(launch_override("FC=sd:/apps/alt/boot.dol|menu", "FC", &v) && v.mode==LAUNCH_MENU);
 assert(!launch_override("FC=sd:/apps/../boot.dol|split\n", "FC", &v));
 assert(!launch_override("FC=sd:/apps/alt/boot.dol|unknown\n", "FC", &v));
 assert(!launch_override("SFC=sd:/apps/other/boot.dol|split\n", "FC", &v));
 assert(!launch_override("FC=sd:/apps/a/boot.dol|split\nFC=sd:/apps/b/boot.dol|split\n", "FC", &v));
 assert(launch_for_game("\xEF\xBB\xBF" "FC=sd:/apps/fceugx/boot.dol|split\r\nROM nes/\xE9\xAD\x82.nes=sd:/apps/custom/boot.dol|path\r\n",
                        "FC", "nes/\xE9\xAD\x82.nes", &v)==LAUNCH_GAME && v.mode==LAUNCH_PATH);
 assert(launch_for_game("FC=sd:/apps/fceugx/boot.dol|split\nROM nes/X.nes=sd:/apps/custom/boot.dol|path\n",
                        "FC", "nes/Y.nes", &v)==LAUNCH_PLATFORM && v.mode==LAUNCH_SPLIT);
 assert(launch_for_game("# empty\n", "FC", "nes/Y.nes", &v)==LAUNCH_DEFAULT);
 assert(launch_for_game("FC=sd:/apps/fceugx/boot.dol|split\nROM nes/X.nes=sd:/apps/../boot.dol|path\n",
                        "FC", "nes/X.nes", &v)==LAUNCH_PLATFORM);
}
