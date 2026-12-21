"""Offline arcade artwork importer for Emulation Wii (folder, ZIP or gamelist.xml)."""
from __future__ import annotations

import argparse
import io
import json
import logging
from logging.handlers import RotatingFileHandler
import os
import re
import stat
import tempfile
import threading
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path, PurePosixPath
from queue import Empty, Queue
from time import perf_counter
from zipfile import BadZipFile, ZipFile

from arcade_cover_download import Cancelled, PACK_BYTES, PACK_NAME, download_pack
from texture import cover_canvas, gx_rgba8

ROOT = Path(__file__).resolve().parents[1]
SNAP_CACHE = ROOT / "build" / "arcade-cover-cache"
SCAN_LOG = ROOT / 'build' / 'arcade-cover-scan.log'
ART_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
ARCADE = {"pgm", "pgm_batch_test", "psikyo", "mame", "mame2003", "mame2003plus", "m92", "cps", "cps1", "cps2", "cps3", "neogeo", "arcade", "fbneo", "fba"}
ARCADE_SYSTEM = {"PGM", "PSIKYO", "MAME", "M92", "CPS", "CPS1", "CPS2", "CPS3", "NEOGEO", "ARCADE", "FBNEO", "FBA"}
MAX_ART = 16 * 1024**2
LABEL = {"matched": "已匹配", "missing": "缺图", "ambiguous": "多个候选", "invalid": "图片不可用", "exported": "已导出"}


def relative(raw: str) -> str:
    raw = raw.strip().replace("\\", "/")
    p = PurePosixPath(raw)
    if not p.parts or p.is_absolute() or len(p.as_posix().encode("utf-8")) > 480:
        raise ValueError("路径不是有效的 ROM 相对路径")
    if any(x == ".." or x.endswith((".", " ")) or re.search(r'[<>:"|?*\x00-\x1f]', x)
           or re.fullmatch(r"(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\..*)?", x, re.I) for x in p.parts):
        raise ValueError("路径含无效或不安全的名称")
    return p.as_posix()


def local_files(root: Path):
    pending = [root]
    while pending:
        with os.scandir(pending.pop()) as entries:
            for entry in entries:
                # On Windows, DirEntry reuses attributes from directory enumeration.
                if entry.is_symlink():
                    continue
                if os.name == "nt" and entry.stat(follow_symlinks=False).st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                    continue
                if entry.is_dir(follow_symlinks=False):
                    pending.append(entry.path)
                elif entry.is_file(follow_symlinks=False):
                    yield Path(entry.path)


def key(path: str) -> str:
    return str(PurePosixPath(path).with_suffix("")).casefold()


@dataclass(frozen=True)
class Match:
    rom: str
    title: str
    state: str
    art: str | Path | None = None


class Artwork:
    def __init__(self, source: Path, progress=None):
        self.source = source.resolve(strict=True)
        self.exact = defaultdict(set)
        self.short = defaultdict(set)
        self.zip = self.source.is_file() and self.source.suffix.casefold() == ".zip"
        self._index(progress)

    def _add(self, ident: str, art: str | Path):
        try:
            k = key(relative(ident))
        except ValueError:
            return
        self.exact[k].add(art)
        self.short[PurePosixPath(k).name].add(art)

    def _index(self, progress):
        if self.source.is_dir():
            for n, f in enumerate(local_files(self.source), 1):
                if progress and n % 500 == 0:
                    progress(f'正在索引图片：已检查 {n} 个文件')
                if f.suffix.casefold() in ART_EXT:
                    self._add(f.relative_to(self.source).as_posix(), f)
        elif self.zip:
            with ZipFile(self.source) as z:
                if len(z.infolist()) > 100_000:
                    raise ValueError("ZIP 包含过多条目，请先分组")
                names = set()
                for n, f in enumerate(z.infolist(), 1):
                    if progress and n % 2000 == 0:
                        progress(f'正在读取 ZIP 图片索引：{n} / {len(z.infolist())}')
                    if f.filename in names:
                        raise ValueError("ZIP 中有同名条目，请选择无冲突的图片包")
                    names.add(f.filename)
                    if (not f.is_dir() and not (f.flag_bits & 1) and 0 < f.file_size <= MAX_ART
                        and not stat.S_ISLNK(f.external_attr >> 16)
                        and PurePosixPath(f.filename).suffix.casefold() in ART_EXT):
                        self._add(f.filename, f.filename)
        elif self.source.suffix.casefold() == ".xml":
            with self.source.open("rb") as f:
                raw = f.read(12 * 1024**2 + 1)
            if len(raw) > 12 * 1024**2 or re.search(rb"<!\s*(DOCTYPE|ENTITY)", raw, re.I):
                raise ValueError("gamelist.xml 太大或使用了不支持的实体")
            games = ET.fromstring(raw.decode("utf-8-sig"))
            if games.tag != "gameList":
                raise ValueError("请选择 EmulationStation 格式的 gameList XML")
            parent = self.source.parent
            for game in games.findall("game"):
                rom = game.findtext("path") or ""
                for tag in ("image", "thumbnail"):
                    try:
                        image = (parent / relative(game.findtext(tag) or "")).resolve(strict=True)
                    except (OSError, ValueError):
                        continue
                    if image.is_relative_to(parent) and image.is_file() and image.suffix.casefold() in ART_EXT:
                        self._add(rom, image)
                        break
        else:
            raise ValueError("图源必须是图片文件夹、ZIP 或 gamelist.xml")

    def match(self, rom, title):
        k = key(rom)
        hits = self.exact.get(k) or self.short.get(PurePosixPath(k).name) or ()
        if len(hits) == 1:
            return Match(rom, title, "matched", next(iter(hits)))
        return Match(rom, title, "ambiguous" if hits else "missing")

    def canvas(self, art, archive=None):
        if self.zip:
            if archive is None:
                with ZipFile(self.source) as z:
                    return self.canvas(art, z)
            with archive.open(art) as f:
                data = f.read(MAX_ART + 1)
        else:
            checked = art.resolve(strict=True)
            root = self.source if self.source.is_dir() else self.source.parent
            if not checked.is_relative_to(root) or not checked.is_file():
                raise ValueError("图片不在所选图源中")
            with checked.open("rb") as f:
                data = f.read(MAX_ART + 1)
        if not data or len(data) > MAX_ART:
            raise ValueError("图片大小超限（16 MiB）")
        return cover_canvas(io.BytesIO(data))


def plan(roms: Path, artwork: Artwork, progress=None):
    roms = roms.resolve(strict=True)
    if not roms.is_dir() or roms.name.casefold() != "roms":
        raise ValueError("请选择整张卡或 SD READY 下的 roms 文件夹")
    catalog = roms.parent / "apps" / "emulation_wii" / "catalog.tsv"
    metadata = {}
    if catalog.is_file():
        with catalog.open(encoding="utf-8-sig") as f:
            if f.readline().strip() == "EMULATION_WII_V1":
                for line in f:
                    cols = line.rstrip("\r\n").split("\t")
                    if len(cols) >= 8:
                        metadata[cols[7].casefold()] = (cols[0].upper(), cols[1])
    results = []
    seen = set()
    for n, file in enumerate(local_files(roms), 1):
        if progress and n % 250 == 0:
            progress(f'正在扫描 ROM：已检查 {n} 个文件')
        if file.suffix.casefold() != ".zip":
            continue
        try:
            rel = relative(file.relative_to(roms).as_posix())
        except ValueError:
            continue
        rom_key = rel.casefold()
        system, title = metadata.get(rom_key, ("", file.stem))
        if (system and system not in ARCADE_SYSTEM) or (not system and rel.split("/")[0].casefold() not in ARCADE):
            continue
        if file.stem.casefold() in {"neogeo", "pgm", "pgm2", "cps3", "skns", "qsound"}:
            continue
        if rom_key in seen:
            raise ValueError("ROM 路径存在大小写冲突，请先处理：" + rel)
        seen.add(rom_key)
        results.append(artwork.match(rel, title))
    return sorted(results, key=lambda row: (row.rom.casefold(), row.rom))


def scan_covers(source: Path, roms: Path, progress=None):
    log = logging.Logger("arcade-cover-scan")
    try:
        SCAN_LOG.parent.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(SCAN_LOG, maxBytes=512 * 1024, backupCount=1, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
        log.addHandler(handler)
    except OSError:
        handler = None

    def status(msg):
        if handler:
            log.info(msg)
        if progress:
            progress(msg)

    try:
        started = perf_counter()
        status("正在索引图源…")
        art = Artwork(source, status)
        indexed = perf_counter()
        status(f"图片索引完成：{len(art.exact)} 个图片键，耗时 {indexed-started:.2f} 秒；正在扫描 ROM…")
        rows = plan(roms, art, status)
        matched = sum(row.state == "matched" for row in rows)
        status(f"ROM 扫描完成：{len(rows)} 个街机 ROM，匹配 {matched} 个，耗时 {perf_counter()-indexed:.2f} 秒")
        return art, rows
    except Exception as e:
        if handler:
            log.info("扫描失败：%s", e)
        raise
    finally:
        if handler:
            handler.close()


def export(rows, artwork, parent: Path):
    from PIL import Image

    parent = parent.resolve()
    if os.name == "nt":
        import ctypes
        root = Path(parent.anchor)
        if ctypes.windll.kernel32.GetDriveTypeW(str(root)) != 3 or (root / "Emulation-Wii-Arcade-Test.txt").exists():
            raise ValueError("请选择电脑固定磁盘上的导出目录，不要选 SD 卡")
    parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=".cover-work-", dir=parent))
    target = parent / ("Wii-Covers-" + datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + work.name.rsplit("-", 1)[-1])
    covers = work / "apps" / "emulation_wii" / "covers"
    report = []
    archive = ZipFile(artwork.source) if artwork.zip else None
    try:
        for row in rows:
            status, error = row.state, ""
            if status == "matched":
                try:
                    data = gx_rgba8(artwork.canvas(row.art, archive))
                except (OSError, ValueError, RuntimeError, BadZipFile, KeyError, Image.DecompressionBombError) as e:
                    status, error = "invalid", str(e)
                else:
                    path = covers / (row.rom + ".gx")
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open("xb") as f:
                        f.write(data)
                    status = "exported"
            report.append(dict(rom=row.rom, title=row.title, status=status, message=LABEL[status],
                               source=str(row.art or ""), error=error))
    finally:
        if archive:
            archive.close()
    (work / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    work.rename(target)
    return target, report



def gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    from PIL import ImageTk

    app = tk.Tk()
    app.title("Emulation Wii · 街机封面工具")
    app.geometry("1010x635")
    app.minsize(800, 535)
    app.columnconfigure(0, weight=1)
    app.rowconfigure(3, weight=1)
    fields = ttk.Frame(app, padding=(16, 14))
    fields.grid(sticky="ew")
    fields.columnconfigure(1, weight=1)
    default = ROOT / "SD READY" / "roms"
    roms = tk.StringVar(value=str(default) if default.is_dir() else "")
    cached = SNAP_CACHE / PACK_NAME
    art = tk.StringVar(value=str(cached) if cached.is_file() else "")
    output = tk.StringVar(value=str(ROOT / "build" / "arcade-covers"))
    hint = tk.StringVar(value="可用本地图片、截图 ZIP、gamelist.xml，或下载官方公开截图包。")

    def choose(var, files=False):
        value = (filedialog.askopenfilename(parent=app, filetypes=[("截图包 / 游戏列表", "*.zip *.xml"), ("所有文件", "*")])
                 if files else filedialog.askdirectory(parent=app))
        if value:
            var.set(value)

    for i, (label, var, first) in enumerate((("ROM 根目录", roms, "选 roms"), ("图源", art, "选图片目录"), ("导出位置", output, "选电脑目录"))):
        ttk.Label(fields, text=label).grid(row=i, column=0, sticky="w", pady=4, padx=(0, 12))
        ttk.Entry(fields, textvariable=var).grid(row=i, column=1, sticky="ew", pady=4)
        ttk.Button(fields, text=first, command=lambda v=var: choose(v)).grid(row=i, column=2, padx=(8, 0))
        if i == 1:
            ttk.Button(fields, text="选 ZIP / XML", command=lambda: choose(art, True)).grid(row=i, column=3, padx=(6, 0))

    actions = ttk.Frame(app, padding=(16, 0, 16, 8))
    actions.grid(sticky="ew")
    status = ttk.Label(app, textvariable=hint, padding=(16, 8, 16, 10), wraplength=940)
    status.grid(row=2, column=0, sticky="ew")
    body = ttk.Frame(app, padding=(16, 0, 16, 16))
    body.grid(row=3, column=0, sticky="nsew")
    body.rowconfigure(0, weight=1)
    body.columnconfigure(0, weight=1)
    table = ttk.Treeview(body, columns=("title", "rom", "status"), show="headings", selectmode="browse")
    for col, title, width in (("title", "游戏", 210), ("rom", "ROM 相对路径", 310), ("status", "状态", 84)):
        table.heading(col, text=title)
        table.column(col, width=width, stretch=col != "status")
    table.tag_configure("matched", foreground="#166534")
    table.tag_configure("missing", foreground="#444444")
    table.tag_configure("ambiguous", foreground="#9a3412")
    table.tag_configure("invalid", foreground="#ad2020")
    table.tag_configure("exported", foreground="#166534")
    bar = ttk.Scrollbar(body, orient="vertical", command=table.yview)
    table.configure(yscrollcommand=bar.set)
    table.grid(row=0, column=0, sticky="nsew")
    bar.grid(row=0, column=1, sticky="ns")
    side = ttk.Frame(body, padding=(12, 0, 0, 0), width=195)
    side.grid(row=0, column=2, sticky="n")
    ttk.Label(side, text="Wii 封面预览").pack(pady=(4, 6))
    preview = ttk.Label(side, text="从列表选一款游戏", anchor="center")
    preview.pack(pady=5)
    detail = ttk.Label(side, wraplength=170, justify="left")
    detail.pack(pady=5)

    rows = []
    library = None
    busy = False
    queue = Queue()

    def show(_event=None):
        selection = table.selection()
        preview.configure(image="", text="从列表选一款游戏")
        preview.image = None
        detail.configure(text="")
        if not selection or busy:
            return
        index = int(selection[0])
        if index >= len(rows):
            return
        row = rows[index]
        detail.configure(text=row.rom)
        if not row.art:
            preview.configure(text=LABEL[row.state])
            return
        try:
            pic = ImageTk.PhotoImage(library.canvas(row.art))
        except Exception:
            preview.configure(text="图片不可读取")
            return
        preview.configure(image=pic, text="")
        preview.image = pic

    table.bind("<<TreeviewSelect>>", show)

    def worker(fn, done, label, cancel=None):
        nonlocal busy
        busy = True
        scan_button.state(["disabled"])
        save_button.state(["disabled"])
        fetch_button.state(["disabled"])
        if cancel is not None:
            cancel_button.configure(command=cancel.set)
            cancel_button.pack(side="left", padx=(0, 8))
        hint.set(label)

        def run():
            try:
                queue.put((True, fn()))
            except Cancelled:
                queue.put(("cancelled", None))
            except Exception as e:
                queue.put((False, str(e)))

        def poll():
            nonlocal busy
            try:
                ok, result = queue.get_nowait()
            except Empty:
                app.after(85, poll)
                return
            if ok == "progress":
                hint.set(result)
                app.after(0, poll)
                return
            busy = False
            cancel_button.pack_forget()
            fetch_button.state(["!disabled"])
            scan_button.state(["!disabled"])
            if any(x.state == "matched" for x in rows):
                save_button.state(["!disabled"])
            if ok == "cancelled":
                hint.set("已取消下载；下次可以从已完成的分段继续。")
            elif ok:
                done(result)
            else:
                hint.set("操作未完成")
                messagebox.showerror("街机封面工具", result, parent=app)

        threading.Thread(target=run, daemon=True).start()
        app.after(85, poll)

    def scan():
        nonlocal library, rows
        if not roms.get().strip() or not art.get().strip():
            messagebox.showinfo("街机封面工具", "先选择 roms 目录和图源。", parent=app)
            return
        rom_path, source = Path(roms.get()), Path(art.get())
        library, rows = None, []
        table.delete(*table.get_children())
        show()

        def work():
            return scan_covers(source, rom_path, lambda msg: queue.put(('progress', msg)))

        def done(result):
            nonlocal library, rows
            library, rows = result
            for i, row in enumerate(rows):
                table.insert("", "end", iid=str(i), values=(row.title, row.rom, LABEL[row.state]), tags=(row.state,))
            a = sum(r.state == "matched" for r in rows)
            b = sum(r.state == "ambiguous" for r in rows)
            hint.set(f"街机 ROM {len(rows)} 个 · 匹配 {a} · 缺图 {len(rows)-a-b} · 多个候选 {b}")
            if a:
                save_button.state(["!disabled"])
                first = str(next(i for i, r in enumerate(rows) if r.state == "matched"))
                table.selection_set(first)
                table.see(first)

        worker(work, done, "正在扫描 ROM 和图源…")

    def fetch():
        cached = SNAP_CACHE / PACK_NAME
        reuse = cached.is_file() and cached.stat().st_size == PACK_BYTES
        info = ("优先使用 E 盘已下载的截图包；损坏时重新下载。" if reuse else
                "完整截图包约 499 MiB，保存到项目 E 盘缓存，取消后可续传。")
        if not messagebox.askyesno("下载街机截图", info + "\n将切换当前图源，不会修改原图或 SD 卡。继续？", parent=app):
            return
        cancel = threading.Event()
        last = -1

        def progress(size, total):
            nonlocal last
            percent = min(100, size * 100 // total)
            if percent != last:
                last = percent
                queue.put(("progress", f"正在下载街机截图：{size / 1024**2:.0f} / {total / 1024**2:.0f} MiB（{percent}%）"))

        def done(local):
            art.set(str(local))
            if roms.get().strip():
                scan()
            else:
                hint.set("截图包已缓存。选择 roms 目录后，点「扫描并预览」。")

        worker(lambda: download_pack(SNAP_CACHE, cancel, progress),
               done, "正在检查截图缓存…" if reuse else "正在连接公开图源…", cancel)

    def save():
        if not output.get().strip():
            messagebox.showinfo("街机封面工具", "先选择导出位置。", parent=app)
            return
        location = Path(output.get())

        def done(result):
            path, report = result
            count = sum(x["status"] == "exported" for x in report)
            bad = sum(x["status"] == "invalid" for x in report)
            for i, r in enumerate(report):
                table.set(str(i), "status", LABEL[r["status"]])
                table.item(str(i), tags=(r["status"],))
            hint.set(f"已导出 {count} 张，损坏或超限 {bad} 张。{path}")
            if messagebox.askyesno("导出完成", f"已导出 {count} 张。SD 卡未改动。\n\n打开导出文件夹？", parent=app):
                os.startfile(path)

        worker(lambda: export(rows, library, location), done, "正在缩放图片并转换 Wii 纹理…")

    scan_button = ttk.Button(actions, text="扫描并预览", command=scan)
    scan_button.pack(side="left")
    save_button = ttk.Button(actions, text="导出 Wii 封面", command=save, state="disabled")
    save_button.pack(side="left", padx=10)
    fetch_button = ttk.Button(actions, text="下载街机截图", command=fetch)
    fetch_button.pack(side="left", padx=(0, 9))
    cancel_button = ttk.Button(actions, text="取消下载")
    ttk.Label(actions, text="只导出图片，不修改游戏资料。").pack(side="left")
    app.protocol("WM_DELETE_WINDOW", lambda: None if busy else app.destroy())
    app.mainloop()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--roms", type=Path)
    p.add_argument("--source", type=Path)
    p.add_argument("--out", type=Path, help="optional output parent; omit for scan only")
    args = p.parse_args()
    if args.roms is None and args.source is None and args.out is None:
        gui()
        return
    if args.roms is None or args.source is None:
        p.error("--roms and --source are required together")
    try:
        artwork, rows = scan_covers(args.source, args.roms)
        if args.out is None:
            print(json.dumps([dict(rom=r.rom, title=r.title, status=r.state, image=str(r.art or "")) for r in rows], ensure_ascii=True))
        else:
            destination, report = export(rows, artwork, args.out)
            print(json.dumps(dict(output=str(destination), exported=sum(x["status"] == "exported" for x in report)), ensure_ascii=True))
    except (OSError, ValueError, BadZipFile, ET.ParseError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
