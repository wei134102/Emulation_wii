
from pathlib import Path
import argparse,os,sys,shutil
p=argparse.ArgumentParser();p.add_argument('group');p.add_argument('rom');p.add_argument('dol',type=Path);a=p.parse_args()
root=Path('E:/code/wii/FBNeo-PGM-Wii')
scratch=Path(os.environ['LOCALAPPDATA'])/'Temp/ew-fbneo-group-probes';scratch.mkdir(exist_ok=True)
out=Path('E:/code/wii/Emulation_wii/build/fbneo-new-bezels/tests')/a.group;out.mkdir(parents=True,exist_ok=True)
group=a.group;romname=a.rom
rom=Path('F:/roms/fbneo_other')/group/romname
assert rom.is_file() and a.dol.is_file()
os.chdir(root)
runner=(root/'build/test_nav_dolphin.py').read_text(encoding='utf8')
prefix=runner.split('try:\n    for _ in range(150):',1)[0];assert prefix!=runner
prefix=prefix.replace('dir=base/"build"','dir=scratch')
prefix=prefix.replace('dol=base/"dist/apps/emulation_wii/boot.dol"','dol=Path("E:/code/wii/Emulation_wii/build/frontend-v0.8.5/frontend.dol")')
i=prefix.index('(cfg/"Dolphin.ini")');j=prefix.index('(cfg/"DSUClient.ini")',i)
prefix=prefix[:i]+r'''sd=prof/"sd";raw=prof/"sd.raw"
app=sd/"apps/emulation_wii/cores"/("fbneo_"+group)
app.mkdir(parents=True)
front=app.parent.parent
(front/"debug.enable").touch()
shutil.copyfile("F:/apps/emulation_wii/font.ttf",front/"font.ttf")
shutil.copyfile(a.dol,app/"boot.dol")
cfg_text=Path("F:/apps/emulation_wii/cores/fbneo_"+group+"/retroarch.cfg").read_text()
cfg_text=cfg_text.replace("fbneo_cps12","fbneo_"+group).replace("cps12-wii.opt",group+"-wii.opt").replace("sd:/roms/cps","sd:/roms/fbneo_other/"+group).replace('log_to_file_timestamp = "true"','log_to_file_timestamp = "false"')
(app/"retroarch.cfg").write_text(cfg_text,encoding="utf8")

import csv
stage=Path('E:/code/wii/Emulation_wii/build/fbneo-new-bezels')
row=next(x for x in csv.DictReader((stage/'report.tsv').open(encoding='utf8'),delimiter='\t') if x['rom']=='fbneo_other/'+group+'/'+romname)
preset=row['preset']
over=front/'overlays/arcade_480/automatic';over.mkdir(parents=True)
for src in (stage/'art'/preset,(stage/'art'/preset).with_suffix('.png')):shutil.copyfile(src,over/src.name)
overrides=app/'config/FinalBurn Neo (other subset)';overrides.mkdir(parents=True)
(overrides/(Path(romname).stem+'.cfg')).write_text(
'input_overlay_enable = "true"\ninput_overlay = "sd:/apps/emulation_wii/overlays/arcade_480/automatic/'+preset+'"\ninput_overlay_opacity = "1.0"\ninput_overlay_hide_in_menu = "true"\ninput_overlay_hide_when_gamepad_connected = "false"\ninput_overlay_enable_autopreferred = "false"\ninput_overlay_auto_rotate = "false"\ninput_overlay_auto_scale = "false"\n',encoding='ascii')

for k in ("logs","saves","states","playlists","autoconfig"): (app/k).mkdir()
dest=sd/"roms/fbneo_other"/group;dest.mkdir(parents=True)
shutil.copyfile(rom,dest/romname)
(cfg/"Dolphin.ini").write_text(f"[Core]\nSIDevice0 = 6\nWiiSDCard = True\nWiiSDCardAllowWrites = True\nWiiSDCardEnableFolderSync = True\n[Input]\nBackgroundInput = True\n[General]\nWiiSDCardPath = {raw}\nWiiSDCardSyncFolder = {sd}\n")
''' + prefix[j:]
prefix=prefix.replace('D-Pad/Down =',r'Buttons/A = @Cross@\nButtons/B = @Circle@\nD-Pad/Down ='.replace('@',chr(96)))
prefix=prefix.replace('si=subprocess.STARTUPINFO()', '(cfg/"WiimoteNew.ini").write_text("[Wiimote1]\\nSource = 0\\n[Wiimote2]\\nSource = 0\\n[Wiimote3]\\nSource = 0\\n[Wiimote4]\\nSource = 0\\n")\nsi=subprocess.STARTUPINFO()')
exec(compile(prefix,'group-fixture','exec'))
try:
    end=time.monotonic()+80
    while time.monotonic()<end:
        if latest() is not None and stats[1]:break
        time.sleep(.3)
    else:raise RuntimeError('no frontend')
    for _ in range(2):
        key=5;time.sleep(.55);key=None;time.sleep(1.3)
    time.sleep(15)
    im=latest()
    if im:im.save(out/'cold-start.png')
finally:
    stop.set()
    if p.poll() is None:p.terminate();p.wait(timeout=10)
    t.join(timeout=1);s.close()
sys.path.insert(0,str(root/'tools'))
from read_dolphin_fat32 import read_file
frontlog=read_file(raw,'apps/emulation_wii/debug.log');(out/'debug.log').write_bytes(frontlog)
assert b'HANDOFF' in frontlog,frontlog
log=read_file(raw,'apps/emulation_wii/cores/fbneo_'+group+'/logs/retroarch.log');(out/'retroarch.log').write_bytes(log)
print('ROM',romname,'found',b'No missing files, proceeding' in log,'driver initialized',b'BurnDrvInit returned 0' in log or b'Driver successfully started' in log,flush=True)
print(log.decode('utf8',errors='replace')[-1300:])
# Release only test raw virtual SD file after preserving evidence.
assert raw.parent.parent.resolve()==scratch.resolve()
raw.unlink()
assert b'Driver successfully started' in log or b'BurnDrvInit returned 0' in log
assert b"Game-specific overrides found" in log

