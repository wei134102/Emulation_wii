#ifndef EW_M92_GAME_H
#define EW_M92_GAME_H

// Launch and scan share the same exact root-relative allowlist.
#define M92_SYSTEM "M92"
#define M92_ROM "mame2003/nbbatman.zip"
#define M92_TITLE "棒球小子"
#define M92_ALIAS "忍者棒球|Ninja Baseball Bat Man"
#define M92_ALIAS_KEYS "nbbatman ninjabaseballbatman renzhebangqiu rzbq bangqiuxiaozi bqxz"
#ifdef EW_SD_LAYOUT
#define M92_BOOT_DOL "sd:/apps/emulation_wii/cores/mame_m92/boot.dol"
#else
#define M92_BOOT_DOL "sd:/apps/ew_mame2003plus_m92/boot.dol"
#endif

#define M92_GAMES(X) \
    X(M92_ROM, M92_TITLE, M92_ALIAS, M92_ALIAS_KEYS) \
    X("mame2003/hook.zip", "铁钩船长", "Hook", "hook tiegouchuanzhang tgcz") \
    X("mame2003/uccops.zip", "暴力刑警", "Undercover Cops", "uccops undercovercops baolixingjing blxj") \
    X("mame2003/gunforc2.zip", "Gunforce 2", "Gunforce II|Geo Storm", "gunforc2 gunforce2 gunforceii geostorm") \
    X("mame2003/inthunt.zip", "海底大战争", "In The Hunt", "inthunt inthehunt haididazhanzheng hddzz") \
    X("mame2003/rtypeleo.zip", "异形战机 Leo", "R-Type Leo", "rtypeleo yixingzhanjileo yxzjleo")

#endif
