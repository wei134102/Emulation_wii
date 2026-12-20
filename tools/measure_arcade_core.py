"""Compare loadable sections of static cores retained from the libretro ABI."""
from pathlib import Path
import argparse
import subprocess
import json

APIS = """init deinit api_version get_system_info get_system_av_info
set_environment set_video_refresh set_audio_sample set_audio_sample_batch
set_input_poll set_input_state set_controller_port_device reset run
serialize_size serialize unserialize cheat_reset cheat_set
load_game load_game_special unload_game get_region get_memory_data get_memory_size""".split()


def measure(path, bins, out):
    linker, sizer = (bins/f"powerpc-eabi-{tool}.exe" for tool in ("ld","size"))
    subprocess.run([str(linker),"-r","--gc-sections",
                    *[option for name in APIS for option in ("-u","retro_"+name)],
                    str(path),"-o",str(out)],check=True)
    sections={"text":0,"rodata":0,"data":0,"bss":0}
    for line in subprocess.check_output([str(sizer),"-A",str(out)],text=True).splitlines():
        cells=line.split()
        if len(cells)<2 or not cells[1].isdigit(): continue
        for typ in sections:
            if cells[0].startswith("."+typ) or cells[0].startswith(".s"+typ):
                sections[typ]+=int(cells[1])
                break
    return sections|{"total":sum(sections.values())}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dir",type=Path,required=True)
    p.add_argument("--bin",type=Path,required=True)
    p.add_argument("--profiles", nargs="+", default=["base","sections"])
    a=p.parse_args()
    summary={}
    for target in ("pgm","psikyo"):
        items={}
        for profile in a.profiles:
            name=f"{target}-{profile}"
            src=a.dir/name/"svn-current/trunk"/f"fbalpha2012_{target}_libretro_wii.a"
            items[profile]=measure(src,a.bin,a.dir/(name+".linked.o"))
        summary[target]=items
    print(json.dumps(summary,indent=2))
if __name__=="__main__":
    main()
