"""Stage the new app directory without touching the input card copy."""
from pathlib import Path
import shutil
import re

root=Path(__file__).resolve().parents[1]
apps=root/"SD READY/apps"
out=root/"build/sd-layout"
stage=out/"stage/emulation_wii"
if stage.exists(): raise SystemExit(f"Staging directory already exists: {stage}")
front="emulation_wii_channel_test"
mapping={"fceugx":"fc","snes9xgx":"sfc","vbagx":"gba",
         "ew_fbneo_pgm_multi_batch":"fbneo_pgm","ew_fbneo_psikyo":"fbneo_psikyo",
         "ew_mame2003plus_m92":"mame_m92"}
paths={f"sd:/apps/{src}/":f"sd:/apps/emulation_wii/cores/{dst}/" for src,dst in mapping.items()}
paths[f"sd:/apps/{front}/"]="sd:/apps/emulation_wii/"
artifacts=root/"dist/sd-layout/apps/emulation_wii"
assert all((apps/source/"boot.dol").is_file() for source in mapping)
assert all((out/"cores"/(d+".dol")).is_file() for d in ("fbneo_pgm","fbneo_psikyo","mame_m92"))
shutil.copytree(apps/front,stage,ignore=shutil.ignore_patterns("*.dol","*.log","*.bak","*.tmp"))
for name in ("frontend.dol","boot.dol"):
    shutil.copy2(artifacts/name,stage/name)
(stage/"meta.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<app version="1"><name>Emulation Wii</name><version>0.7.0-sd-layout</version><short_description>Wii retro game library</short_description></app>\n',encoding="utf-8")
for src,dst in mapping.items():
    d=stage/"cores"/dst
    shutil.copytree(apps/src,d,ignore=shutil.ignore_patterns("*before*.dol","*_backup.xml","retroarch_CN*.cfg"))
    if (out/"cores"/(dst+".dol")).exists(): shutil.copy2(out/"cores"/(dst+".dol"),d/"boot.dol")
for f in stage.rglob("*"):
    if f.is_file() and f.suffix.lower() in {".cfg",".xml",".opt",".rmp",".lpl"}:
        raw=f.read_bytes()
        for src,dst in paths.items(): raw=raw.replace(src.encode(),dst.encode())
        f.write_bytes(raw)
for name in ["fbneo_pgm","fbneo_psikyo","mame_m92"]:
    cfg=stage/"cores"/name/"retroarch.cfg"
    base=f"sd:/apps/emulation_wii/cores/{name}"
    raw=cfg.read_bytes()
    # In addition to existing independent saves/states, isolate overrides and remaps.
    for key,sub in [("rgui_config_directory","config"),("input_remapping_directory","remaps")]:
        local=f'{key} = "{base}/{sub}"'.encode()
        raw,n=re.subn(rb"(?m)^"+key.encode()+rb"\s*=.*(?:\r)?$",local,raw)
        if n==0: raw=raw.rstrip()+b"\n"+local+b"\n"
        (cfg.parent/sub).mkdir(exist_ok=True)
    cfg.write_bytes(raw)
dol=(stage/"frontend.dol").read_bytes()
for src,dst in mapping.items():
    path=paths[f"sd:/apps/{src}/"]+"boot.dol"
    assert (path+"\0").encode() in dol and (stage/"cores"/dst/"boot.dol").is_file(),dst
for f in ("catalog.tsv","font.ttf","arcade-status.tsv","scan-manual.flag","return-candidate.txt","resume.txt"):
    assert (stage/f).read_bytes()==(apps/front/f).read_bytes(),f
print(stage)

