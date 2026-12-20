# Stable SD entry and emulator replacement

CN4 separates three stages:

1. Emulation Wii - SD Entry is an ordinary Homebrew application. It opens the fixed frontend DOL on the SD card and reports an error status if no suitable DOL is present. It does not install a system channel.
2. The frontend restores the platform, search and last launched ROM from its existing resume record. The entry path is the same regardless of which emulator is selected.
3. Native game exit is an independent compatibility check. A returned loader or supported forwarder target is required. Do not assume the SD entry will take control after a stock emulator exits.

Launcher priorities are a single-ROM override, a platform override, and the built-in launcher. For example:

    FC=sd:/apps/fceugx/boot.dol|split
    ROM nes/FC Probe.nes=sd:/apps/alternate_fc/boot.dol|split

The key after ROM is the exact filename and path displayed in the frontend details, relative to roms/. Preserve existing ROM names. Mode split passes directory and filename separately, path passes the full ROM path, menu starts the emulator without ROM arguments. Configuration is UTF-8 (with or without BOM), read when the frontend opens.

Build from the project root:
    python tools/build_wii.py --input-scan-test --scan-rom-root F:/roms --font H:/fonts/LXGW-WenKai/LXGWWenKai-Regular.ttf --font-license H:/fonts/LXGW-WenKai/OFL.txt
    python tools/build_sd_entry.py

Upstream FCE Ultra GX, Snes9x GX and Visual Boy Advance GX document Return to Loader after autoboot. That describes the app's normal exit intent, not a verified return to this frontend on the versions currently on the SD card. PGM uses a separate frontend and has not been certified for this return route. No Wii system or physical SD changes were made in this iteration.

Upstream documentation:
    https://github.com/dborth/fceugx#autoboot-wii
    https://github.com/dborth/snes9xgx#autoboot-wii
    https://github.com/dborth/vbagx#autoboot-wii


## CN5 return and selection recovery

- The frontend writes resume.tmp before rotating resume.txt to resume.bak. EWRET1 records remain compatible. If the current record is corrupt or its ROM is missing from the filtered catalogue, try the backup; if neither resolves, keep the default view. This does not modify game saves.
- Dolphin A: deliberately put an invalid byte after a complete current record and confirmed recovery from backup. From details, a homebrew probe validated its ROM arguments and explicitly reopened SD Entry. Logs showed a second frontend start and selection restore, and the final rendered frame matched the original selected row pixel for pixel. The probe is not bundled.
- Dolphin B: the per-game override launched the same homebrew NES ROM in the unmodified FCE Ultra GX 4.0.6; normal resume write and backup rotation also passed.
- A passing probe does not establish that a stock emulator returns to Emulation Wii via its own Exit menu. None of those return paths is certified in this build. Reopening the frontend from HBC resumes the last game selection. No physical SD writes, Wii channel installation or system modification in this iteration.


## Independent DOL for a compatible loader

- Hardware-test payload: dist/cn5-hardware-return/apps/emulation_wii_return_test/frontend.dol.
- Its SD path is sd:/apps/emulation_wii_return_test/frontend.dol. Companion assets stay in the same SD directory. The DOL starts normally with no launch arguments and attempts resume.txt, then resume.bak, on every start. This makes it both a cold-start and re-entry target.
- Loader comparison, limited to ordinary homebrew launch: WiiFlow Lite 04ebdbf5 separates writeStub() from _launchHomebrew()/BootHomebrew(); USB Loader GX 464c500a prepares the configured return context separately from invoking the Homebrew DOL. Starting the frontend DOL is not in itself a request to return to it later.
- This delivery does not set a Wii channel destination or install anything into the Wii system. A compatible loader must supply and honor its own supported return destination; test that separately on real hardware.


## CN6 installed channel candidates (not automatic return)

The isolated HBC app is Emulation Wii - CN6 Channel Scan. On the game list, Wii Remote 1 or Classic/GameCube X opens a read-only scan through libogc ES_GetNumTitles/ES_GetTitles. It lists installed user application-channel IDs, with the four-character code when printable; it does not inspect a channel's launch payload or infer that it is a forwarder. The channel list is never written to a log. A stores only the confirmed candidate in its SD directory under return-candidate.txt. The file is not consumed by the game launcher in this version, so no channel is ever launched or changed by selecting it. B returns to the library and the same selected game.


## CN7 Wii result and CN8 default SFC

The Wii user confirmed CN7 automatically returned after the default FC game. Its log shows the return callback configured before FC handoff, followed by a new CN7 session restoring selection. Their SFC attempt on CN7 shows the return path was explicitly not armed, as expected. CN8 applies the same callback in the frontend for the default SFC launcher, while keeping the FC path and forwarder target unchanged. Custom emulator overrides and other systems are not enabled. No emulator DOL was edited.
## CN10 彩京自动扫描和可玩状态

- 扫描 SD:/roms/psikyo 下当前专核清单识别的 39 个 ROM 短名。只加入实际存在、非空的文件；陌生 ZIP、其他街机目录和 BIOS 不加入。保留已有手工目录资料并按完整路径去重。
- 绿色「可玩」仅用于有真机记录且 ZIP 文件大小、中央目录指纹都匹配的四个套件。黄色「待测」包含仅 Dolphin 通过、未跑通或本地 ZIP 封装不同的版本。红色「有问题」用于对应具体 ROM 归档的可复现内存或视频分配错误。颜色只作提示，不限制手动启动。
- 启动不读完整 ZIP，只查看已知大小和中央目录；核心启动时验证 ROM 成员。该指纹不是完整文件哈希。区域变体如需母版，仍须保留依赖。
- 默认启动现有 sd:/apps/ew_fbneo_psikyo/boot.dol，前端仍在 sd:/apps/emulation_wii_channel_test/frontend.dol。核心、通道、用户清单不改。
- 用 tools/build_psikyo_allowlist.py 从测试清单与故障日志更新 source/psikyo_verified.h；Dolphin 结果不能自行晋升为绿色。
## CN11 PGM automatic scan

PGM ZIP discovery uses the stock Wii Batch driver index and scans sd:/roms/pgm/ and sd:/roms/pgm_batch_test/. pgm.zip is BIOS and never becomes a game entry. For identical known archives in the two roots, existing catalogue paths take priority, otherwise keep the primary pgm directory. Titles in catalog.tsv retain priority. Red denotes a confirmed error for the same ZIP identity, yellow is pending or a different ZIP revision, and green requires actual Wii evidence plus matching BIOS and, where required, the original parent in the same directory. The current PGM Batch DOL and forwarder are not replaced.

Regenerate source/pgm_verified.h with tools/build_pgm_index.py <core checkout> <curated library> <output header> [marked SD root]. Use tools/subset_font.py with --previous-font to preserve existing CJK glyphs while adding the new labels.
# CN12 彩京中文名

data/psikyo-titles-zh.tsv separates the displayed Chinese names from ROM short names.
It covers all 39 sets in the current Wii Psikyo driver list. Where available, use the
existing local Chinese arcade command index and the project's four verified titles;
other labels are display translations, with regional/set suffixes kept distinct.
To regenerate source/psikyo_verified.h, use tools/build_psikyo_allowlist.py as before;
it requires all 39 names and rejects duplicate labels. No ROM identity or compatibility
status is changed. The SD payload remains apps/emulation_wii_channel_test/frontend.dol.
## CN13 library scan settings

On the main game list, Wii Remote 2 or Classic/GameCube Y opens Library Scan.
Choose Scan Now to replace the saved snapshot, or toggle automatic scan on startup.
B returns to the same list; 1/X remains the existing Wii channel picker.
With automatic scan off, use the last valid scan cache (and its backup on interruption),
or the curated catalogue if no saved scan exists. No directory traversal happens on startup
in this mode. Scan Now rebuilds the list and keeps the selection if the same ROM is still visible.
Changes to SD contents become visible after Scan Now. The on-card update seeds a verified
snapshot first and sets automatic scanning off. Core DOLs and WBFS/WAD paths do not change.
## CN14 scan progress

The lower half of the scan page shows live recognized-ROM counts for FC, SFC,
GBA, PGM and Psikyo. Counts measure readable/recognized entries seen in this pass
and do not imply playability. The most recently recognized platform is highlighted
while the card is being examined. There is no guessed percentage. Display refresh is
limited to about six updates per second; both manually requested and enabled
startup scans can show it. A cached startup still does not traverse ROM folders.
## CN15 long-title scrolling test

The catalogue is unchanged. Measure the display form with a bounded binary prefix
search and cache both displayed title widths for reuse across adjacent rows.
Each cache is cleared when the catalogue changes. Scrolling begins only after the
selected title has settled and updates at approximately 15 Hz. This keeps
the complete title accessible while avoiding repeated measurement during navigation.

CN15 replaces only frontend.dol. On the marked test SD, the original is renamed
frontend_CN14_backup.dol in the same app directory. No settings, WAD, ROM, core, font,
or prefilled cache is modified by the update. For a Wii check: select PGM, move
up and down through rows 27–34, then pause on 29/30 to verify marquee text.
## CN16 manual arcade statuses

On a PGM or Psikyo game details page (A from the list), press Wii Remote 2 or
Classic/GameCube Y. Pick Pending, Playable, Problem, or Restore Automatic.
A saves that game only and returns to details; B cancels. Outside the picker,
A in the details page still starts the game. A manual mark appears in details
and overrides the automatic color in the list without blocking launch.

arcade-status.tsv stores overrides under the app with full ROM paths relative
to roms/. It is separate from the scan cache and is not regenerated by a rescan.
Current opt-in covers PGM/Psikyo; future arcade systems can use the same store.
The previous good file is retained as arcade-status.bak. Console systems are
unaffected. The SD update only renames the prior frontend DOL and installs the
new DOL at the same path.


## CN17: Settings and themes

On the game list, press Wii Remote 2 or Classic/GameCube Y to open Settings.
Use Left/Right to change pages, Up/Down to select, A to open, and B to go back.
Page 1 groups Theme, Game Library Scan, Return Channel, and About. Page 2
shows non-interactive placeholders for controller settings and cover management.
The existing scan/channel screens and in-game launch and return behavior are unchanged.
A in game details still launches the game; 2/Y still edits PGM/Psikyo status there.

Theme supports Default, Retro Rack, and an already-installed custom theme. Retro
Rack uses simple built-in platform icons with no extra files. Use A to apply and
save the current selection to `theme-choice.txt` in the app directory. Without
a recorded selection, a valid existing `theme.ewt` is used as before. Selecting
Default ignores, but does not delete, the imported theme. If custom assets are
invalid, startup falls back to Default.
