"""Install a fully checked unified arcade update into SD READY and the known F card."""
from pathlib import Path
import argparse, csv, hashlib, json, os, re, shutil, subprocess, time

ap=argparse.ArgumentParser()
ap.add_argument("--cps3",type=Path,required=True)
ap.add_argument("--token-pgm-psikyo",action="store_true")
ap.add_argument("--serial")
ap.add_argument("--validate-only",action="store_true")
a=ap.parse_args()
root=Path(__file__).resolve().parents[1]
ready=root/"SD READY"
build=root/"build/arcade-unified"
meta=root/"build/arcade-unified-data"
returns=root/"build/sd-layout/arcade-return"
relfront=Path("apps/emulation_wii")
frontdist=root/"dist/arcade-unified"/relfront
mame_stage=returns/"mame-groups"
source=Path("H:/ROMS/FBA/CPS3")
fba_vm=Path("H:/wiiflow/plugins/Arcade/FBA_VM/dols/fbalpha2012_cps3_libretro_wii.dol")
fba_cache=Path("H:/retroarch/system/cache")
fba_cfg=build/"fba-cps3.cfg"
fba_cfg.write_text('menu_driver = "rgui"\nrgui_browser_directory = "sd:/roms/cps/cps3"\nsystem_directory = "sd:/retroarch/system"\nsavefile_directory = "sd:/apps/emulation_wii/cores/fba_cps3/saves"\nsavestate_directory = "sd:/apps/emulation_wii/cores/fba_cps3/states"\nconfig_save_on_exit = "false"\n',encoding="ascii")
must=("frontend.dol","catalog.tsv","font.ttf","mame-groups.tsv")
def digest(p):
 with p.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()

manifest=next(p for p in (mame_stage/"mame-groups.tsv",mame_stage/"verified.tsv") if p.is_file())
rows=list(csv.DictReader(manifest.open(encoding="utf-8-sig"),delimiter="\t"))
assert len(rows)==17
supplied={relfront/"frontend.dol":frontdist/"frontend.dol",
          relfront/"catalog.tsv":meta/"catalog.tsv",
          relfront/"font.ttf":meta/"font.ttf",
          relfront/"FONT-OFL.txt":meta/"FONT-OFL.txt",
          relfront/"arcade-title-audit.tsv":meta/"title-audit.tsv",
          relfront/"ARCADE-TEST-zh.md":root/"docs"/"ARCADE-TEST-zh.md",
          relfront/"mame-groups.tsv":manifest}
for row in rows:
 name=Path(row["dol"]).parent.name
 assert re.fullmatch(r"mame_core[a-z0-9_]+",name)
 binary=mame_stage/"cores"/name/"boot.dol"
 assert digest(binary)==row["sha256"].lower()
 supplied[relfront/"cores"/name/"boot.dol"]=binary
for name in ("fbneo_cps12","fbneo_neogeo"):
 supplied[relfront/"cores"/name/"boot.dol"]=returns/"cores"/name/"boot.dol"
if a.token_pgm_psikyo:
 for name in ("fbneo_pgm","fbneo_psikyo"):
  supplied[relfront/"cores"/name/"boot.dol"]=returns/"extra"/(name+".dol")
for p in a.cps3.rglob("*"):
 if p.is_file():
  supplied[relfront/"cores/fbneo_cps3"/p.relative_to(a.cps3)]=p
assert digest(fba_vm)=="dc3b93aab5236c8711b483a7789766c9586939b7179812db2a85000609ad5adf"
supplied[relfront/"cores/fba_cps3/boot.dol"]=fba_vm
supplied[relfront/"cores/fba_cps3/retroarch.cfg"]=fba_cfg
supplied[Path("retroarch/retrocps3.cfg")]=fba_cfg
for p in fba_cache.iterdir():
 if p.is_file() and re.fullmatch(r"Rom(?:Game_D|Game|User)_(?:redearth|sfiii2|sfiii3)",p.name):
  supplied[Path("retroarch/system/cache")/p.name]=p
for p in source.glob("*.zip"):
 supplied[Path("roms/cps/cps3")/p.name]=p
assert any(p.suffix==".zip" for p in supplied)
for p,s in supplied.items():
 assert s.is_file() and not s.is_symlink(),s
 if p.name=="boot.dol":
  assert (0x100<s.stat().st_size<=(12<<20)),s
  token=s.read_bytes()
  if p.parent.name!="fba_cps3":
   assert b"EWRETURN=" in token and ("sd:/"+p.parent.as_posix()+"\0").encode() in token,s
 else:
  assert s.stat().st_size<(1<<32),s
assert all(relfront/k in supplied for k in must)

def verify_card():
 cmd='(Get-CimInstance Win32_LogicalDisk -Filter "DeviceID=\'F:\'") | Select-Object DriveType,FileSystem,VolumeSerialNumber,FreeSpace | ConvertTo-Json -Compress'
 txt=subprocess.run(["powershell.exe","-NoProfile","-Command",cmd],capture_output=True,text=True,check=True).stdout
 d=json.loads(txt)
 if d["DriveType"]!=2 or d["FileSystem"]!="FAT32" or d["VolumeSerialNumber"].upper()!=a.serial.upper():
  raise ValueError("F: is not the confirmed FAT32 SD card")
 return int(d["FreeSpace"])
if a.serial and verify_card()<sum(x.stat().st_size for x in supplied.values()):
 raise ValueError("Not enough space on F:")
if a.validate_only:
 print(len(supplied),"package files checked; no destination writes.")
 raise SystemExit(0)
stamp=time.strftime("%Y%m%d-%H%M%S")
report=build/("deployment-"+stamp+".tsv")
with report.open("w",encoding="utf-8",newline="") as f:
 w=csv.writer(f,delimiter="\t")
 w.writerow(("destination","path","bytes","sha256"))
 for label,destination in [("SD READY",ready)]+([("F",Path("F:/"))] if a.serial else []):
  if label=="F": verify_card()
  base=destination.resolve(strict=True)
  side=build/("rollback-"+stamp)/label
  prepared=[]
  for rel,src in supplied.items():
   dest=base/rel
   assert dest.resolve().is_relative_to(base),dest
   if (rel.suffix==".zip" or rel.parts[:3]==("retroarch","system","cache")) and dest.exists():
    assert digest(dest)==digest(src),f"Existing ROM differs; untouched: {dest}"
   if dest.exists() and digest(dest)==digest(src):
    w.writerow((label,rel.as_posix(),src.stat().st_size,digest(src)))
    continue
   dest.parent.mkdir(parents=True,exist_ok=True)
   tmp=dest.with_name(dest.name+".ewpart")
   with src.open("rb") as s,tmp.open("xb") as out: shutil.copyfileobj(s,out,2*1024**2)
   assert digest(tmp)==digest(src),dest
   if dest.exists():
    keep=side/rel
    keep.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(dest,keep)
    assert digest(dest)==digest(keep),dest
   prepared.append((tmp,dest,rel,src))
  if label=="F": verify_card()
  # Write core and data before replacing the front-end executable.
  for tmp,dest,rel,src in sorted(prepared,key=lambda x:x[2].name=="frontend.dol"):
   os.replace(tmp,dest)
   assert digest(dest)==digest(src),dest
   w.writerow((label,rel.as_posix(),src.stat().st_size,digest(src)))
  print(label,len(supplied),"files verified, changed",len(prepared),flush=True)
print(report)

