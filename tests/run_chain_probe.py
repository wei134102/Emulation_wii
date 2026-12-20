"""Boot a test sender, then verify the separately loaded receiver on Dolphin's virtual SD."""
import argparse
import mmap
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import os

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--dolphin",type=Path,required=True)
p.add_argument("--chain",type=Path,default=Path("build/chain-probe"))
a=p.parse_args()
chain=a.chain.resolve()
profile=Path(tempfile.mkdtemp(prefix="dolphin-",dir=chain))
cfg=profile/"Config"
cfg.mkdir()
folder=profile/"sd"
shutil.copytree(chain/"sd",folder)
raw=profile/"sd.raw"
(cfg/"Dolphin.ini").write_text(f"""[Core]
WiiSDCard = True
WiiSDCardAllowWrites = True
WiiSDCardEnableFolderSync = True
[General]
WiiSDCardPath = {raw}
WiiSDCardSyncFolder = {folder}
""",encoding="utf-8")
kw={}
if os.name=="nt":
    si=subprocess.STARTUPINFO()
    si.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow=0
    kw["startupinfo"]=si
process=subprocess.Popen([str(a.dolphin.resolve()),"--batch","--user",str(profile),
                          "--exec",str(chain/"sender.dol")],**kw)
needle=b"receiver argc=3; exact arguments=YES"
try:
    # Dolphin holds the SD image exclusively on Windows; inspect after shutdown.
    time.sleep(23)
    if process.poll() is not None: raise RuntimeError("Dolphin exited before receiver checkpoint")
finally:
    if process.poll() is None:
        process.terminate()
        process.wait(timeout=10)
with raw.open("rb") as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
    end=min(len(data),16*1024*1024)
    for tag in (b"sender result",b"receiver argc="):
        i=data.find(tag,0,end)
        if i>=0: print(data[i:i+74].split(b"\0")[0].decode("ascii","replace"))
    if data.find(b"sender result 0",0,end)<0 or data.find(needle,0,end)<0:
        raise RuntimeError(f"No matching receiver checkpoint, profile {profile}")
