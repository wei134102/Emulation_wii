import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
from build_han_initials import write_initials
from build_unified_mame_index import generate

GROUPS = (("CoreA","corea","8ballact"), ("CoreA2","corea2","atlantis"),
          ("CoreG","coreg_1","aerofgt"), ("CoreG","coreg_2","ambush")) + tuple(
             (f"CoreX{i}",f"corex{i}",f"test{i}") for i in range(13))


class UnifiedArcadeTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.tmp = Path(work.name)
        self.cc = os.environ.get("CC") or shutil.which("gcc") or shutil.which("clang")
        self.assertTrue(self.cc, "set CC to a native compiler")

    def fixture(self):
        front = self.tmp/"front"
        rows = ["group\tdol\trom_folder\tdrivers"]
        for group, core, driver in GROUPS:
            core = "mame_" + core
            out = front/"cores"/core/"drivers.txt"
            out.parent.mkdir(parents=True)
            out.write_text(driver+"\n", encoding="ascii")
            rows.append(f"{group}\tsd:/apps/emulation_wii/cores/{core}/boot.dol\troms/mame2003plus/{group}\t1")
        (front/"mame-groups.tsv").write_text("\n".join(rows)+"\n", encoding="ascii")
        return front

    def run_native(self, test, files, front, *args):
        generate(front,self.tmp/"unified_mame_index.h")
        write_initials(self.tmp/"han_initials.h")
        binary = self.tmp/(test+".exe" if os.name=="nt" else test)
        subprocess.run([self.cc,"-std=c11","-Wall","-Wextra","-Werror",
                        "-DEW_UNIFIED_ARCADE","-DEW_SD_LAYOUT","-I",str(ROOT/"source"),"-I",str(self.tmp),
                        *(str(ROOT/"source"/f) for f in files),str(ROOT/"tests"/(test+".c")),"-o",str(binary)],check=True)
        return subprocess.check_output([str(binary),*map(str,args)],text=True)

    def test_routes(self):
        self.run_native("arcade_route_test",("arcade_route.c","return_policy.c","channel_candidates.c"),self.fixture())

    def test_catalogue(self):
        catalog = self.tmp/"catalog.tsv"
        rows = ["EMULATION_WII_V1", "M92\tExample\t\t\t\t\t\tmame2003plus/CoreG/aerofgt.zip",
                "CPS\tExample CPS\t\t\t\t\t\tcps/cps1/ffight.zip",
                "NEOGEO\tExample Neo\t\t\t\t\t\tneogeo/mslug.zip",
                "M92\tLegacy FBNeo\t\t\t\t\t\tfbneo_other/konami/punkshot2.zip"]
        catalog.write_text("\n".join(rows)+"\n",encoding="ascii",newline="\n")
        self.assertIn("4 rows, 4 resolved",self.run_native("arcade_catalogue_test",
                      ("arcade_route.c","catalog.c","title_initials.c"),self.fixture(),catalog))


if __name__ == "__main__":
    unittest.main()
