"""Windows Dolphin integration: controller-driven details, covers, and theme reload.
Run with a fixture from make_media_fixture.py and the built SD front end.
"""
import argparse
from pathlib import Path
from hashlib import sha256

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dolphin", required=True, type=Path)
parser.add_argument("--fixture", required=True, type=Path)
parser.add_argument("--screenshots", type=Path, help="directory for integration screenshots")
parser.add_argument("--dol", type=Path, help="explicit DOL under test; default is legacy boot.dol")
parser.add_argument("variant", choices=("theme-a","theme-b","invalid-theme","missing-theme"))
args = parser.parse_args()
variant = args.variant
import mmap, shutil, socket,struct,zlib,time,threading,subprocess,tempfile
from PIL import Image

base=Path(__file__).resolve().parents[1]
exe=args.dolphin.resolve()
dol=(args.dol or base/"dist/apps/emulation_wii/boot.dol").resolve()
print("DOL", dol, "SHA256", sha256(dol.read_bytes()).hexdigest(), flush=True)
prof=Path(tempfile.mkdtemp(prefix="nav-e2e-",dir=base/"build"))
cfg=prof/"Config"
cfg.mkdir()
s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
s.bind(("127.0.0.1",0))
s.settimeout(.2)
port=s.getsockname()[1]
(cfg/"GFX.ini").write_text("[Settings]\nDumpXFBTarget = True\n")
sd=prof/"sd"
shutil.copytree(args.fixture.resolve()/variant,sd)
raw=prof/"sd.raw"
(cfg/"Dolphin.ini").write_text(f"""[Core]
SIDevice0 = 6
WiiSDCard = True
WiiSDCardAllowWrites = True
WiiSDCardEnableFolderSync = True
[Input]
BackgroundInput = True
[General]
WiiSDCardPath = {raw}
WiiSDCardSyncFolder = {sd}
""",encoding="utf-8")
(cfg/"DSUClient.ini").write_text(f"[Server]\nEnabled = True\nEntries = NavTest:127.0.0.1:{port};\n")
(cfg/"GCPadNew.ini").write_text("[GCPad1]\nDevice = DSUClient/0/NavTest\nButtons/B = `Circle`\nButtons/A = `Cross`\nButtons/Start = \nD-Pad/Down = `Pad S`\nD-Pad/Up = `Pad N`\nTriggers/R = `R1`\nTriggers/L = `L1`\n")
def wire(kind,body):
    packet=bytearray(struct.pack("<4sHHIII",b"DSUS",1001,4+len(body),0,0x225588ab,kind)+body)
    struct.pack_into("<I",packet,8,zlib.crc32(packet))
    return packet
info=bytes((0,2,3,1,1,1,1,1,1,1,5,1))
stop=threading.Event()
key=None
stats=[0,0]
def serve():
    counter=0
    clients={}
    s.settimeout(.006)
    while not stop.is_set():
        try:
            data,addr=s.recvfrom(512)
            if len(data)>=20 and data[:4]==b"DSUC":
                kind=struct.unpack_from("<I",data,16)[0]
                if kind==0x100001:
                    stats[0]+=1
                    s.sendto(wire(kind,info),addr)
                if kind==0x100002:
                    stats[1]+=1
                    clients[addr]=time.monotonic()+8
        except TimeoutError:
            pass
        counter+=1
        vals=[0]*12
        if key is not None: vals[key]=255
        body=info+struct.pack("<I",counter)+b"\0"*4+bytes([128]*4+vals)+bytes(44)
        for addr,until in list(clients.items()):
            if time.monotonic()<until:
                s.sendto(wire(0x100002,body),addr)
            else:
                del clients[addr]
t=threading.Thread(target=serve,daemon=True)
t.start()
(cfg/"WiimoteNew.ini").write_text("[Wiimote1]\nSource = 0\n[Wiimote2]\nSource = 0\n[Wiimote3]\nSource = 0\n[Wiimote4]\nSource = 0\n")
si=subprocess.STARTUPINFO()
si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
si.wShowWindow=0
print("profile",prof,flush=True)
p=subprocess.Popen([str(exe),"--batch","--user",str(prof),"--exec",str(dol)],startupinfo=si)
def latest():
    for p in sorted((prof/"Dump/Textures").glob("xfb*.png"),key=lambda f:f.stat().st_mtime_ns,reverse=True):
        try:
            img=Image.open(p).convert("RGB")
            if img.size==(640,480) and len(img.getcolors(640*480))>400:
                return img
        except OSError:
            continue
def where(im):
    rows=[im.getpixel((43,150+i*44))[1]>140 for i in range(6)]
    tabs=[im.getpixel((42+62*i,96))[1]>65 for i in range(4)]
    return rows.index(True) if True in rows else -1, tabs.index(True) if True in tabs else -1


from PIL import ImageChops

def acquire(test, name, ignored=()):
    frames=prof/"Dump/Textures"
    end=time.monotonic()+75
    while time.monotonic()<end:
        for frame in sorted(frames.glob("xfb*.png"),key=lambda q:q.stat().st_mtime_ns,reverse=True):
            if frame in ignored:
                continue
            try:
                with Image.open(frame) as source:
                    im=source.convert("RGB")
                if im.size==(640,480) and test(im):
                    dest=(args.screenshots or base/"dist")/f"Media-060-{name}.png"
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    im.save(dest)
                    return im
            except OSError:
                pass
        time.sleep(.18)
    raise RuntimeError("unexpected image: "+name)

def stamp():
    return set((prof/"Dump/Textures").glob("xfb*.png"))

def press(code):
    global key
    key=code
    time.sleep(.23)
    key=None
    time.sleep(.20)

def red(im):
    r,g,b=im.getpixel((496,244))
    return r>80 and r>max(g,b)+45

def blue(im):
    r,g,b=im.getpixel((496,244))
    return b>80 and b>max(r,g)+45

def fallback(im):
    return not (red(im) or blue(im)) and im.getpixel((496,244)) != im.getpixel((12,14))

def theme(im, name):
    r,g,b=im.getpixel((12,14))
    if name=="theme-a": return r>g+12 and r>b+10
    if name=="theme-b": return g>r+12 and g>b+3
    return b>r+10 and b>g+5

try:
    first=acquire(lambda im: red(im) and theme(im,variant),variant+"-first")
    print(variant,"initial",first.getpixel((12,14)),where(first),flush=True)
    if variant=="theme-a":
        end=time.monotonic()+15
        while stats[1]==0 and time.monotonic()<end: time.sleep(.1)
        assert stats[1]>0
        old=stamp()
        press(5)
        details=acquire(lambda im: red(im) and
            ImageChops.difference(im.crop((53,300,358,393)),first.crop((53,300,358,393))).getbbox(), "detail-page-1",old)
        old=stamp()
        press(1)
        page=acquire(lambda im: red(im) and
            ImageChops.difference(im.crop((53,300,358,393)),details.crop((53,300,358,393))).getbbox(),"detail-page-2",old)
        old=stamp()
        press(3)
        acquire(lambda im: im.crop((53,300,358,393)).tobytes()==details.crop((53,300,358,393)).tobytes(),
                "detail-return-to-page-1",old)
        press(6)
        for label,test in (("cover-blue",blue),("cover-missing",fallback),("cover-corrupt",fallback)):
            old=stamp()
            press(1)
            acquire(test,label,old)
        print("Valid, missing, corrupt covers; opening, advancing, returning description pages.",flush=True)
finally:
    stop.set()
    if p.poll() is None:
        p.terminate()
        p.wait(timeout=10)
    t.join(timeout=1)
    s.close()
    if raw.exists():
        checks=[b"THEME  "+{"theme-a":b"custom backdrop","theme-b":b"custom backdrop",
                           "missing-theme":b"default","invalid-theme":b"default"}[variant]]
        if variant=="missing-theme": checks += [b"THEME  missing asset"]
        if variant=="invalid-theme": checks += [b"THEME  invalid asset"]
        if variant=="theme-a": checks += [b"INFO  loaded",b"INFO  next page",b"INFO  previous page"]
        with raw.open("rb") as stream,mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ) as disk:
            assert all(disk.find(check)>=0 for check in checks), checks
            print("SD checkpoints:",checks,flush=True)
