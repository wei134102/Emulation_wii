#!/usr/bin/env bash
set -euo pipefail
root=${1:?Path to the extracted libretro FBNeo source tree}
sdk=${DEVKITPRO:-/e/code/wii/devkitPro}
export DEVKITPRO="$sdk" DEVKITPPC="$sdk/devkitPPC"
if test -n "${EW_HOST_BIN:-}"; then
   export PATH="$(cygpath -u "$EW_HOST_BIN"):$PATH"
fi
project="$(cd "$(dirname "$0")/.." && pwd)"
target="$root/src/burner/libretro"
test -f "$target/Makefile"
cp "$project/tools/Makefile.fbneo-pgm" "$target/Makefile.pgm"
cd "$target"
flags=(platform=wii SUBSET=pgm ENABLE_RECOMPILER_FRAMEWORK=0 INCLUDE_7Z_SUPPORT=0 INCLUDE_CHD_SUPPORT=0 FASTMATH=0)
if test -n "${EW_FBNEO_SHA:-}"; then
    flags+=("GIT_VERSION=${EW_FBNEO_SHA:0:8}" GIT_DATE=)
fi
if ! test -f ../../dep/generated/driverlist.h || ! test -f ../../cpu/m68k/m68kops.c; then
    make "${flags[@]}" generate-files
fi
make "${flags[@]}" -j8
