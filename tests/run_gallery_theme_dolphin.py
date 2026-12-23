"""Dolphin integration check for the '经典典藏' (gallery) theme & UI refresh."""
from pathlib import Path
import os
import sys

root = Path(__file__).resolve().parents[1]
os.chdir(root)
fixture = root / "build/media-detail-060"
dol = root / "dist/arcade-unified/apps/emulation_wii/frontend.dol"
shots = root / "build/gallery-theme/screenshots"
shots.mkdir(parents=True, exist_ok=True)
sys.argv = [
    __file__,
    "--dolphin", str(root.parent / "Dolphin-x64/Dolphin.exe"),
    "--fixture", str(fixture),
    "--dol", str(dol),
    "--screenshots", str(shots),
    "theme-a",
]
runner = (root / "tests/run_media_dolphin.py").read_text(encoding="utf-8")
prefix = runner.split("try:\n    first=acquire", 1)[0]
assert len(prefix) != len(runner)
marker = "shutil.copytree(args.fixture.resolve()/variant,sd)"
prefix = prefix.replace(
    marker,
    marker
    + """
app = sd/"apps/emulation_wii"
shutil.copytree(base/"build/gallery-theme/apps/emulation_wii/themes/gallery", app/"themes/gallery")
(app/"theme-choice.txt").write_bytes(b"3\\n")
""",
)
prefix = prefix.replace("Buttons/B = ", "Buttons/Y = " + chr(96) + "Triangle" + chr(96) + "\\nD-Pad/Right = " + chr(96) + "Pad E" + chr(96) + "\\nButtons/B = ")
exec(compile(prefix, str(root / "tests/run_media_dolphin.py"), "exec"))

try:
    def wait_change(name, prev_crop):
        def pred(im):
            return im.crop((254, 31, 428, 71)).tobytes() != prev_crop
        return acquire(pred, name)

    # First frame on ALL tab with gallery theme
    base_im = acquire(
        lambda im: sum(abs(a - b) for a, b in zip(im.getpixel((50, 120)), (108, 234, 208))) <= 30,
        "gallery-base",
    )
    end = time.monotonic() + 15
    while stats[1] == 0 and time.monotonic() < end:
        time.sleep(0.15)
    assert stats[1] > 0, "Dolphin input bridge did not connect"

    prev = base_im
    # Cycle through FC, SFC, GBA, PGM, PSIKYO, MAME, CPS, NEOGEO
    for sysname in ("nes", "snes", "gba", "pgm", "psikyo", "mame", "cps", "neogeo"):
        old = stamp()
        press(8)  # KEY_PLUS (R)
        im = acquire(
            lambda im, p=prev: im.crop((254, 31, 428, 71)).tobytes() != p.crop((254, 31, 428, 71)).tobytes(),
            f"gallery-{sysname}",
            old,
        )
        prev = im

    # Open Settings (2/Y -> code 7) -> Theme menu (A -> code 5)
    old = stamp()
    press(7)
    im_settings = acquire(lambda im, p=prev: im.crop((50, 110, 200, 170)).tobytes() != p.crop((50, 110, 200, 170)).tobytes(), "gallery-settings", old)
    old = stamp()
    press(5)
    im_theme = acquire(lambda im, p=im_settings: im.crop((60, 280, 260, 340)).tobytes() != p.crop((60, 280, 260, 340)).tobytes(), "gallery-theme-menu", old)
    # Back to Settings index (B -> code 6), page 2 (RIGHT -> code 4)
    old = stamp()
    press(6)
    im_s1 = acquire(lambda im, p=im_theme: im.crop((470, 42, 540, 72)).tobytes() != p.crop((470, 42, 540, 72)).tobytes(), "gallery-settings-back", old)
    old = stamp()
    press(2)  # D-pad right
    acquire(lambda im, p=im_s1: im.crop((470, 42, 540, 72)).tobytes() != p.crop((470, 42, 540, 72)).tobytes(), "gallery-settings-p2", old)
    print("PASS: gallery theme 9 systems + theme menu + settings page 2", flush=True)
finally:
    stop.set()
    if p.poll() is None:
        p.terminate()
        p.wait(timeout=10)
    t.join(timeout=1)
    s.close()

sys.path.insert(0, str(root.parent / "FBNeo-PGM-Wii/tools"))
from read_dolphin_fat32 import read_file
log = read_file(raw, "apps/emulation_wii/debug.log")
(shots / "gallery-test.log").write_bytes(log)
assert b"THEME  classic gallery" in log
for sysname in ("base", "nes", "snes", "gba", "pgm", "psikyo", "mame", "cps", "neogeo"):
    assert b"THEME_LOGO  " + sysname.encode() in log, sysname
print("PASS: gallery debug log verified all 9 logos loaded", flush=True)
