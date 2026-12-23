import struct,hashlib
from pathlib import Path
w=Path.home()/'AppData/Local/Temp/ew-fbneo-other/out-bezel'
for p in sorted(w.glob('fbneo_*/boot.dol')):
 d=p.read_bytes()
 u=struct.unpack_from('>57I',d)
 off=u[:18];addr=u[18:36];size=u[36:54];bss,bsz,entry=u[54:]
 assert len(d)<16*1024**2
 assert all(o>=0x100 and o+n<=len(d) and 0x80000000<=a<a+n<=0x81800000 for o,a,n in zip(off,addr,size) if n)
 assert bss+bsz<=0x81800000 and any(a<=entry<a+n for a,n in zip(addr[:7],size[:7]))
 print(p.parent.name, len(d), hex(bss+bsz),hashlib.sha256(d).hexdigest())
