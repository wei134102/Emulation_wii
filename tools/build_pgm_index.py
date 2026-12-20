"""Generate frontend PGM titles/status from the tested Wii Batch core's local evidence."""
import csv
import hashlib
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile
import zlib

repo, library, dst = map(Path, sys.argv[1:4])
sd = Path(sys.argv[4]) if len(sys.argv)>4 and sys.argv[4]!="-" else None
status_db=Path(sys.argv[5]) if len(sys.argv)>5 else None
expected_core="10327faacbdd426c141c280329c29ccf731783b1017187de9fc579386e17a639"

def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def rows(p,sep):
    with p.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f,delimiter=sep))

assert digest(repo/"release/pgm-multi-batch/apps/ew_fbneo_pgm_multi_batch/boot.dol")==expected_core
core_list=(repo/"FBNeo/src/dep/generated/driverlist.h").read_text(encoding="utf-8")
known=set(re.findall(r'\{\s*"([a-z0-9_]+)",\s*"pgm/d_pgm\.cpp"\}',core_list))
assert 200<=len(known)<=240
known.remove("pgm")
index={Path(r["ROM"]).stem:r for r in rows(library/"Wii-ROM-index.csv",",")}
data={Path(r["rom"]).stem:r for r in rows(Path("data/pgm-cn-import/pgm-title-db.tsv"),"\t")}
inventory={(r["Folder"],r["File"]):r["SHA256"].lower() for r in rows(library/"Verified-copies.csv",",")}
physical={Path(r["ROM"]).stem:r["ROM SHA256"].lower() for r in rows(library/"Batch-runtime-verification.tsv","\t")}
physical["killbld"]=inventory[("01_Wii_Verified","killbld.zip")]
# Physical logs from the original marked test card; do not learn passes from current contents.
physical.update(kov="6454bc0716f762f2aac1e4d1fe6cee494cbada42e9ca10cf17105c8dda2be4fc",
                orlegend="cf2dbe3cc1adf4898191fd44e911c6d5cafdc87d8d5ede83a33fe8fc0eda913b")
# These central-directory fingerprints were measured on the same hash-pinned
# physical test card. Keep them when rebuilding the database without that card.
physical_fingerprints={
    "kov": (23081719, 23081006, 0x5727b31a),
    "orlegend": (19335676, 19334798, 0x4390788b),
}
dolphin={Path(r["ROM"]).stem:r for r in rows(library/"01_Wii_Verified/Dolphin_Only/Dolphin-verified.tsv","\t")
         if r["Exact DOL SHA256"].lower()==expected_core}
folder=repo/"diagnostics/pgm-candidate-dolphin"
diagnostics={}
for record in folder.glob("*.json"):
    r=json.loads(record.read_text(encoding="utf-8"))
    log=folder/(record.stem+"-core.log")
    if (r.get("dol_sha256")==expected_core and r.get("handoff") and r.get("exact_rom")
        and r.get("merror") and not r.get("initialized") and log.is_file()):
        if "BurnMalloc failed to allocate" in log.read_text(encoding="utf-8",errors="replace"):
            diagnostics[record.stem]=r["assets"][record.stem].lower()

special={
 "kov":("\u4e09\u56fd\u6218\u7eaa", ""),
 "orlegend":("\u897f\u6e38\u91ca\u5384\u4f20", ""),
 "killbld":("\u50b2\u5251\u72c2\u5200", ""),
}

def quote(s):
    return '"'+''.join(chr(b) if 32<=b<=126 and b not in (34,92) else f'\\{b:03o}' for b in s.encode())+'"'

def signature(file):
    if file is None: return (0,0,0)
    with ZipFile(file) as z:
        offset=z.start_dir
    total=file.stat().st_size
    if not 0<total-offset<=65536: raise ValueError(file)
    with file.open("rb") as f:
        f.seek(offset)
        crc=zlib.crc32(f.read())
    return total,offset,crc

def pick(name):
    base=name+".zip"
    for box in ("01_Wii_Verified","02_Wii_Candidates"):
        p=library/box/base
        if not p.is_file(): continue
        sha=inventory.get((box,base)) or physical.get(name)
        if sha and digest(p)==sha: return p,sha
    if sd and sd.is_dir():
        p=sd/"roms/pgm"/base
        if p.is_file() and name in ("kov","orlegend"):
            # Only hash-pinned evidence, never infer pass just from the file name.
            from_disk=digest(p)
            if physical.get(name)==from_disk:
                return p,from_disk
    return None,None

def line(name,title,attrs,status,parent=""):
    n,o,c=attrs
    return f'    {{ {quote(name)}, {quote(title)}, {n}L, {o}L, 0x{c:08x}u, {status}, {quote(parent)} }},'

lines=["/* Generated from the pinned PGM subset and local test evidence. */",
       "static const VerifiedZip pgm_verified[] = {"]
positives=[]
errors=[]
report=[]
for name in sorted(known):
    cn=data.get(name,{})
    row=index.get(name,{})
    title,parent=special.get(name,(cn.get("title_cn") or row.get("Title") or name,
                                   cn.get("parent") or row.get("Parent") or ""))
    title=title.encode()[:154].decode("utf-8","ignore")
    file,sha=pick(name)
    attrs=signature(file)
    status="ROM_UNVERIFIED"
    evidence="pending"
    note=""
    if not file and name in physical_fingerprints:
        # The candidate ZIP can differ from the physical copy with the same short name.
        attrs,sha=physical_fingerprints[name],physical[name]
    if sha and physical.get(name)==sha:
        status="ROM_WII_OK"
        evidence="physical_wii_pass"
        positives.append(name)
    elif sha and diagnostics.get(name)==sha:
        status="ROM_ISSUE"
        evidence="batch_allocation_failure"
        note="Exact ROM and Batch core; driver did not initialize in Dolphin"
        errors.append(name)
    elif sha and (proof:=dolphin.get(name)) and proof["ROM SHA256"].lower()==sha:
        evidence="dolphin_only_pass"
        note=proof["Visual check"]
    if parent and not parent.endswith(".zip"): parent+=".zip"
    lines.append(line(name+".zip",title,attrs,status,parent))
    report.append((name+".zip",title,status,evidence,sha or "",note))
lines.append("};")
bios,_=pick("pgm")
assert bios
lines.append("static const VerifiedZip pgm_bios =")
lines.append(line("pgm.zip","BIOS",signature(bios),"ROM_NO_STATUS").rstrip(",")+";")
dst.write_text("\n".join(lines)+"\n",encoding="ascii")
if status_db is not None:
    with status_db.open("w",encoding="utf-8",newline="") as f:
        writer=csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow(("ROM","Title","Frontend status","Evidence","ROM SHA256","Note"))
        writer.writerows(report)
print(len(known),"drivers", "Wii verified",positives, "confirmed failures",errors)
