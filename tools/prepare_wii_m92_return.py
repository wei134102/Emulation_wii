"""Prepare the dedicated Wii M92 RetroArch build for normal channel return."""
import argparse
from pathlib import Path
import shutil

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("retroarch", type=Path)
a = p.parse_args()
front = a.retroarch / "frontend/drivers"
file = front / "platform_gx.c"
src = file.read_text(encoding="utf-8")
key = "#if defined(EW_M92_APP)\n   chdir"
if "ew_m92_return_title" in src:
    raise SystemExit("M92 return already present")
assert src.count(key) == 1
shutil.copyfile(Path(__file__).resolve().parents[1] / "source/m92_return_arg.h",
                front / "ew_m92_return_arg.h")
before = "static void frontend_gx_get_env(int *argc, char *argv[],"
decl = """#if defined(HW_RVL) && !defined(IS_SALAMANDER) && defined(EW_M92_APP)
#include <ogc/es.h>
#include "ew_m92_return_arg.h"
static uint64_t ew_m92_return_title;
#endif

"""
assert src.count(before) == 1
src = src.replace(before, decl + before)
src = src.replace(key, '#if defined(EW_M92_APP)\n'
                  '#if defined(HW_RVL) && !defined(IS_SALAMANDER)\n'
                  '   ew_m92_return_title = argv && *argc == 4 ? ew_m92_return_arg(argv[3]) : 0;\n'
                  '#endif\n   chdir')
before = "   if (gx_fork_mode == FRONTEND_FORK_NONE)\n      return;"
after = """   if (gx_fork_mode == FRONTEND_FORK_NONE)
   {
#ifdef EW_M92_APP
      if (ew_m92_return_title)
         RARCH_LOG("[M92 RETURN] Clean exit; requesting installed channel after logs close.\\n");
#endif
      return;
   }"""
assert src.count(before) == 1
src = src.replace(before, after)
before = """static void frontend_gx_shutdown(bool unused)
{
#ifndef IS_SALAMANDER
   exit(0);
#endif
}"""
after = """static void frontend_gx_shutdown(bool unused)
{
#ifndef IS_SALAMANDER
#if defined(HW_RVL) && defined(EW_M92_APP)
   /* main_exit has saved and unloaded content and closed the log. */
   if (!unused && gx_fork_mode == FRONTEND_FORK_NONE && ew_m92_return_title)
   {
      static tikview views[4] __attribute__((aligned(32)));
      u32 count = 0;
      u64 title = ew_m92_return_title;
      ew_m92_return_title = 0;
      if (IOS_GetVersion() > 0 && IOS_GetVersion() < 200 &&
          ES_GetNumTicketViews(title, &count) >= 0 &&
          count > 0 && count <= 4 && ES_GetTicketViews(title, views, count) >= 0)
         (void)ES_LaunchTitle(title, views);
   }
#endif
   exit(0);
#endif
}"""
assert src.count(before) == 1
file.write_text(src.replace(before, after), encoding="utf-8", newline="\n")

