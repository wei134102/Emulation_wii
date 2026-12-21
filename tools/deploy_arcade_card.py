"""Copy the prepared Emulation Wii SD tree and the user's local arcade ROM packs.
No deletes, overwrites, network transfers or formatting. The operator must supply the
currently verified F: serial; all writes go below that FAT32 volume.
"""
from pathlib import Path
import csv, hashlib, json, os, shutil, subprocess, sys

root=Path(__file__).resolve().parents[1]
pack=root/"SD READY"
drive=Path("F:/")
serial=sys.argv[1].upper()
def target():
 q=subprocess.run(["powershell.exe","-NoProfile","-Command",
   "(Get-CimInstance Win32_LogicalDisk -Filter \"DeviceID='F:'\") | Select-Object DriveType,FileSystem,VolumeSerialNumber,FreeSpace | ConvertTo-Json -Compress"],
   capture_output=True,text=True,check=True)
 d=json.loads(q.stdout)
 if d["DriveType"]!=2 or d["FileSystem"]!="FAT32" or d["VolumeSerialNumber"].upper()!=serial:
  raise SystemExit("F: is no longer the confirmed FAT32 SD card")
 return d
target()
files={}
dirs=set()
def tree(src,dest):
 assert src.is_dir(),src
 for p in src.rglob("*"):
  x=dest/p.relative_to(src)
  if p.is_symlink(): raise SystemExit(f"Refusing link: {p}")
  if p.is_file(): files[x]=p
  elif p.is_dir(): dirs.add(x)
only_arcade="--only-new-arcade" in sys.argv[2:]
if only_arcade:
 for base in ("apps/emulation_wii/cores/fbneo_cps12","apps/emulation_wii/cores/fbneo_neogeo","apps/emulation_wii_arcade_test"):
  tree(pack/base,Path(base))
else:
 tree(pack,Path())
 def zips(src,dest):
  assert src.is_dir(),src
  for p in sorted(src.glob("*.zip")): files[dest/p.name]=p
 source=Path("H:/ROMS/FBA")
 for src,dest in (("CPS1","cps/cps1"),("CPS2","cps/cps2"),("NeoGeo","neogeo")):
  zips(source/src,Path("roms")/dest)
 # MAME prepared user collection: intact group folders retain parents/BIOS.
 mame=Path("H:/ROMS/MAME2003NEW")
 groups={Path(row["rom_folder"]).name for row in csv.DictReader((pack/"apps/emulation_wii/mame-groups.tsv").open(encoding="utf8"),delimiter="\t")}
 for g in sorted(groups):
  zips(mame/g,Path("roms/mame2003plus")/g)
 files[Path("apps/emulation_wii/arcade-rom-audit.tsv")]=root/"build/arcade-rom-audit.tsv"
 extra=root/"build/cps2-complete-local.tsv"
 if extra.is_file():
  for entry in csv.DictReader(extra.open(encoding="utf-8"),delimiter="\t"):
   p=Path(entry["source"]); assert p.suffix.lower()==".zip" and p.is_file()
   files[Path("roms/cps/cps2_current")/p.name]=p

def digest(p):
 with p.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def safe(rel):
 p=drive/rel
 if not p.resolve().is_relative_to(drive): raise SystemExit(f"Path escaped the SD card: {p}")
 return p
def open_report(name):
 return (root/"build"/name).open("w",encoding="utf-8",newline="")
need=sum(f.stat().st_size for p,f in files.items() if not (drive/p).exists())
d=target()
if need+128*1024**2>int(d["FreeSpace"]): raise SystemExit(f"F: insufficient ({need} bytes needed, {d['FreeSpace']} free)")
print(f"Preflight: {len(files)} files, {need} new bytes",flush=True)
for directory in sorted(dirs): safe(directory).mkdir(parents=True,exist_ok=True)
counts={}
with open_report("arcade-F-new-cores.tsv" if only_arcade else "arcade-F-deploy.tsv") as rep:
 w=csv.writer(rep,delimiter="\t")
 w.writerow(("path","status","bytes","sha256"))
 for i,(rel,src) in enumerate(files.items(),1):
  if i%64==1: target()
  dst=safe(rel); size=src.stat().st_size; h=digest(src)
  if dst.exists():
   status="already_same" if dst.is_file() and dst.stat().st_size==size and digest(dst)==h else "skipped_conflict"
  else:
   dst.parent.mkdir(parents=True,exist_ok=True)
   part=dst.with_name(dst.name+".ewpart")
   with src.open("rb") as s,part.open("xb") as out:
    shutil.copyfileobj(s,out,2*1024*1024)
   if part.stat().st_size!=size or digest(part)!=h:
    raise SystemExit(f"Verification failed; partial file preserved: {part}")
   part.rename(dst)
   status="verified_new"
  w.writerow((rel.as_posix(),status,size,h)); rep.flush()
  counts[status]=counts.get(status,0)+1
  if i%100==0: print(f"{i}/{len(files)}",flush=True)
print(counts,flush=True)

