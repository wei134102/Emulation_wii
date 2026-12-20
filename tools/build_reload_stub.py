"""Build only HBC's ordinary return callback, never an installable channel."""
from pathlib import Path
import os
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "external/hbc-reload-stub"
START, CONFIG, WORKSPACE = 0x80001800, 0x80002f00, 0x80004000

def build_reload_stub(sdk: Path, output: Path) -> bytes:
    output.mkdir(parents=True, exist_ok=True)
    ext = ".exe" if os.name == "nt" else ""
    bin_dir = sdk / "devkitPPC/bin"
    gcc = bin_dir / ("powerpc-eabi-gcc" + ext)
    arch = ["-mrvl", "-mcpu=750", "-meabi", "-mhard-float", "-DGEKKO", "-DHW_RVL"]
    objs = []
    # Put the startup object first so the libogc callback ABI begins with its entry/signature.
    sources = sorted((SOURCE / "stub").iterdir(), key=lambda f: (f.name != "crt0.S", f.name))
    for source in sources:
        if source.suffix not in {".c", ".S"}:
            continue
        obj = output / (source.stem + ".o")
        flags = (["-D_LANGUAGE_ASSEMBLY", "-Wa,-mregnames"] if source.suffix == ".S" else
                 ["-O2", "-ffreestanding", "-fno-stack-protector", "-fno-unwind-tables",
                  "-fno-asynchronous-unwind-tables", "-G0", "-Wall", "-I", sdk/"libogc/include"])
        subprocess.run([gcc, *arch, *flags, "-c", source, "-o", obj], check=True)
        objs.append(obj)
    elf = output / "stub.elf"
    subprocess.run([gcc, *arch, "-nostartfiles", "-nodefaultlibs", "-Wl,--no-eh-frame-hdr",
                    "-T", SOURCE / "ew-return.ld", *objs, "-o", elf], check=True)
    syms = subprocess.check_output([bin_dir/("powerpc-eabi-nm"+ext), "-n", elf], text=True)
    required = {"_start", "__stub_image_end", "__sbss_start", "__bss_end"}
    values = {s.split()[-1]:int(s.split()[0],16) for s in syms.splitlines() if s.split()[-1] in required}
    if (values.get("_start") != START or values.get("__sbss_start") != WORKSPACE or
        not START < values.get("__stub_image_end",0) <= CONFIG or
        not WORKSPACE < values.get("__bss_end",0) < 0x80020000):
        raise ValueError(f"invalid return callback layout: {values}")
    binfile = output/"stub.bin"
    subprocess.run([bin_dir/("powerpc-eabi-objcopy"+ext), "-O", "binary", elf, binfile], check=True)
    data = binfile.read_bytes()
    if data[4:12] != b"STUBHAXX" or not 0 < len(data) <= CONFIG-START:
        raise ValueError("invalid return callback image")
    return data
