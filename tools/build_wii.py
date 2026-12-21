#!/usr/bin/env python3
"""Build Wii DOL and a Homebrew Channel SD bundle without installing global libraries."""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from import_gamelists import compile_catalog, read_overrides, write_catalog
from subset_font import make_font
from texture import demo_cover
from build_reload_stub import build_reload_stub
from build_han_initials import write_initials

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
DIST = ROOT / "dist"
APP = DIST / "apps/emulation_wii"
VERSION = "0.7.0"
BUNDLE = f"Emulation-Wii-{VERSION}-SD.zip"

def run(*argv):
    subprocess.run([str(x) for x in argv], cwd=ROOT, check=True)

def binpath(folder: Path, name: str) -> Path:
    return folder / (name + (".exe" if os.name == "nt" else ""))

def embed(name: str, data: bytes) -> str:
    rows = (",".join(str(x) for x in data[i:i + 24]) for i in range(0, len(data), 24))
    return f"static const unsigned char {name}[] = {{\n" + ",\n".join(rows) + "\n};\n"

def build(sdk: Path, source_font: Path, license_file: Path, installed_grrlib: bool, pgm_batch_test: bool = False, pgm_library_test: bool = False, input_scan_test: bool = False,
          scan_rom_root: Path | None = None, hardware_return_test: bool = False, channel_scan_test: bool = False, return_handoff: bool = False, sd_layout: bool = False, unified_arcade: bool = False, token_pgm_psikyo: bool = False) -> None:
    BUILD.mkdir(parents=True, exist_ok=True)
    APP.mkdir(parents=True, exist_ok=True)
    write_initials(BUILD / "han_initials.h")
    ppcbin = sdk / "devkitPPC/bin"
    gcc = binpath(ppcbin, "powerpc-eabi-gcc")
    elf2dol = binpath(sdk / "tools/bin", "elf2dol")
    if not gcc.is_file() or not elf2dol.is_file():
        raise FileNotFoundError(f"devkitPPC or elf2dol missing under {sdk}")
    ppc = sdk / "portlibs/ppc"
    wii = sdk / "portlibs/wii"
    ogc = sdk / "libogc"
    vendor = ROOT / "external/GRRLIB/GRRLIB"
    gfx = vendor / "GRRLIB"
    pngu = vendor / "lib/pngu"

    rows = compile_catalog([("nes", ROOT / "data/fc.xml"), ("snes", ROOT / "data/sfc.xml"),
                            ("gba", ROOT / "data/gba.xml")], read_overrides(ROOT / "data/aliases.tsv"))
    index = BUILD / "sample.tsv"
    write_catalog(index, rows)
    font = BUILD / "sample.ttf"
    make_font(source_font, index, font)
    (BUILD / "assets.h").write_text(f'#define EMU_VERSION "{VERSION}"\n' +
                                         embed("demo_catalogue", index.read_bytes()) +
                                         embed("demo_font", font.read_bytes()) +
                                         "".join(embed(f"cover_{i}", demo_cover(i)) for i in range(5)),
                                         encoding="ascii")

    arch = ["-DGEKKO", "-DHW_RVL", "-mrvl", "-mcpu=750", "-meabi", "-mhard-float"]
    common = arch + ["-O2", "-ffunction-sections", "-fdata-sections", "-Wall", "-Wextra"]
    if sd_layout:
        common.append("-DEW_SD_LAYOUT")
    if unified_arcade:
        common.append("-DEW_UNIFIED_ARCADE")
    if token_pgm_psikyo:
        common.append("-DEW_TOKEN_PGM_PSIKYO")
    if pgm_batch_test:
        common.append('-DEW_PGM_BATCH_TEST')
    if pgm_library_test:
        common.append('-DEW_PGM_LIBRARY_TEST')
    if input_scan_test:
        common.append("-DEW_INPUT_SCAN_TEST")
    if hardware_return_test:
        common.append("-DEW_HARDWARE_RETURN_TEST")
    if channel_scan_test:
        common.append("-DEW_CHANNEL_SCAN_TEST")
    if return_handoff:
        common.append("-DEW_RETURN_HANDOFF")
        blob = build_reload_stub(sdk, BUILD / "reload-stub")
        (BUILD / "reload_stub.h").write_text(embed("ew_reload_stub", blob), encoding="ascii")
    includes = [BUILD, ogc / "include", ppc / "include", ppc / "include/freetype2", wii / "include"]
    sources = sorted((ROOT / "source").glob("*.c")) + sorted((ROOT / "source").glob("*.S"))
    if not installed_grrlib:
        if not (gfx / "grrlib.h").is_file() or not (pngu / "pngu.c").is_file():
            raise FileNotFoundError("GRRLIB source missing: initialize submodules or pass --installed-grrlib")
        includes = [gfx, pngu, *includes]
        sources += sorted(gfx.glob("*.c")) + [pngu / "pngu.c"]
    objects = []
    for source in sources:
        obj = BUILD / f"{source.stem}.o"
        run(gcc, *common, *(f"-I{x}" for x in includes), "-c", source, "-o", obj)
        objects.append(obj)
    elf = BUILD / "emulation_wii.elf"
    libs = (["-lgrrlib", "-lpngu"] if installed_grrlib else []) + [
        "-lfreetype", "-lbrotlidec", "-lbrotlicommon", "-lbz2", "-lpng", "-ljpeg",
        "-lz", "-lfat", "-lwiiuse", "-lbte", "-logc", "-lm",
    ]
    run(gcc, *arch, "-Wl,--gc-sections", *objects,
        f"-L{wii / 'lib'}", f"-L{ppc / 'lib'}", f"-L{ogc / 'lib/wii'}", *libs, "-o", elf)
    executable = "frontend.dol" if hardware_return_test else "boot.dol"
    run(elf2dol, elf, APP / executable)
    if hardware_return_test:
        pass  # build_sd_entry.py supplies the HBC metadata for this variant.
    elif pgm_batch_test:
        (APP / "meta.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<app version="1"><name>' + ('Emulation Wii - Input and ROM Test' if input_scan_test else 'Emulation Wii - PGM Chinese Test') + '</name>'
            f'<version>{VERSION}</version><short_description>Chinese PGM catalogue to FBNeo Batch</short_description></app>\n',
            encoding="ascii")
    else:
        shutil.copy2(ROOT / "data/meta.xml", APP / "meta.xml")
    shutil.copy2(ROOT / "data/icon.png", APP / "icon.png")
    shutil.copy2(license_file, APP / "FONT-OFL.txt")
    shutil.copy2(ROOT / "external/pypinyin/LICENSE.txt", APP / "PYPINYIN-LICENSE.txt")
    for rel in ("LICENSE", "LICENCE", "LICENSE.txt", "LICENCE.md", "LICENSE.md"):
        candidate = ROOT / "external/GRRLIB" / rel
        if candidate.is_file():
            shutil.copy2(candidate, APP / "GRRLIB-LICENSE.txt")
            break
    if not (APP / "GRRLIB-LICENSE.txt").is_file():
        license_root = sdk / "portlibs/wii/licenses"
        candidates = sorted(p for p in license_root.glob("**/*") if p.is_file() and "grrlib" in str(p).lower())
        if candidates:
            shutil.copy2(candidates[0], APP / "GRRLIB-LICENSE.txt")
    # Fixed selection: user catalogues previously copied into dist are not repackaged.
    selected = [executable, "meta.xml", "icon.png", "FONT-OFL.txt", "GRRLIB-LICENSE.txt", "PYPINYIN-LICENSE.txt"]
    if input_scan_test:
        shutil.copy2(ROOT / "data/emulators.cfg", APP / "emulators.cfg")
        selected.append("emulators.cfg")
    if pgm_batch_test:
        proof_data = ROOT / ("data/pgm-library-test" if pgm_library_test else "data/pgm-launch-test")
        catalog = proof_data / "catalog.tsv"
        if not catalog.is_file():
            # A public source checkout has no private SD test catalogue.
            catalog = index
        content = catalog.read_bytes()
        if not content.startswith(b"EMULATION_WII_V1\n") or b"\r" in content:
            raise ValueError("Wii catalog requires UTF-8 without BOM and LF line endings")
        shutil.copy2(catalog, APP / "catalog.tsv")
        if (proof_data / "details").is_dir():
            shutil.copytree(proof_data / "details", APP / "details", dirs_exist_ok=True)
        make_font(source_font, APP / "catalog.tsv", APP / "font.ttf", APP / "details", scan_rom_root)
        (APP / "debug.enable").touch(exist_ok=True)
        selected += ["catalog.tsv", "font.ttf", "debug.enable"]
        for resource in ("details", "covers", "theme.ewt"):
            source = proof_data / resource
            target = APP / resource
            if source.is_dir():
                shutil.copytree(source, target, dirs_exist_ok=True)
                selected.extend(p.relative_to(proof_data).as_posix() for p in source.rglob("*") if p.is_file())
            elif source.is_file():
                shutil.copy2(source, target)
                selected.append(resource)
    if hardware_return_test:
        print(f"Payload: {APP / executable}")
        return  # The final package includes the separate entry DOL.
    with ZipFile(DIST / BUNDLE, "w", ZIP_DEFLATED) as z:
        for name in selected:
            item = APP / name
            if item.is_file():
                z.write(item, item.relative_to(DIST).as_posix())
    print(f"DOL: {APP / 'boot.dol'}")
    print(f"SD bundle: {DIST / BUNDLE}")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    default_sdk = Path("C:/devkitPro") if os.name == "nt" else Path(os.environ.get("DEVKITPRO", "/opt/devkitpro"))
    p.add_argument("--devkitpro", type=Path, default=default_sdk)
    p.add_argument("--font", type=Path, required=True)
    p.add_argument("--font-license", type=Path, required=True)
    p.add_argument("--installed-grrlib", action="store_true", help="use SDK library instead of pinned submodule")
    p.add_argument("--pgm-batch-test", action="store_true", help="isolate an experimental FBNeo PGM launch build")
    p.add_argument("--pgm-library-test", action="store_true", help="experimental multi-platform library with FBNeo Batch")
    p.add_argument("--input-scan-test", action="store_true", help="isolated controller and ROM scan pilot")
    p.add_argument("--scan-rom-root", type=Path, help="add current SD file names and common Chinese to the test font")
    p.add_argument("--hardware-return-test", action="store_true", help="standalone CN5 hardware test; requires --input-scan-test")
    p.add_argument("--channel-scan-test", action="store_true", help="isolated read-only installed-channel picker")
    p.add_argument("--return-handoff", action="store_true", help="arm the normal return callback for the selected installed channel across supported systems")
    a = p.parse_args()
    if a.return_handoff and not a.channel_scan_test:
        p.error("--return-handoff requires --channel-scan-test")
    if a.channel_scan_test and not a.hardware_return_test:
        p.error("--channel-scan-test requires --hardware-return-test")
    if a.hardware_return_test and not a.input_scan_test:
        p.error("--hardware-return-test requires --input-scan-test")
    if sum((a.pgm_batch_test, a.pgm_library_test, a.input_scan_test)) > 1:
        p.error("choose only one PGM test variant")
    if a.pgm_library_test:
        BUILD = ROOT / "build/pgm-chinese-library"
        DIST = ROOT / "dist/pgm-chinese-library"
        APP = DIST / "apps/emulation_wii_pgm_test"
        VERSION = "0.7.0-pgm-test2"
        BUNDLE = f"Emulation-Wii-{VERSION}-SD.zip"
    if a.pgm_batch_test:
        BUILD = ROOT / "build/pgm-chinese-launch"
        DIST = ROOT / "dist/pgm-chinese-launch"
        APP = DIST / "apps/emulation_wii_pgm_test"
        VERSION = "0.7.0-pgm-test1"
        BUNDLE = f"Emulation-Wii-{VERSION}-SD.zip"
    if a.input_scan_test:
        BUILD = ROOT / ("build/input-rom-test-cn5" if a.scan_rom_root else "build/input-rom-test")
        DIST = ROOT / ("dist/input-rom-test-cn5" if a.scan_rom_root else "dist/input-rom-test")
        APP = DIST / "apps/emulation_wii_input_test"
        VERSION = "0.7.0-input-rom-cn5" if a.scan_rom_root else "0.7.0-input-rom-test"
        BUNDLE = f"Emulation-Wii-{VERSION}-SD.zip"
    if a.hardware_return_test:
        BUILD = ROOT / "build/cn5-hardware-return"
        DIST = ROOT / "dist/cn5-hardware-return"
        APP = DIST / "apps/emulation_wii_return_test"
        VERSION = "0.7.0-cn5-return-test"
    if a.channel_scan_test:
        BUILD = ROOT / "build/cn6-channel-scan"
        DIST = ROOT / "dist/cn6-channel-scan"
        APP = DIST / "apps/emulation_wii_channel_test"
        VERSION = "0.7.0-cn6-channel-test"
    if a.return_handoff:
        BUILD = ROOT / "build/cn17-settings"
        DIST = ROOT / "dist/cn17-settings"
        APP = DIST / "apps/emulation_wii_channel_test"
        VERSION = "0.7.0-cn17-settings"
    try:
        build(a.devkitpro, a.font, a.font_license, a.installed_grrlib, a.pgm_batch_test or a.pgm_library_test or a.input_scan_test,
              a.pgm_library_test or a.input_scan_test, a.input_scan_test, a.scan_rom_root, a.hardware_return_test, a.channel_scan_test, a.return_handoff)
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        print(e, file=sys.stderr)
        sys.exit(1)
