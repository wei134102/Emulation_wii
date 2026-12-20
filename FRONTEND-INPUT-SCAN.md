# Wii frontend: controller and ROM scan pilot

Homebrew Channel entry: **Emulation Wii - Input and ROM Test**
App path: sd:/apps/emulation_wii_input_test. The current main app and PGM Chinese test are unchanged.

| Controller | Navigate | Confirm / back | Next / previous platform | Exit |
|---|---|---|---|---|
| Wii Remote | D-pad | A / B | + / - | HOME |
| Wii Remote + Nunchuk | Nunchuk stick or remote D-pad | C / Z, or remote A / B | remote + / - | remote HOME |
| Classic / Classic Pro | D-pad or left stick | A / B | + / - | HOME |
| GameCube | D-pad or main stick | A / B | R / L | Start |

A opens details and A again launches; B backs out of details, or opens search from the list. In search, 1/X clears and 2/Y backspaces. Sticks have a dead zone and require a return towards centre or a distinct direction before the same direction repeats. Inputs from multiple ports share the frontend menu; mappings inside games remain the responsibility of each emulator.

Startup discovery is on-device and non-recursive. Put .nes in sd:/roms/nes, .sfc/.smc in sd:/roms/snes, or .gba in sd:/roms/gba. A filename becomes the initial visible title; reopen the frontend after changes. The existing SD catalog takes precedence by full relative file path and preserves Chinese titles, pinyin, aliases, descriptions and artwork. Use the PC library exporter (platform gamelist.xml and optional aliases.tsv) to customize titles and regenerate catalog and Chinese font together. PGM ZIPs require the curated catalog, including the correct short name and parent/BIOS where needed. The scanner neither opens nor adds PGM/Psikyo archives. Per-game core overrides and in-menu rescan are not in this pilot.

Acceptance: in the FC tab see ZZ Auto Scan Probe if you placed the test ROM; it is deliberately absent from the shipped catalog. Open details with A or Nunchuk C, back out with B or Z. On hardware check one list step per directional press/stick push, both platform directions, then repeat with a second controller/port without restarting. Do not treat success in the frontend as a test of in-game bindings.
