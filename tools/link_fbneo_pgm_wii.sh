#!/usr/bin/env bash
set -euo pipefail
archive=${1:?Pass the new FBNeo PGM libretro .a}
wrapper=${2:?Pass the isolated Wii frontend build directory}
name=${3:-ew_fbneo_pgm}
case "$name" in ew_fbneo_pgm|ew_fbneo_pgm_diag) ;; *) exit 2 ;; esac
sdk=${DEVKITPRO:-/e/code/wii/devkitPro}
export DEVKITPRO="$sdk" DEVKITPPC="$sdk/devkitPPC"
elf2dol=${EW_ELF2DOL:-/c/devkitPro/tools/bin/elf2dol.exe}
test -f "$archive"
test -f "$wrapper/Makefile.wii"
cd "$wrapper"
# TARGET_NAME is given on the command line so the known baseline is not overwritten.
cp "$archive" libretro_wii.a
make -f Makefile.wii EXTERNAL_LIBOGC=1 HAVE_NETWORKING=0 HAVE_CHEEVOS=0 \
      "ELF2DOL=$elf2dol" "TARGET_NAME=$name" "${name}_wii.dol"
