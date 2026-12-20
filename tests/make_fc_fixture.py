"""Generate an original iNES color-screen ROM and gamelist for the FC launch test."""
import argparse
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("root",type=Path)
a=p.parse_args()
rom=a.root/"roms/nes/FC Probe.nes"
rom.parent.mkdir(parents=True,exist_ok=True)
program=bytearray.fromhex("""
78 D8 A2 FF 9A A9 00 8D 00 20 8D 01 20
2C 02 20 2C 02 20 10 FB 2C 02 20 10 FB
A9 3F 8D 06 20 A9 00 8D 06 20 A9 16 8D 07 20
A9 00 8D 06 20 8D 06 20 8D 05 20 8D 05 20
A9 0A 8D 01 20
""")
jump=0xc000+len(program)
program+=bytes((0x4c,jump&255,jump>>8))
prg=bytes(program).ljust(0x3ffa,b"\xea")+b"\x00\xc0"*3
rom.write_bytes(b"NES\x1a\x01\x01"+bytes(10)+prg+bytes(8192))
(a.root/"probe.xml").write_text(
    "<gameList><game><path>Other.nes</path><name>AAA Other</name></game>"
    "<game><path>FC Probe.nes</path><name>FC Probe</name></game></gameList>",encoding="utf-8")
print(rom)
