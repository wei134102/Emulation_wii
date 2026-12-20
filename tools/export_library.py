"""Export one offline, copy-ready Emulation Wii game library."""
from __future__ import annotations

import argparse
import json
import queue
import shutil
import sys
import tempfile
import threading
from pathlib import Path

from PIL import Image

from import_gamelists import compile_catalog, read_overrides, write_catalog
from subset_font import make_font
from texture import BACKDROP, cover_texture, write_asset

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
APP = Path("apps/emulation_wii")
PLATFORMS = {"nes": ("FC", {".nes"}), "snes": ("SFC", {".sfc", ".smc"}), "gba": ("GBA", {".gba"}),
             "pgm": ("PGM", {".zip"}), "psikyo": ("PSIKYO", {".zip"})}


def fresh_export(sources, out, font, license_file, aliases=None, theme=None, rom_root=None):
    """Validate in staging; publish a new directory without modifying input files or SD."""
    out = out.absolute()
    if out.exists() or out.is_symlink():
        raise FileExistsError(f"Output already exists; choose a new folder: {out}")
    if not sources or any(system not in PLATFORMS for system, _ in sources):
        raise ValueError("Select at least one supported platform gamelist.")
    if rom_root is not None and not rom_root.is_dir():
        raise ValueError("The ROM root must be the existing roms directory, not the card root.")
    if not font.is_file() or not license_file.is_file():
        raise ValueError("The source font and its OFL license are required.")
    if theme is not None:
        if theme.stat().st_size not in (28, 28+BACKDROP[0]*BACKDROP[1]*4):
            raise ValueError("Invalid Wii theme; choose a .ewt file from the Theme Adapter.")
        asset = theme.read_bytes()
        if asset[:4] != b"EWT1":
            raise ValueError("Invalid Wii theme signature.")
    details, covers = {}, {}
    rows = compile_catalog(sources, read_overrides(aliases), covers, details)
    if not rows:
        raise ValueError("No games were found in the selected lists.")
    seen = set()
    warnings = []
    formats = {label: extensions for label,extensions in PLATFORMS.values()}
    for row in rows:
        path = row[7]
        key = path.casefold()
        if key in seen:
            raise ValueError(f"Paths conflict on the SD card: {path}")
        if any(part.rstrip(" .") != part or any(c in part for c in '<>"|?*') for part in path.split("/")):
            raise ValueError(f"Path cannot be written to a FAT SD card: {path}")
        seen.add(key)
        if Path(path).suffix.lower() not in formats[row[0]]:
            warnings.append(("unsupported_rom_format",path))
        elif rom_root is not None and not (rom_root/path).is_file():
            warnings.append(("rom_not_found",path))

    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".ew-export-") as temp:
        stage = Path(temp)/"export"
        app = stage/APP
        catalog = app/"catalog.tsv"
        write_catalog(catalog, rows)
        for path, data in details.items():
            write_asset(app/"details"/(path+".ewd"),data)
        (app/"details").mkdir(exist_ok=True)
        (app/"covers").mkdir(exist_ok=True)
        converted = 0
        for path, cover in covers.items():
            try:
                data = cover_texture(cover)
            except (OSError, ValueError, Image.DecompressionBombError):
                warnings.append(("cover_unreadable",path))
                continue
            write_asset(app/"covers"/(path+".gx"),data)
            converted += 1
        make_font(font,catalog,app/"font.ttf",app/"details",scan_rom_root=rom_root)
        shutil.copyfile(license_file,app/"FONT-OFL.txt")
        if theme is not None:
            write_asset(app/"theme.ewt",asset)
        missing = sum(code=="rom_not_found" for code,_ in warnings)
        report = {"games":len(rows), "covers":converted, "details":len(details),
                  "rom_check":rom_root is not None, "roms_missing":missing, "warnings":warnings}
        (stage/"Export-Report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        # Reserve a new name (never replace an existing directory, even if empty).
        out.mkdir()
        try:
            for item in stage.iterdir():
                item.rename(out/item.name)
        except OSError as error:
            raise OSError(f"Couldn't finish copying to the new folder {out}: {error}") from error
    return report


def gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    root = tk.Tk()
    root.title("Emulation Wii - \u6e38\u620f\u5e93\u5bfc\u51fa")
    box = ttk.Frame(root,padding=18)
    box.pack(fill="both",expand=True)
    box.columnconfigure(1,weight=1)
    ttk.Label(box,text="EmulationStation / ES-DE  \u2192  Wii",font=("Segoe UI",16,"bold")).grid(
        row=0,column=0,columnspan=3,sticky="w",pady=(0,13))
    keys = (*PLATFORMS,"aliases","theme","rom_root","out")
    names = ("FC gamelist.xml","SFC gamelist.xml","GBA gamelist.xml","PGM gamelist.xml","PSIKYO gamelist.xml","\u522b\u540d TSV (\u53ef\u9009)",
             "Wii \u4e3b\u9898 (\u53ef\u9009)","ROMs \u6839\u76ee\u5f55 (\u53ef\u9009)","\u65b0\u5bfc\u51fa\u76ee\u5f55")
    values = {key:tk.StringVar() for key in keys}

    def pick(key):
        if key == "out":
            value = filedialog.asksaveasfilename(title="\u6307\u5b9a\u5c1a\u4e0d\u5b58\u5728\u7684\u65b0\u76ee\u5f55",initialfile="Emulation-Wii-Export")
        elif key == "rom_root":
            value = filedialog.askdirectory()
        else:
            suffix={"aliases":"*.tsv","theme":"*.ewt"}.get(key,"*.xml")
            value = filedialog.askopenfilename(filetypes=[(suffix,suffix)])
        if value: values[key].set(value)

    for row,(key,name) in enumerate(zip(keys,names),1):
        ttk.Label(box,text=name).grid(row=row,column=0,sticky="w",pady=4)
        ttk.Entry(box,textvariable=values[key],width=48).grid(row=row,column=1,sticky="ew",padx=8)
        ttk.Button(box,text="\u9009\u62e9",command=lambda k=key:pick(k)).grid(row=row,column=2)

    status = tk.StringVar(value="\u53ea\u5199\u5165\u65b0\u5bfc\u51fa\u76ee\u5f55\uff1b\u4e0d\u4fee\u6539\u6e90\u6e38\u620f\u5e93\u6216 SD \u5361\u3002")
    ttk.Label(box,textvariable=status).grid(row=len(keys)+1,column=0,columnspan=3,sticky="w",pady=(13,4))
    result = queue.Queue()

    def finish():
        try:
            report,error = result.get_nowait()
        except queue.Empty:
            root.after(100,finish)
            return
        button.state(["!disabled"])
        if error is not None:
            status.set("\u5bfc\u51fa\u5931\u8d25\uff0c\u8bf7\u68c0\u67e5\u63d0\u793a\u3002")
            messagebox.showerror("\u5bfc\u51fa\u5931\u8d25",str(error))
            return
        status.set(f"\u5df2\u5bfc\u51fa {report['games']} \u6b3e\uff0c{report['covers']} \u5f20\u5c01\u9762\uff0c{report['details']} \u6761\u8be6\u60c5\u3002")
        messagebox.showinfo("\u5bfc\u51fa\u5b8c\u6210",status.get()+"\n"+ "\u95ee\u9898\u6e05\u5355\u89c1 Export-Report.json\u3002")

    def start():
        paths = {k:Path(v.get().strip()) for k,v in values.items() if v.get().strip()}
        if "out" not in paths or not any(k in paths for k in PLATFORMS):
            messagebox.showerror("\u7f3a\u5c11\u8f93\u5165","\u8bf7\u9009\u4e00\u4e2a\u6216\u591a\u4e2a gamelist.xml\uff0c\u4ee5\u53ca\u65b0\u5bfc\u51fa\u76ee\u5f55\u3002")
            return
        button.state(["disabled"])
        status.set("\u6b63\u5728\u8f6c\u6362\u6e38\u620f\u5e93\u2026")
        def worker():
            try:
                answer=fresh_export([(k,paths[k]) for k in PLATFORMS if k in paths],paths["out"],
                    ROOT/"export-assets/LXGWWenKai-Regular.ttf",ROOT/"export-assets/OFL.txt",
                    paths.get("aliases"),paths.get("theme"),paths.get("rom_root"))
            except Exception as error:
                result.put((None,error))
            else:
                result.put((answer,None))
        threading.Thread(target=worker,daemon=True).start()
        root.after(100,finish)

    button = ttk.Button(box,text="\u4e00\u952e\u5bfc\u51fa",command=start)
    button.grid(row=len(keys)+2,column=2,sticky="e")
    return root


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--list",action="append",metavar="SYSTEM=GAMELIST.XML")
    p.add_argument("--out",type=Path)
    p.add_argument("--font",type=Path,default=ROOT/"export-assets/LXGWWenKai-Regular.ttf")
    p.add_argument("--font-license",type=Path,default=ROOT/"export-assets/OFL.txt")
    p.add_argument("--aliases",type=Path)
    p.add_argument("--theme",type=Path)
    p.add_argument("--rom-root",type=Path)
    p.add_argument("--smoke-ui",type=Path,help=argparse.SUPPRESS)
    a=p.parse_args()
    if a.smoke_ui:
        root=gui()
        root.withdraw()
        root.update_idletasks()
        a.smoke_ui.write_text(root.title(),encoding="utf-8")
        root.destroy()
    elif not sys.argv[1:]:
        gui().mainloop()
    else:
        if not a.list or not a.out:
            p.error("--list and --out are required")
        sources=[]
        for item in a.list:
            system,sep,path=item.partition("=")
            if not system or not path or not sep:
                p.error("--list must be SYSTEM=GAMELIST.XML")
            sources.append((system,Path(path)))
        fresh_export(sources,a.out,a.font,a.font_license,a.aliases,a.theme,a.rom_root)


if __name__ == "__main__":
    main()
