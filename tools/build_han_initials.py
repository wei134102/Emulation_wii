"""Build the compact Wii first-letter map from the pinned pypinyin dictionary."""
import argparse
import unicodedata
from pathlib import Path
from import_gamelists import keys
from pypinyin.constants import PINYIN_DICT

START, END = 0x3400, 0x9FFF

def write_initials(output):
    values = bytearray(END - START + 1)
    for cp, readings in PINYIN_DICT.items():
        if not START <= cp <= END:
            continue
        spelling = unicodedata.normalize("NFD", readings.split(",", 1)[0])
        if spelling and "a" <= spelling[0].lower() <= "z":
            values[cp - START] = ord(spelling[0].lower())
    hello = "".join(chr(values[ord(c)-START]) for c in "圣火徽章")
    assert hello == "shhz" and keys("圣火徽章")[1] == hello
    rows = [",".join(str(v) for v in values[i:i+40]) for i in range(0, len(values), 40)]
    output.write_text("/* Generated from pypinyin (MIT); see PYPINYIN-LICENSE.txt. */\n"
                      "static const unsigned char han_initials[] = {\n"
                      + ",\n".join(rows) + "\n};\n",encoding="ascii")

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("output",type=Path)
    write_initials(p.parse_args().output)
