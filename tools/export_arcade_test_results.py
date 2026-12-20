"""Export portable arcade evidence to the frontend data directory. SD is read-only."""
import argparse
from collections import Counter
import csv
import hashlib
from pathlib import Path, PurePosixPath
import json
import re

ROOT = Path(__file__).resolve().parents[1]
FAMILIES = ("pgm", "psikyo")
LIBRARIES = {"pgm": "FBNEO PGM - Wii Test", "psikyo": "Psikyo - Wii Test"}
APPS = {"pgm": "ew_fbneo_pgm_multi_batch", "psikyo": "ew_fbneo_psikyo"}
CORE = {
    "pgm": "10327faacbdd426c141c280329c29ccf731783b1017187de9fc579386e17a639",
    "psikyo": "00c6aa98b2515633d0879dab5bc4012994f647af24151bb88dcbc31b02ce110d",
}
CARD_FOLDER = {"pgm": "pgm", "pgm_batch_test": "pgm", "psikyo": "psikyo"}
MARK = {"1": "playable", "2": "pending", "3": "problem"}
STATES = {"ROM_WII_OK": "playable", "ROM_ISSUE": "problem", "ROM_UNVERIFIED": "pending"}


def tsv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def output(path, columns, rows):
    stage = path.with_suffix(".tmp")
    with stage.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(columns.split("\t"))
        writer.writerows(rows)
    stage.replace(path)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def short_name(s):
    s = s.removesuffix(".zip")
    if not re.fullmatch(r"[a-z0-9_]+", s):
        raise ValueError(f"Invalid short name: {s!r}")
    return s


def parse_marks(raw):
    text = raw.decode("utf-8")
    lines = text.split("\n")
    if lines[0] != "EWARCADE1" or lines[-1] or len(lines) > 2050:
        raise ValueError("Invalid EWARCADE1 file")
    result = {}
    for line in lines[1:-1]:
        value, sep, rel = line.partition("\t")
        if value not in MARK or not sep or len(rel.encode()) >= 512 or rel in result:
            raise ValueError("Invalid or duplicate SD mark")
        parts = rel.split("/")
        if (len(parts) < 2 or parts[0] not in CARD_FOLDER or not rel.endswith(".zip")
            or any(not p or p.startswith(".") for p in parts)
            or any(ord(c) < 32 or ord(c) == 127 or c in "\\:" for c in rel)):
            raise ValueError(f"Invalid arcade SD path: {rel!r}")
        result[rel] = MARK[value]
    return result


def read_marks(card):
    app = card / "apps/emulation_wii_channel_test"
    for filename in ("arcade-status.tsv", "arcade-status.bak"):
        try:
            return filename, parse_marks((app / filename).read_bytes())
        except (OSError, ValueError):
            continue
    raise ValueError("No valid SD mark file; do not replace the previous repository snapshot")


def resolve_status(base, matching_states):
    states = set(matching_states)
    if len(states) == 1:
        return next(iter(states)), "sd_manual_exact_match"
    if states:
        return base, "manual_conflict_check_paths"
    return base, "baseline"


def archive_manifest(library, family):
    manifest = tsv(library / "01_Wii_Verified/Dolphin_Only/Dolphin-verified.tsv")
    out = {}
    for row in manifest:
        key = (short_name(row["ROM"]), row["ROM SHA256"].lower(),
               row["Exact DOL SHA256" if family == "pgm" else "Core SHA256"].lower())
        screenshot = re.split(r"[\\/]", row["Screenshot" if family == "pgm" else "Visual proof"])[-1]
        if not re.fullmatch(r"[a-z0-9_]+-t[0-9]+\.png", screenshot):
            raise ValueError(f"Unexpected proof filename: {screenshot!r}")
        out[key] = screenshot
    return out


def export(arcade, libraries, card):
    marker = card / "Emulation-Wii-Arcade-Test.txt"
    if not marker.is_file():
        raise ValueError("Not the marked Wii test SD")
    filename, marks = read_marks(card)
    hashes = {f: sha(card / "apps" / app / "boot.dol") for f, app in APPS.items()}
    manuals = []
    for rel, value in sorted(marks.items()):
        path = card / "roms" / rel
        if not path.resolve().is_relative_to((card / "roms").resolve()):
            raise ValueError("ROM path escapes card ROM directory")
        family = CARD_FOLDER[rel.split("/")[0]]
        manuals.append((family, short_name(PurePosixPath(rel).name), rel, value,
                        sha(path) if path.is_file() else "", hashes[family], filename))

    diag = arcade / "diagnostics"
    probe_rows, snapshots, sessions = [], [], []
    for fam in FAMILIES:
        lib = libraries / LIBRARIES[fam]
        archive = archive_manifest(lib, fam)
        root = diag / f"{fam}-candidate-dolphin"
        probe_sources = [root] + ([diag / "pgm-bgcache-probe", diag / "pgm-tileinplace-probe"]
                                  if fam == "pgm" else [root / "first-pass", root / "hold-memory"])
        confirmed_keys = set()
        for folder in probe_sources:
            for path in sorted(folder.glob("*.json")):
                r = json.loads(path.read_text(encoding="utf-8"))
                rom = short_name(r["rom"])
                assets = r.get("assets", {})
                game = assets.get(rom, "")
                core = r["dol_sha256"].lower()
                proof = archive.get((rom, game, core), "") if folder not in [
                    diag / "pgm-bgcache-probe", diag / "pgm-tileinplace-probe", root / "first-pass"] else ""
                frames = {frame[1] for frame in r.get("frames", [])}
                handoff, exact, init, unload, mem = (bool(r.get(key)) for key in
                    ("handoff", "exact_rom", "initialized", "unload", "merror"))
                visual = (proof and proof in frames and (folder / proof).is_file() and
                          core == CORE[fam] and handoff and exact and init and unload and not mem)
                if visual:
                    status = "dolphin_visual_pass"
                    confirmed_keys.add((rom, game, core))
                elif exact and mem and not init:
                    status = "allocation_failure"
                elif init:
                    status = "initialized_unconfirmed"
                else:
                    status = "inconclusive"
                log = folder / (path.stem + "-core.log")
                log_text = log.read_text(encoding="utf-8", errors="replace") if log.is_file() else ""
                failures = sorted(set(re.findall(r"BurnMalloc failed to allocate (\d+) bytes", log_text)), key=int)
                deps = ";".join(f"{short_name(n)}={h}" for n,h in sorted(assets.items()) if n != rom)
                probe_rows.append((fam, rom, folder.relative_to(diag).as_posix(), path.name, game, core,
                                   status, int(handoff), int(exact), int(init), int(unload), len(frames),
                                   proof if visual else "", ",".join(failures), deps))
        if confirmed_keys != set(archive):
            raise ValueError(f"{fam}: archive evidence not matched to probe files: {set(archive)-confirmed_keys}")

        if fam == "pgm":
            entries = [(short_name(r["ROM"]),r["Title"],STATES[r["Frontend status"]],
                        r["Evidence"],r["ROM SHA256"]) for r in tsv(ROOT / "data/pgm-cn-import/pgm-playability.tsv")]
        else:
            titles = dict(csv.reader((ROOT / "data/psikyo-titles-zh.tsv").read_text(encoding="utf-8").splitlines(),delimiter="\t"))
            statuses = dict(re.findall(r'\{ "([a-z0-9_]+)\.zip", .*?, (ROM_\w+), "" \}',
                                       (ROOT / "source/psikyo_verified.h").read_text(encoding="ascii")))
            entries = []
            for r in tsv(lib / "Wii-compatibility.tsv"):
                name = short_name(r["ROM"])
                base = STATES[statuses[name]]
                evidence = {"playable":"physical_wii_pass","problem":"batch_allocation_failure"}.get(base,
                           "dolphin_only_pass" if (name,r["SHA256"].lower(),CORE[fam]) in confirmed_keys else "pending")
                entries.append((name,titles[name],base,evidence,r["SHA256"].lower()))
        for name, title, base, evidence, romsha in sorted(entries):
            matches = [m for m in manuals if m[:2] == (fam,name) and romsha and m[4:6] == (romsha,CORE[fam])]
            combined, origin = resolve_status(base, [m[3] for m in matches])
            snapshots.append((fam,name,title,romsha,base,evidence,combined,origin,";".join(m[2] for m in matches)))

        # Log sessions are observations, not manual verdicts or verified historical ROM hashes.
        sources = [("sd_core", card / "apps" / APPS[fam] / "logs")]
        if fam == "pgm":
            for group in ("pgm-candidate-runtime", "pgm-multi-wii-20261219",
                          "pgm-multi-wii-2point-20261219", "pgm-spriteperf-wii-20261219"):
                sources.append((group, diag / group))
        for source, folder in sources:
            for p in sorted(folder.glob("*.log")):
                log = p.read_text(encoding="utf-8",errors="replace")
                roms = set(re.findall(r"Romset name: ([a-z0-9_]+)\b", log))
                rom = next(iter(roms)) if len(roms) == 1 else ""
                ini = ",".join(re.findall(r"BurnDrvInit returned (-?\d+)", log))
                durations = [3600*int(h)+60*int(m)+int(s) for h,m,s in
                             re.findall(r"Content ran for a total of: (\d+) hours, (\d+) minutes, (\d+) seconds", log)]
                frames = sum(map(int,re.findall(r"\[EW PERF\] frames=(\d+)\b", log)))
                mem = ",".join(sorted(set(re.findall(r"BurnMalloc failed to allocate (\d+) bytes", log)),key=int))
                sessions.append((fam, source, p.name, rom, ini, log.count("Unloading game..."),
                                 sum(durations) if durations else "", frames or "", mem, sha(p)))

    assert len({row[:2] for row in snapshots}) == len(snapshots)
    destination = ROOT / "data/arcade-test-results"
    destination.mkdir(exist_ok=True)
    output(destination/"compatibility.tsv","system\trom\ttitle\trom_sha256\tbaseline_status\tbaseline_evidence\tmerged_status\tstatus_source\tmatched_sd_paths", snapshots)
    output(destination/"sd-manual-results.tsv","system\trom\tsd_relative_path\tmanual_status\trom_sha256\tcore_sha256\tmark_file",manuals)
    output(destination/"dolphin-probes.tsv","system\trom\tprobe_group\tprobe_file\trom_sha256\tcore_sha256\toutcome\thandoff\texact_rom\tinitialized\tunload\tscreenshots\tproof_image\tallocation_failures_bytes\tdependencies",probe_rows)
    output(destination/"wii-log-sessions.tsv","system\tsource\tlog_file\trom\tinit_return_codes\tunloads\truntime_seconds\treported_frames\tallocation_failures_bytes\tlog_sha256",sessions)
    print("compatibility",len(snapshots),"matched manual",sum(s[7]=="sd_manual_exact_match" for s in snapshots))
    print("SD manual",len(manuals),dict(Counter(m[3] for m in manuals)))
    print("Dolphin probes",len(probe_rows),dict(Counter(r[6] for r in probe_rows)))
    print("Wii log sessions",len(sessions),dict(Counter(s[:2] for s in sessions)))


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("arcade", "libraries", "sd"):
        parser.add_argument(arg, type=Path)
    args=parser.parse_args()
    export(args.arcade,args.libraries,args.sd)

