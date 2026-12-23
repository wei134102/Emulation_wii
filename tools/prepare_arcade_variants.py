"""Preview/stage RetroArch directory save overrides for ordinary PGM/Psikyo variants.

Never changes ZIP data, the core binary, the core's main config, the launcher
configuration, or existing override files. Default is a read-only preview.
"""
import argparse
from pathlib import Path

CORES = {"pgm": ("fbneo_pgm", "FinalBurn Neo (pgm subset)"),
         "psikyo": ("fbneo_psikyo", "FinalBurn Neo (psikyo subset)")}
OVERRIDE = """# Emulation Wii variant: keep saves beside the exact content
savefiles_in_content_dir = "true"
savestates_in_content_dir = "true"
sort_savefiles_enable = "false"
sort_savestates_enable = "false"
sort_savefiles_by_content_enable = "false"
sort_savestates_by_content_enable = "false"
"""

def plan(sd: Path, platform: str):
    sd = sd.resolve()
    core, library = CORES[platform]
    app = sd / "apps/emulation_wii/cores" / core
    config_dir = app / "config" / library
    if not (app / "retroarch.cfg").is_file():
        raise ValueError("Missing core configuration: " + str(app))
    if not config_dir.resolve().is_relative_to(sd):
        raise ValueError("Configuration directory leaves selected SD tree")
    config = (app / "retroarch.cfg").read_text(encoding="utf-8-sig")
    wanted = f'rgui_config_directory = "sd:/apps/emulation_wii/cores/{core}/config"'
    if wanted not in config.splitlines():
        raise ValueError("Nonstandard configuration path; no changes")
    if 'auto_overrides_enable = "false"' in config.splitlines():
        raise ValueError("Core directory overrides are disabled")
    root = sd / "roms" / platform
    if not root.is_dir():
        raise ValueError("Missing platform ROM folder")
    # RetroArch game-level overrides take priority. Do not use any ROM
    # basename as a directory override name, including the original set.
    stems = {p.stem.casefold() for p in root.rglob("*.zip") if p.is_file()}
    rows, seen = [], set()
    for d in sorted(p for p in root.iterdir() if p.is_dir()):
        if not d.resolve().is_relative_to(root.resolve()) or d.is_symlink():
            raise ValueError("Linked variant folder not supported: " + d.name)
        zips = [p for p in d.iterdir() if p.is_file() and p.suffix.lower() == ".zip"]
        if not zips:
            continue
        key = d.name.casefold()
        if key == platform or key == library.casefold() or key in seen or key in stems:
            raise ValueError("Ambiguous content directory: " + d.name)
        seen.add(key)
        for z in zips:
            if z.stem.casefold() == key or (config_dir / (z.stem + ".cfg")).exists():
                raise ValueError("Existing or ambiguous game override: " + z.name)
        out = config_dir / (d.name + ".cfg")
        if out.exists():
            if out.read_text(encoding="utf-8") != OVERRIDE:
                raise ValueError("Existing directory override: " + str(out))
        else:
            rows.append((out, OVERRIDE))
    return rows

def apply(rows):
    for path, _ in rows:
        if path.exists():
            raise FileExistsError(path)
    for path, data in rows:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(data)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sd", type=Path, help="SD READY or selected SD root")
    p.add_argument("platform", choices=CORES)
    p.add_argument("--apply", action="store_true", help="create only new directory overrides")
    a = p.parse_args()
    rows = plan(a.sd, a.platform)
    for path, _ in rows:
        print(path)
    print(f"{len(rows)} new per-directory override(s); existing files unchanged.")
    if a.apply:
        apply(rows)

if __name__ == "__main__":
    main()
