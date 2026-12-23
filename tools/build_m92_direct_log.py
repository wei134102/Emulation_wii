'''M92 direct-to-SD crash diagnostics, linked against the exact failed overlay build.'''
from pathlib import Path
import os, subprocess, hashlib
root=Path(__file__).resolve().parents[1]
m=root.parent/'mame2003-plus-libretro/build/m92-retroarch'
st=root/'build/arcade-overlay-stability'
zh=root/'build/arcade-zh-menu/relink/mame_m92/localized'
out=root/'build/m92-overlay-direct-log'
out.mkdir(parents=True,exist_ok=True)
sdk=(root.parent/'devkitPro').as_posix()
env=dict(os.environ,DEVKITPRO=sdk,DEVKITPPC=sdk+'/devkitPPC',PATH=sdk+'/devkitPPC/bin;C:/devkitPro/msys2/usr/bin;'+os.environ['PATH'])
make=['C:/devkitPro/msys2/usr/bin/make.exe','-f','Makefile.wii','-n','-B','EXTERNAL_LIBOGC=1','GX_PTHREAD_LEGACY=1','EXE_EXT=.exe','ELF2DOL=C:/devkitPro/tools/bin/elf2dol.exe','TARGET_NAME=ew_layout_mame_m92']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def run(cmd):
    with (out/'build.log').open('ab') as f:subprocess.run(cmd,cwd=m,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
def dry(*targets):
    return subprocess.check_output(make+list(targets),cwd=m,env=env,stderr=subprocess.STDOUT,text=True).splitlines()
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b,1)
v=(m/'verbosity.c').read_text(encoding='utf8')
v=once(v,'   g_verbosity->buf         = calloc(1, 0x4000);\n   setvbuf(g_verbosity->fp, (char*)g_verbosity->buf, _IOFBF, 0x4000);','   setvbuf(g_verbosity->fp, NULL, _IONBF, 0);\n   fputs("[M92 DIRECT] Every log message closes and commits to SD.\\n", g_verbosity->fp);\n   fflush(g_verbosity->fp);')
a=v.index('      bool checkpoint = false;')
b=v.index('#endif',a)
v=v[:a]+v[b:]
a=v.index('      if (g_verbosity->initialized &&\n          ((ew_startup_log_lines')
b=v.index('\n      {',a)
v=v[:a]+'      if (g_verbosity->initialized)'+v[b:]
v=once(v,'         g_verbosity->fp = fopen_utf8(ew_startup_log_path, "ab");','         g_verbosity->fp = fopen_utf8(ew_startup_log_path, "ab");\n         if (g_verbosity->fp)\n            setvbuf(g_verbosity->fp, NULL, _IONBF, 0);')
# Remove the unused RAM-ring append path entirely; drain remains compatible.
a=v.index('static void ew_perf_log_append(');b=v.index('static void ew_perf_log_drain(',a);v=v[:a]+v[b:]
g=(st/'src/gfx/drivers/gx_gfx.c').read_text(encoding='utf8')
g=once(g,'   gx_free_overlay(gx);\n   gx->overlay =','   RARCH_LOG("[M92 GX] overlay_load begin images=%u\\n", num_images);\n   gx_free_overlay(gx);\n   gx->overlay =')
g=once(g,'      GX_InitTexObj(&o->tex, images[i].pixels, images[i].width,','      RARCH_LOG("[M92 GX] overlay texture %u %ux%u ptr=%p align=%u\\n", i, images[i].width, images[i].height, images[i].pixels, (unsigned)((uintptr_t)images[i].pixels & 31));\n      GX_InitTexObj(&o->tex, images[i].pixels, images[i].width,')
g=once(g,'   GX_InvalidateTexAll();\n   return true;\n}\n\nstatic void gx_overlay_enable','   GX_InvalidateTexAll();\n   RARCH_LOG("[M92 GX] overlay_load end\\n");\n   return true;\n}\n\nstatic void gx_overlay_enable')
g=once(g,'      gx->overlay_full_screen = enable;','      RARCH_LOG("[M92 GX] overlay_full_screen %u\\n", (unsigned)enable);\n      gx->overlay_full_screen = enable;')
g=once(g,"   fps_text_buf[0]                    = '\\0';","""   static unsigned ew_overlay_frames;
   bool ew_trace = false;
#ifdef HAVE_OVERLAY
   if (gx && gx->overlay_enable && gx->overlays)
   {
      ++ew_overlay_frames;
      ew_trace = ew_overlay_frames <= 12 ||
            (ew_overlay_frames <= 240 && ew_overlay_frames % 10 == 0);
   }
#endif
#define EW_GX_TRACE(phase) do { if (ew_trace) RARCH_LOG("[M92 GX] overlay frame %u %s\\n", ew_overlay_frames, phase); } while (0)
   fps_text_buf[0]                    = '\\0';""")
g=once(g,'   if (gx->should_resize)\n   {\n      gx_resize(gx,','   EW_GX_TRACE("frame begin");\n   if (gx->should_resize)\n   {\n      EW_GX_TRACE("resize begin");\n      gx_resize(gx,')
g=once(g,'      clear_efb = GX_TRUE;\n   }\n\n   while (((gx->vsync','      clear_efb = GX_TRUE;\n      EW_GX_TRACE("resize end");\n   }\n\n   EW_GX_TRACE("wait retrace begin");\n   while (((gx->vsync')
g=once(g,'      OSSleepThread(g_video_cond);\n\n   width','      OSSleepThread(g_video_cond);\n   EW_GX_TRACE("wait retrace end");\n\n   width')
g=once(g,'   if (gx->overlay_enable)\n      gx_render_overlay(gx);','   if (gx->overlay_enable)\n   {\n      EW_GX_TRACE("render begin");\n      gx_render_overlay(gx);\n      EW_GX_TRACE("render end");\n   }')
g=once(g,'   GX_DrawDone();\n\n   if (fps_show)','   EW_GX_TRACE("drawdone begin");\n   GX_DrawDone();\n   EW_GX_TRACE("drawdone end");\n\n   if (fps_show)')
g=once(g,'   GX_CopyDisp(gx->framebuf[gx->current_framebuf], clear_efb);','   EW_GX_TRACE("copy display begin");\n   GX_CopyDisp(gx->framebuf[gx->current_framebuf], clear_efb);')
g=once(g,'   ++referenceRetraceCount;\n   _CPU_ISR_Restore(level);\n\n   return true;','   ++referenceRetraceCount;\n   _CPU_ISR_Restore(level);\n   EW_GX_TRACE("frame complete");\n#undef EW_GX_TRACE\n\n   return true;')
sources={'verbosity.o':('verbosity.c',v),'gfx/drivers/gx_gfx.o':('gfx/drivers/gx_gfx.c',g)}
compile_cmd=dry(*sources)
for obj,(src,content) in sources.items():
    p=out/'src'/src;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(content,encoding='utf8',newline='\n')
    dest=out/'obj'/obj;dest.parent.mkdir(parents=True,exist_ok=True)
    cmd=next(line for line in compile_cmd if 'powerpc-eabi-gcc.exe ' in line and f'-o{obj} ' in line).split()
    cmd=[('-o'+dest.as_posix()) if x=='-o'+obj else p.as_posix() if x==src else x.replace('\\"','"') for x in cmd]
    cmd[1:1]=['-iquote',(m/Path(src).parent).as_posix()]
    run(cmd)
print('Compiled direct log and GX trace',flush=True)
link=next(line for line in dry('ew_layout_mame_m92_wii.dol') if 'powerpc-eabi-g++.exe -o' in line).split()
fixed={p.relative_to(st/'obj').as_posix():p for p in (st/'obj').rglob('*.o')}
localized={p.relative_to(zh).as_posix():p for p in zh.rglob('*.o')}
def relink(name, replacement):
    cmd=[]
    for x in link:
        o=x.removeprefix('./')
        if x.startswith('-o') and x.endswith('.elf'):x='-o'+(out/(name+'.elf')).as_posix()
        elif x.startswith('-Wl,-Map,'):
            params=x.split(',');params[2]=(out/(name+'.map')).as_posix();x=','.join(params)
        elif o in replacement:x=replacement[o].as_posix()
        cmd.append(x)
    run(cmd)
    run(['C:/devkitPro/tools/bin/elf2dol.exe',str(out/(name+'.elf')),str(out/(name+'.dol'))])
    return out/(name+'.dol')
baseline=relink('baseline',{**localized,**fixed})
assert sha(baseline)==sha(st/'mame_m92/boot.dol')=='a5eb845a6792512c0d11484a596fe5e6a190b8ae917eebf78bcf9dced285d331',sha(baseline)
final=relink('boot',{**localized,**fixed,**{o:out/'obj'/o for o in sources}})
b=final.read_bytes();assert b'EWRETURN=' in b and b'[M92 DIRECT]' in b and b'overlay frame %u %s' in b
print('Exact failed baseline reproduced; diagnostic SHA256',sha(final),flush=True)
