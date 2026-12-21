from pathlib import Path
from hashlib import sha256
import argparse
import json
from adapt_theme import adapt, save_preview, export

PLATFORMS = (".", "nes", "snes", "gba", "mame", "mame-libretro", "arcade", "neogeo", "fba")


def main():
    parser=argparse.ArgumentParser(description="Offline preview and report for a complete classic ES theme pack.")
    parser.add_argument("theme_root",type=Path)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    manifest={}
    for system in PLATFORMS:
        entry=args.theme_root/system/"theme.xml"
        if not entry.is_file():
            manifest[system]={"entry":system+"/theme.xml","status":"missing"}
            continue
        try:
            data, bg, warnings = adapt(entry,args.theme_root)
        except (OSError, ValueError, SyntaxError) as error:
            manifest[system]={"entry":system+"/theme.xml","status":"error","detail":str(error)}
            continue
        name="shared" if system=="." else system
        save_preview(data,args.out/"previews"/(name+".png"))
        manifest[system]={"entry":system+"/theme.xml","status":"converted","background":bg,
                          "bytes":len(data),"sha256":sha256(data).hexdigest(),"notes":warnings}
    # Wii still accepts only one asset, so export one representative EN entry.
    default=next((name for name in ("nes",".",*PLATFORMS) if manifest[name]["status"]=="converted"),None)
    if default is None:
        parser.error("No supported theme entries")
    export(args.theme_root/default/"theme.xml",args.theme_root,args.out)
    (args.out/"theme-report.json").write_text(json.dumps({"asset_entry":default,"systems":manifest},
                  ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(args.out/"theme-report.json")


if __name__=="__main__":
    main()
