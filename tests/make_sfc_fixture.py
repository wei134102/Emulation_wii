"""Generate a green-screen, original SNES LoROM and its Emulation Wii gamelist."""
import argparse
import struct
from pathlib import Path


def green_rom() -> bytes:
    rom = bytearray(32768)
    code = bytes.fromhex("""
        78 D8 4B AB
        A9 80 8D 00 21
        9C 0B 42 9C 0C 42 9C 2C 21 9C 2D 21 9C 30 21 9C 31 21
        9C 21 21 A9 E0 8D 22 21 A9 03 8D 22 21
        A9 0F 8D 00 21
        80 FE
    """)
    rom[:len(code)] = code
    rom[0x7FC0:0x7FD5] = b"EW GREEN PROBE".ljust(21)
    rom[0x7FD5:0x7FDC] = bytes((0x20, 0, 5, 0, 1, 0, 0))
    struct.pack_into("<H", rom, 0x7FFC, 0x8000)
    checksum = (sum(rom) + 510) & 0xFFFF
    struct.pack_into("<HH", rom, 0x7FDC, checksum ^ 0xFFFF, checksum)
    assert sum(rom) & 0xFFFF == checksum
    return bytes(rom)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    root = parser.parse_args().root
    target = root / "roms/snes/SFC Green Probe.sfc"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(green_rom())
    (root / "sfc.xml").write_text(
        "<gameList><game><path>SFC Green Probe.sfc</path><name>SFC Green Probe</name></game></gameList>",
        encoding="utf-8",
    )
    print(target)


if __name__ == "__main__":
    main()
