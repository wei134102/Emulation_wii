# FCE Ultra GX opt-in frontend return proof

For Wii only. Source is FCE Ultra GX 4.0.6 in build/fceu-source-4.0.6. Apply
tools/fceu-ultra-gx-4.0.6-return.patch to a separate copy (git apply --ignore-space-change handles the CRLF snapshot). The patch adds the
same app-level DOL handoff used by Emulation Wii, not a channel, installer,
system patch, or modification to the user's existing emulator binary.

Frontend launch contract:
  argv[0] sd:/apps/ew_fceugx_return/boot.dol
  argv[1] actual ROM folder (e.g. sd:/roms/nes)
  argv[2] file's basename
  argv[3] --ew-return
  argv[4] sd:/apps/emulation_wii_input_test/boot.dol

The optional return requires exactly five arguments, successful direct FC
game loading, the exact allowlisted frontend DOL, and normal Auto/Return to
Loader exit. On HOME -> Exit -> Quit Game -> OK, FCE performs its own normal
save/thread shutdown. The return file is staged and validated before the FAT
driver is unmounted. Missing/invalid frontend or insufficient staging space
uses the original exit behavior. Frontend reopens and restores its normal
saved selection; nothing replaces the system's Homebrew Channel.

Rebuild uses devkitPPC and matching libogc2/portlibs from the upstream
libogc2 package repository. Packages were unpacked into a build-only
directory after repository SHA256 verification. No global SDK update or
installer/keyring changes. Existing devkitPPC binaries and standard
elf2dol/bin2s tools are reused. The experimental app uses its own
ew_fceugx_return configuration and data defaults, separate from fceugx.

Test: tests/fceu_return_test.cpp covers exact argument opt-in, inactive
autoload, and missing, invalid and out-of-memory preparation failures.
It links the actual ew_return.cpp with a mock for the transport. Physical
Wii validation still required after any Dolphin result.


Staged app: dist/fceu-return-test/apps/ew_fceugx_return (boot.dol plus icon and meta).
boot.dol SHA256: CFA79D832A7372589C2CD66254CE14A402945DF03AC49C49699D44093EF2FCC6.
The provisional earlier DOL was only for fixture development. Use this final isolated
DOL for actual verification. The app package contains no game files.

Return lifetime regression: FCE clears its startup-only autoboot flag before
gameplay. Return opt-in stays armed for normal exit based on the earlier
successful game load and exact args, not the flag passed to the exit hook.
The original stock fallback still receives its unchanged argument.
