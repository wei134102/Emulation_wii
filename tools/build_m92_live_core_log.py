'''Direct core-side profiling for the M92 overlay intermittent freeze.'''
from pathlib import Path
import os,subprocess,hashlib,shutil
root=Path(__file__).resolve().parents[1]
core=root.parent/'mame2003-plus-libretro'
m=core/'build/m92-retroarch'
previous=root/'build/m92-overlay-direct-log'
st=root/'build/arcade-overlay-stability'
zh=root/'build/arcade-zh-menu/relink/mame_m92/localized'
out=root/'build/m92-overlay-live-core'
out.mkdir(parents=True,exist_ok=True)
sdk=(root.parent/'devkitPro').as_posix()
env=dict(os.environ,DEVKITPRO=sdk,DEVKITPPC=sdk+'/devkitPPC',PATH=sdk+'/devkitPPC/bin;C:/devkitPro/msys2/usr/bin;'+os.environ['PATH'])
make=['C:/devkitPro/msys2/usr/bin/make.exe','-f','Makefile.wii','-n','-B','EXTERNAL_LIBOGC=1','GX_PTHREAD_LEGACY=1','EXE_EXT=.exe','ELF2DOL=C:/devkitPro/tools/bin/elf2dol.exe','TARGET_NAME=ew_layout_mame_m92']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def run(cmd,cwd=m):
    with (out/'build.log').open('ab') as f:subprocess.run(cmd,cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
def dry(*targets):
    return subprocess.check_output(make+list(targets),cwd=m,env=env,stderr=subprocess.STDOUT,text=True).splitlines()
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b,1)
v=(core/'src/mame2003/m92_profile.c').read_text(encoding='utf8')
v=once(v,'#define LOG_CAPACITY 512u\n','')
a=v.index('struct event {');b=v.index('static int have_session;',a);v=v[:a]+v[b:]
a=v.index('   struct event *event;');b=v.index('static void context(',a)
v=v[:a]+'''   unsigned sprites, raster_other, accounted, remainder;
   if (!log_cb || !n || !s->wall) return;
   sprites=s->part[M92_SPRITES];
   raster_other=s->part[M92_RASTER]>sprites?s->part[M92_RASTER]-sprites:0;
   accounted=s->part[M92_RASTER]+s->part[M92_AUDIO]+s->part[M92_OUTPUT];
   remainder=s->core>accounted?s->core-accounted:0;
   log_cb(RETRO_LOG_INFO,
          "[M92 %s] id=%u frame=%u frames=%u wall_us=%u worst_us=%u "
          "core_avg_us=%u tiles_scroll_avg_us=%u sprites_avg_us=%u "
          "audio_update_avg_us=%u video_output_avg_us=%u other_core_avg_us=%u raster_calls=%u\\n",
          tag,id,frame,n,s->wall,worst,s->core/n,raster_other/n,sprites/n,
          s->part[M92_AUDIO]/n,s->part[M92_OUTPUT]/n,remainder/n,s->rasters);
}

void m92_profile_flush(void)
{
   if (log_cb && have_session)
      log_cb(RETRO_LOG_INFO,"[M92 PROFILE] direct close frames=%u\\n",frame);
   have_session=0;
}

static int trace_frame(unsigned n)
{
   return n<=12 || (n>=230 && n<=330) || (n<=600 && n%10==0);
}

'''+v[b:]
v=once(v,'      event_next=event_used=event_dropped=0;\n      have_session=1;','      have_session=1;\n      if (log_cb) log_cb(RETRO_LOG_INFO,"[M92 PROFILE] version=3 writes=live; no event buffer\\n");')
v=once(v,'   start=m92_profile_clock();','   if (log_cb && trace_frame(frame+1))\n      log_cb(RETRO_LOG_INFO,"[M92 CORE] frame %u begin mark_held=%u\\n",frame+1,!!held);\n   start=m92_profile_clock();')
v=once(v,'   ++frame;\n   if (marking)','   ++frame;\n   if (log_cb && trace_frame(frame))\n      log_cb(RETRO_LOG_INFO,"[M92 CORE] frame %u end core_us=%u video_us=%u\\n",frame,active.core,active.part[M92_OUTPUT]);\n   if (marking)')
p=out/'m92_profile.c';p.write_text(v,encoding='utf8',newline='\n')
core_make=['C:/devkitPro/msys2/usr/bin/make.exe','-n','-B','platform=wii','INCLUDE_DRV=drv_m92','M92_PROFILE=1','M92_CLIP=1','M92_TILE_BAND=1','EXE_EXT=.exe','DEPFILES=','GIT_VERSION=d4b36973','src/mame2003/m92_profile.o']
cmd=next(l for l in subprocess.check_output(core_make,cwd=core,env=env,stderr=subprocess.STDOUT,text=True).splitlines() if 'powerpc-eabi-gcc.exe ' in l).split()
obj=out/'m92_profile.o'
cmd=[('-o'+obj.as_posix()) if x=='-osrc/mame2003/m92_profile.o' else p.as_posix() if x=='src/mame2003/m92_profile.c' else x.replace('\\"','"') for x in cmd]
run(cmd,core)
ar=sdk+'/devkitPPC/bin/powerpc-eabi-ar.exe'
archive=out/'libretro_wii.a';shutil.copyfile(m/'libretro_wii.a',archive)
members=subprocess.check_output([ar,'t',str(archive)],env=env)
assert members.splitlines().count(b'm92_profile.o')==1
run([ar,'rcs',str(archive),str(obj)])
assert subprocess.check_output([ar,'t',str(archive)],env=env)==members
verify=out/'verify';verify.mkdir(exist_ok=True)
run([ar,'x',str(archive),'m92_profile.o'],verify)
assert (verify/'m92_profile.o').read_bytes()==obj.read_bytes()
print('Core profile now emits immediately',flush=True)
g=(previous/'src/gfx/drivers/gx_gfx.c').read_text(encoding='utf8')
g=once(g,'ew_trace = ew_overlay_frames <= 12 ||','ew_trace = ew_overlay_frames <= 12 ||\n            (ew_overlay_frames >= 140 && ew_overlay_frames <= 180) ||')
gp=out/'gx_gfx.c';gp.write_text(g,encoding='utf8',newline='\n')
go=out/'gx_gfx.o'
cmd=next(l for l in dry('gfx/drivers/gx_gfx.o') if 'powerpc-eabi-gcc.exe ' in l and '-ogfx/drivers/gx_gfx.o ' in l).split()
cmd=[('-o'+go.as_posix()) if x=='-ogfx/drivers/gx_gfx.o' else gp.as_posix() if x=='gfx/drivers/gx_gfx.c' else x.replace('\\"','"') for x in cmd]
cmd[1:1]=['-iquote',(m/'gfx/drivers').as_posix()]
run(cmd)
link=next(l for l in dry('ew_layout_mame_m92_wii.dol') if 'powerpc-eabi-g++.exe -o' in l).split()
replacement={**{p.relative_to(zh).as_posix():p for p in zh.rglob('*.o')},**{p.relative_to(st/'obj').as_posix():p for p in (st/'obj').rglob('*.o')},**{p.relative_to(previous/'obj').as_posix():p for p in (previous/'obj').rglob('*.o')}}
def relink(name,repl,arc=None):
    c=[]
    for x in link:
        o=x.removeprefix('./')
        if x.startswith('-o') and x.endswith('.elf'):x='-o'+(out/(name+'.elf')).as_posix()
        elif x.startswith('-Wl,-Map,'):
            a=x.split(',');a[2]=(out/(name+'.map')).as_posix();x=','.join(a)
        elif x=='-lretro_wii' and arc:x=arc.as_posix()
        elif o in repl:x=repl[o].as_posix()
        c.append(x)
    run(c);run(['C:/devkitPro/tools/bin/elf2dol.exe',str(out/(name+'.elf')),str(out/(name+'.dol'))])
    return out/(name+'.dol')
base=relink('baseline',replacement)
assert sha(base)==sha(previous/'boot.dol')=='d0a3f3166baf5641b43c04d64fdbcf279433c7e27a3eecaaa834abe3021f49f6',sha(base)
candidate=relink('boot',{**replacement,'gfx/drivers/gx_gfx.o':go},archive)
b=candidate.read_bytes()
assert b'writes=live; no event buffer' in b and b'writes=exit-only' not in b and b'EWRETURN=' in b
print('Baseline exact; live core diagnostic SHA256',sha(candidate),flush=True)
