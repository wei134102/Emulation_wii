from pathlib import Path
w=Path.home()/'AppData/Local/Temp/ew-fbneo-other'
source=(w/'build_zh.py').read_text(encoding='utf8')
source=source.replace("out=w/'out-zh'","out=w/'out-bezel'")
anchor="  assert len(b)<=12*1024*1024 and path.encode()+bytes(1) in b"
patch="""  expected=e/'FBNeo-PGM-Wii/release/other-wii/zh-menu'/f'fbneo_{g}'/'boot.dol'
  assert b==expected.read_bytes(), (g,'baseline mismatch',hashlib.sha256(b).hexdigest())
  stable=r/'build/arcade-overlay-stability/obj'
  updates={p.relative_to(stable).as_posix():p for p in stable.rglob('*.o')}
  updates['gfx/drivers/gx_gfx.o']=r/'build/psikyo-xfb-guard/gx_gfx.o'
  opts=[ms+'/make.exe','-f','Makefile.wii','-n','-B','EXTERNAL_LIBOGC=1','HAVE_NETWORKING=0','HAVE_CHEEVOS=0','GX_PTHREAD_LEGACY=1','EXE_EXT=.exe','ELF2DOL=C:/devkitPro/tools/bin/elf2dol.exe','HAVE_LANGEXTRA=1','TARGET_NAME=ew_fbneo_cps12','ew_fbneo_cps12_wii.dol']
  sdk='E:/code/wii/devkitPro'
  env=dict(os.environ,DEVKITPRO=sdk,DEVKITPPC=sdk+'/devkitPPC',PATH=sdk+'/devkitPPC/bin;'+ms+';'+os.environ['PATH'])
  lines=subprocess.check_output(opts,cwd=ra,env=env,stderr=subprocess.STDOUT,text=True).splitlines()
  args=next(l.split() for l in lines if 'powerpc-eabi-g++.exe -o' in l)
  args=[updates.get(x.removeprefix('./'),x) for x in args]
  run([str(x) for x in args],ra,sdk,g+'-bezel-link.log')
  run(['C:/devkitPro/tools/bin/elf2dol.exe','ew_fbneo_cps12_wii.elf','ew_fbneo_cps12_wii.dol'],ra,sdk,g+'-bezel-link.log')
  b=(ra/'ew_fbneo_cps12_wii.dol').read_bytes()
  assert len(b)<=16*1024*1024 and path.encode()+bytes(1) in b and b'Could not allocate two' in b
"""
assert source.count(anchor)==1
source=source.replace(anchor,patch.rstrip())
(w/'build_bezel.py').write_text(source,encoding='utf8')
