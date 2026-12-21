from pathlib import Path
import subprocess,os,shutil,hashlib,sys
r=Path(__file__).resolve().parents[1]
fb=r.parent/'FBNeo-PGM-Wii'
m=r.parent/'mame2003-plus-libretro/build/plus203-split/retroarch'
out=r/'build/sd-layout/arcade-return'
out.mkdir(parents=True,exist_ok=True)
helper=r/'source/m92_return_arg.h'
def patch(ra):
 gx=ra/'frontend/drivers/platform_gx.c'
 old=gx.read_bytes()
 s=gx.read_text()
 decl='static void frontend_gx_get_env(int *argc, char *argv[],'
 assert s.count(decl)==1
 s=s.replace(decl,'#if defined(HW_RVL) && !defined(IS_SALAMANDER)\n#include <ogc/es.h>\n#include "ew_arcade_return_arg.h"\nstatic uint64_t ew_arcade_title;\n#endif\n\n'+decl)
 k='   char *slash;\n'
 assert s.count(k)==1
 s=s.replace(k,k+'#if defined(HW_RVL) && !defined(IS_SALAMANDER)\n   ew_arcade_title = argv && argc && *argc == 4 ? ew_m92_return_arg(argv[3]) : 0;\n#endif\n')
 k='static void frontend_gx_shutdown(bool unused)\n{\n#ifndef IS_SALAMANDER\n   exit(0);'
 assert s.count(k)==1
 s=s.replace(k,k[:-len('   exit(0);')]+'''#if defined(HW_RVL)
   if (!unused && gx_fork_mode == FRONTEND_FORK_NONE && ew_arcade_title)
   {
      static tikview views[4] __attribute__((aligned(32)));
      u32 count = 0;
      u64 title = ew_arcade_title;
      ew_arcade_title = 0;
      if (IOS_GetVersion() > 0 && IOS_GetVersion() < 200 &&
          ES_GetNumTicketViews(title, &count) >= 0 && count > 0 && count <= 4 &&
          ES_GetTicketViews(title, views, count) >= 0)
         (void)ES_LaunchTitle(title, views);
   }
#endif
   exit(0);''')
 shutil.copyfile(helper,gx.with_name('ew_arcade_return_arg.h'))
 gx.write_text(s,encoding='utf8',newline='\n')
 return gx,old
def one(key,tree,src,target):
 gx,old=patch(tree)
 try:
  sdk=(r.parent/'devkitPro').as_posix()
  env=dict(os.environ,DEVKITPRO=sdk,DEVKITPPC=sdk+'/devkitPPC',PATH='C:/devkitPro/msys2/usr/bin;'+os.environ['PATH'])
  with (out/(key+'.log')).open('wb') as l:
   subprocess.run(['C:/devkitPro/msys2/usr/bin/make.exe','-f','Makefile.wii','-j5','-W','frontend/drivers/platform_gx.c','EXTERNAL_LIBOGC=1','GX_PTHREAD_LEGACY=1','HAVE_NETWORKING=0','HAVE_CHEEVOS=0','EXE_EXT=.exe','ELF2DOL=C:/devkitPro/tools/bin/elf2dol.exe',f'TARGET_NAME={target}',target+'_wii.dol'],cwd=tree,env=env,stdout=l,stderr=subprocess.STDOUT,check=True)
  dol=tree/(target+'_wii.dol')
  d=out/'cores'/key
  shutil.copytree(src,d,dirs_exist_ok=True)
  shutil.copyfile(dol,d/'boot.dol')
  b=dol.read_bytes()
  assert b'EWRETURN=' in b and f'sd:/apps/emulation_wii/cores/{key}'.encode() in b and len(b)<=12*1024*1024
  print(key,len(b),hashlib.sha256(b).hexdigest(),flush=True)
 finally: gx.write_bytes(old)
if sys.argv[1]=='mame':
 gx,old=patch(m)
 script=r/'tools/relink_sd_mame_groups.py'
 try:
  code=script.read_text(encoding='utf-8-sig').replace('build/sd-layout/mame-groups','build/sd-layout/arcade-return/mame-groups').replace('ew_layout_','ew_return_').replace(chr(34)+'-j6'+chr(34),chr(34)+'-j1'+chr(34))
  exec(compile(code,str(script),'exec'),{'__file__':str(script)})
 finally: gx.write_bytes(old)
elif sys.argv[1]=='neo':
 one('fbneo_neogeo',fb/'build/neogeo-card/RetroArch-Wii',fb/'build/neogeo-card/package','ew_card_neogeo')
elif sys.argv[1]=='cps':
 one('fbneo_cps12',fb/'build/cps12-wii/RetroArch-Wii',fb/'release/cps12-wii/apps/emulation_wii/cores/fbneo_cps12','ew_fbneo_cps12')


elif sys.argv[1]=='pgm-psikyo':
 trees=[fb/'RetroArch-Wii',fb/'build/psikyo-baseline/RetroArch-Wii']
 originals=[]
 try:
  for tree in trees: originals.append(patch(tree))
  script=r/'tools/relink_sd_layout_cores.py'
  code=script.read_text(encoding='utf-8-sig')
  code=code.replace('build/sd-layout/cores','build/sd-layout/arcade-return/extra').replace('ew_layout_','ew_return_')
  code='\n'.join(line for line in code.splitlines() if not line.startswith(' ("mame_m92",'))
  exec(compile(code,str(script),'exec'),{'__file__':str(script)})
  for key in ('fbneo_pgm','fbneo_psikyo'):
   b=(out/'extra'/(key+'.dol')).read_bytes()
   assert b'EWRETURN=' in b and len(b)<=12*1024*1024
   print(key,len(b),hashlib.sha256(b).hexdigest(),flush=True)
 finally:
  for gx,old in originals: gx.write_bytes(old)


elif sys.argv[1]=='verify':
 import csv
 rows=list(csv.DictReader((out/'mame-groups/mame-groups.tsv').open(encoding='utf8'),delimiter='\t'))
 assert len(rows)==17
 for v in rows:
  key=v['dol'].split('/')[-2]; d=out/'mame-groups/cores'/key
  data=(d/'boot.dol').read_bytes()
  assert hashlib.sha256(data).hexdigest()==v['sha256']
  assert b'EWRETURN=' in data and v['dol'].removesuffix('/boot.dol').encode()+b'\0' in data
  origin=r.parent/'mame2003-plus-libretro/build/plus203-split/sd-ready/apps'/('ew_mameplus_'+v['group'].lower().replace('-','_'))
  assert (d/'drivers.txt').read_bytes()==(origin/'drivers.txt').read_bytes()
 print('17 distinct groups: expected hashes, canonical paths, return token and exact driver lists verified')

