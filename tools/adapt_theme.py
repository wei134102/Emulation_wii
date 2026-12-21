#!/usr/bin/env python3
"""Convert a subset of EmulationStation theme styling to one offline Wii asset."""
from __future__ import annotations
import argparse
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from PIL import Image, ImageOps
from texture import BACKDROP, gx_rgba8, load_bitmap, write_asset

DEFAULTS = ("111B29", "233449", "295665", "7EE4CB", "F5FAFF", "B9CDD9")
VIEWS = {"gamelist": 4, "detailed": 3, "basic": 2, "system": 1}


def adapt(entry, root):
    root = root.resolve()
    variables, options, warnings, seen = {}, {}, set(), set()

    def resolve(value):
        for _ in range(8):
            new = re.sub(r"\$\{([^}]+)\}", lambda m: variables.get(m[1], m[0]), value)
            if new == value:
                break
            value = new
        return value

    def local(folder, value):
        path = (folder / value).resolve()
        if not path.is_relative_to(root) or ":" in value or value.startswith(('/', '\\')):
            raise ValueError("忽略主题目录之外的文件")
        return path

    def save(key, rank, value, folder, tiled=False):
        if value and rank >= options.get(key, (-1, "", folder))[0]:
            options[key] = (rank, value.strip(), folder, tiled)

    def visit(file, depth=0):
        if file in seen:
            return
        if depth > 10 or len(seen) >= 64 or file.stat().st_size > 2_000_000:
            raise ValueError("主题 XML 超出适配上限")
        seen.add(file)
        doc = ET.parse(file).getroot()
        if doc.tag != "theme":
            raise ValueError("不是 EmulationStation theme XML")
        for node in doc:
            if node.tag == "variables":
                variables.update({var.tag: (var.text or "").strip() for var in node})
            elif node.tag == "include":
                value = resolve((node.text or "").strip())
                if not value or node.attrib or "${" in value:
                    warnings.add("部分条件或动态 include 未展开")
                    continue
                try:
                    visit(local(file.parent, value), depth + 1)
                except (OSError, ValueError, ET.ParseError):
                    warnings.add(f"未读取 include：{Path(value).name}")
            elif node.tag == "view":
                rank = max((VIEWS.get(name, 0) for name in re.split(r"[ ,]+", node.get("name", ""))), default=0)
                if not rank:
                    continue
                for el in node:
                    name = el.get("name", "").lower()
                    is_bg = any(v in name for v in ("background", "backdrop", "wallpaper")) or name == "bg"
                    if el.tag == "image" and is_bg:
                        tiled = resolve(el.findtext("tile", "").strip()).lower() in ("true", "1")
                        save("image", rank, el.findtext("path"), file.parent, tiled)
                        save("bg", rank, el.findtext("color"), file.parent)
                    elif el.tag in ("rectangle", "text") and is_bg:
                        save("bg", rank, el.findtext("color"), file.parent)
                        save("bg", rank, el.findtext("backgroundColor"), file.parent)
                    elif el.tag == "image":
                        path = resolve(el.findtext("path", "").strip())
                        if path:
                            try:
                                resource = local(file.parent, path)
                                status = "not rendered" if resource.is_file() else "missing"
                                warnings.add(f"{name or 'image'}: {resource.relative_to(root).as_posix()} ({status})")
                            except ValueError:
                                warnings.add(f"{name or 'image'}: resource outside theme root")
                    elif el.tag in ("textlist", "carousel", "grid"):
                        save("accent", rank, el.findtext("selectorColor") or el.findtext("selectorColorStart"), file.parent)
                        save("text", rank, el.findtext("selectedColor") or el.findtext("selectedItemColor"), file.parent)
                        save("muted", rank, el.findtext("primaryColor") or el.findtext("textColor"), file.parent)
            elif node.tag in ("variant", "colorScheme", "aspectRatio", "language", "fontSize"):
                warnings.add("条件样式未展开，使用基础视图")

    if not entry.resolve().is_relative_to(root):
        raise ValueError("请将主题目录选为 XML 所在目录或上级目录")
    visit(entry.resolve())

    def rgb(hexcode):
        return tuple(bytes.fromhex(hexcode[:6]))

    def color(key):
        item = options.get(key)
        if not item:
            return None
        value = resolve(item[1]).lstrip("#")
        if not re.fullmatch(r"[0-9a-fA-F]{6}([0-9a-fA-F]{2})?", value):
            warnings.add(f"无法解析部分配色（{key}）")
            return None
        return rgb(value)

    def blend(a, b, portion):
        return tuple(round(x * (1 - portion) + y * portion) for x, y in zip(a, b))

    base, panel, focus, edge, light, muted = [rgb(hexcode) for hexcode in DEFAULTS]
    source_bg, source_focus, source_text, source_muted = map(color, ("bg", "accent", "text", "muted"))
    if source_bg:
        base = blend((9, 13, 20), source_bg, .27)
        panel = blend(base, (91, 104, 122), .26)
    if source_focus:
        focus = blend((18, 22, 28), source_focus, .38)
        edge = blend(source_focus, (226, 242, 251), .60)
    if source_text:
        light = blend(source_text, (255, 255, 255), .8)
    if source_muted:
        muted = blend(source_muted, (224, 235, 247), .82)

    image = b""
    if "image" in options:
        _, value, folder, tiled = options["image"]
        try:
            art = load_bitmap(local(folder, resolve(value)))
            if tiled:
                canvas = Image.new("RGBA", BACKDROP)
                for y in range(0, BACKDROP[1], art.height):
                    for x in range(0, BACKDROP[0], art.width):
                        canvas.paste(art, (x, y))
                art = canvas
            else:
                art = ImageOps.fit(art, BACKDROP, Image.Resampling.LANCZOS)
            flat = Image.new("RGBA", BACKDROP, (*base, 255))
            flat.alpha_composite(art)
            image = gx_rgba8(Image.blend(Image.new("RGBA", BACKDROP, (*base, 255)), flat, .32))
        except (OSError, ValueError, Image.DecompressionBombError):
            warnings.add("背景位图不可用（需本地 PNG / JPG / WebP / BMP）")
    if not image and not any((source_bg, source_focus, source_text, source_muted)):
        raise ValueError("这个主题没有找到可适配的基础配色或位图背景。")
    colors = b"".join(bytes((*c, 255)) for c in (base, panel, focus, edge, light, muted))
    return b"EWT1" + colors + image, bool(image), sorted(warnings)


def save_preview(data, path):
    """Decode the exported texture so the preview reflects the Wii payload."""
    if len(data) == 28:
        preview = Image.new("RGBA", BACKDROP, tuple(data[4:8]))
    elif len(data) == 28 + BACKDROP[0] * BACKDROP[1] * 4:
        preview = Image.new("RGBA", BACKDROP)
        pixels = preview.load()
        offset = 28
        for y in range(0, BACKDROP[1], 4):
            for x in range(0, BACKDROP[0], 4):
                for i in range(16):
                    ar = offset + i * 2
                    pixels[x + i % 4, y + i // 4] = (data[ar + 1], data[ar + 32], data[ar + 33], data[ar])
                offset += 64
    else:
        raise ValueError("invalid theme preview payload")
    path.parent.mkdir(parents=True, exist_ok=True)
    preview.save(path, format="PNG")


def export(entry, root, output):
    data, backdrop, warnings = adapt(entry, root)
    target = output / "apps/emulation_wii/theme.ewt"
    write_asset(target, data)
    return target, backdrop, warnings


def gui():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox

    win = tk.Tk()
    win.title("Emulation Wii · 主题适配器")
    rootdir, entry, output = (tk.StringVar() for _ in range(3))
    box = ttk.Frame(win, padding=22)
    box.pack(fill="both", expand=True)
    box.columnconfigure(1, weight=1)
    ttk.Label(box, text="EmulationStation → Wii", font=("Segoe UI", 18, "bold")).grid(row=0, columnspan=3, sticky="w")
    ttk.Label(box, text="保留配色与静态位图，使用 Wii 的列表、封面与开源中文字库。").grid(row=1, columnspan=3, sticky="w", pady=(2, 14))

    def pick(var, xml):
        value = filedialog.askopenfilename(filetypes=[("主题 XML", "*.xml")]) if xml else filedialog.askdirectory()
        if value:
            var.set(value)
            if var is rootdir and not entry.get() and (Path(value) / "theme.xml").is_file():
                entry.set(str(Path(value) / "theme.xml"))

    for n, (label, var, xml) in enumerate((("主题 XML", entry, True), ("主题根目录", rootdir, False),
                                           ("导出目录 / SD 根目录", output, False)), start=2):
        ttk.Label(box, text=label).grid(row=n, column=0, sticky="w", pady=6)
        ttk.Entry(box, width=48, textvariable=var).grid(row=n, column=1, sticky="ew", padx=8)
        ttk.Button(box, text="浏览…", command=lambda v=var, x=xml: pick(v, x)).grid(row=n, column=2)

    def convert():
        if not all(x.get().strip() for x in (entry, rootdir, output)):
            messagebox.showwarning("尚未选全", "请选择主题 XML、主题根目录和导出目录。")
            return
        dest = Path(output.get())
        if (dest / "apps/emulation_wii/theme.ewt").exists() and not messagebox.askyesno("替换主题", "该目录已有 Wii 主题。替换吗？"):
            return
        try:
            path, has_bg, warnings = export(Path(entry.get()), Path(rootdir.get()), dest)
        except (OSError, ValueError, ET.ParseError) as error:
            messagebox.showerror("未导出", str(error))
            return
        msg = "已导出配色" + ("及静态背景" if has_bg else "（没有静态背景）")
        messagebox.showinfo(msg, str(path) + ("\n\n" + "\n".join(warnings) if warnings else ""))

    ttk.Button(box, text="一键导出 Wii 主题", command=convert).grid(row=5, columnspan=3, sticky="e", pady=(15, 0))
    win.mainloop()


if __name__ == "__main__":
    import sys
    if len(sys.argv) == 1:
        gui()
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("theme", type=Path)
        parser.add_argument("--root", type=Path)
        parser.add_argument("--out", type=Path, required=True)
        parser.add_argument("--system", help="system directory within the theme pack (e.g. nes)")
        parser.add_argument("--preview", type=Path, help="write a PNG of the Wii background (not an in-game screenshot)")
        args = parser.parse_args()
        root = args.root or (args.theme if args.theme.is_dir() else args.theme.parent)
        if args.system and (not args.theme.is_dir() or not re.fullmatch(r"[A-Za-z0-9_-]+", args.system)):
            parser.error("--system requires a theme directory and a single system folder name")
        entry = (args.theme / args.system / "theme.xml" if args.system else args.theme / "theme.xml") if args.theme.is_dir() else args.theme
        try:
            path, bg, notes = export(entry, root, args.out)
            if args.preview:
                save_preview(path.read_bytes(), args.preview)
        except (OSError, ValueError, ET.ParseError) as e:
            parser.error(str(e))
        print(path, "| background:", bg)
        for note in notes:
            print(note)
