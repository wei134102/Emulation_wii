"""Generate an original GBA yellow-screen test and gamelist."""
import argparse
import struct
from pathlib import Path


def yellow_rom() -> bytes:
    rom = bytearray(32768)
    struct.pack_into("<I", rom, 0, 0xEA00002E)  # ARM branch to 0xC0
    rom[0xA0:0xAC] = b"EW YEL PROBE"
    rom[0xAC:0xB2] = b"EWYE00"
    rom[0xB2] = 0x96
    rom[0xBD] = (-sum(rom[0xA0:0xBD]) - 0x19) & 0xFF
    # Set backdrop color RGB555 yellow and enable video, then idle.
    code = (0xE59F0014, 0xE59F1014, 0xE1C010B0, 0xE59F0010,
            0xE3A01000, 0xE1C010B0, 0xEAFFFFFE, 0x05000000, 0x03FF, 0x04000000)
    struct.pack_into("<10I", rom, 0xC0, *code)
    return bytes(rom)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    root = parser.parse_args().root
    rom = root / "roms/gba/GBA Yellow Probe.gba"
    rom.parent.mkdir(parents=True, exist_ok=True)
    rom.write_bytes(yellow_rom())
    (root / "gba.xml").write_text(
        "<gameList><game><path>GBA Yellow Probe.gba</path><name>GBA Yellow Probe</name></game></gameList>",
        encoding="utf-8",
    )
    print(rom)


if __name__ == "__main__":
    main()
