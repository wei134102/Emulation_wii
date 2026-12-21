"""Add the 17 relinked group folders to the local SD copy without replacing anything."""
from pathlib import Path
import csv, hashlib, shutil

p=Path(__file__).resolve().parents[1]
ready=p/"SD READY"
front=ready/"apps/emulation_wii"
target=front/"cores"
build=p/"build/sd-layout/mame-groups"
manifest=build/"mame-groups.tsv"
base="sd:/apps/emulation_wii/cores/"
rows=list(csv.DictReader(manifest.open(encoding="utf-8"),delimiter="\t"))
assert len(rows)==17
assert target.resolve()==target and (front/"frontend.dol").is_file()
assert (target/"mame_m92/boot.dol").is_file()
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
before={d.name:sha(d/"boot.dol") for d in target.iterdir() if (d/"boot.dol").is_file()}
destinations=[]
for row in rows:
    name=Path(row["dol"]).parent.name
    src=build/"cores"/name
    dest=target/name
    assert row["dol"]==base+name+"/boot.dol" and name.startswith("mame_core")
    assert not dest.exists(),dest
    assert sha(src/"boot.dol")==row["sha256"]
    assert len((src/"drivers.txt").read_text().splitlines())==int(row["drivers"])
    assert row["rom_folder"].startswith("sd:/roms/mame2003plus/Core")
    destinations.append((row,src,dest))
assert len({d for _,_,d in destinations})==17
assert not (front/manifest.name).exists()
for row,src,dest in destinations:
    shutil.copytree(src,dest)
    assert sha(dest/"boot.dol")==row["sha256"],dest
    folder=ready/row["rom_folder"].removeprefix("sd:/")
    assert folder.resolve()==folder and folder.is_relative_to(ready/"roms")
    folder.mkdir(parents=True,exist_ok=True)
shutil.copyfile(manifest,front/manifest.name)
assert all(sha(target/k/"boot.dol")==v for k,v in before.items())
print(f"{len(destinations)} relocated MAME groups copied and SHA-256 verified. Existing {len(before)} core binaries unchanged.")

