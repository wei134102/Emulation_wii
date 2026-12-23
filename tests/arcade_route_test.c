#include "arcade_route.h"
#include "return_policy.h"
#include <assert.h>
#include <string.h>
static void match(const char *name,const char *system,const char *core) {
    const ArcadeRoute *r=ew_arcade_route(name);
    assert(r && !strcmp(system,r->system) && strstr(r->dol,core));
    assert(ew_return_launcher(system));
}
int main(void) {
    match("mame2003/nbbatman.zip","M92","/mame_m92/");
    match("mame2003/M92/hook.zip","M92","/mame_m92/");
    match("mame2003plus/CoreA/8ballact.zip","M92","/mame_corea/");
    match("mame2003/CoreA2/atlantis.zip","M92","/mame_corea2/");
    match("mame2003plus/CoreG/aerofgt.zip","M92","/mame_coreg_1/");
    match("mame2003plus/CoreG/ambush.zip","M92","/mame_coreg_2/");
    match("cps/cps1/ffight.zip","CPS","/fbneo_cps12/");
    match("cps/cps2/ddsom.zip","CPS","/fbneo_cps12/");
    match("cps/cps3/sfiii3.zip","CPS","/fba_cps3/");
    match("neogeo/mslug.zip","NEOGEO","/fbneo_neogeo/");
    assert(!ew_arcade_route("neogeo/neogeo.zip"));
    assert(!ew_arcade_route("mame2003plus/CoreB2/ffight.zip"));
    assert(!ew_arcade_route("mame2003plus/CoreB2/../sdungeon.zip"));
    assert(!ew_arcade_route("mame2003plus/CoreG2/aerofgt.zip"));
    assert(!ew_arcade_route("cps/cps2/foo/ffight.zip"));
    match("fbneo_other/konami/xmen.zip","FBNEO","/fbneo_konami/");
    match("fbneo_other/sega/astorm.zip","FBNEO","/fbneo_sega/");
    match("fbneo_other/cave_toaplan/agallet.zip","FBNEO","/fbneo_cave_toaplan/");
    match("fbneo_other/taito_dataeast/boogwing.zip","FBNEO","/fbneo_taito_dataeast/");
    match("fbneo_other/classic/narc.zip","FBNEO","/fbneo_classic/");
    match("fbneo_other/other90s/aligator.zip","FBNEO","/fbneo_other90s/");
    assert(!ew_arcade_route("fbneo_other/unknown/foo.zip"));
    assert(!ew_arcade_route("fbneo_other/sega/../xmen.zip"));
    assert(!ew_arcade_route("cave_cv1000/mushisam.zip"));
    return 0;
}

