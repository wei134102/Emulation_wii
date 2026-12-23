"""Change only chain_prepare's file-size limit, reproduce deployed baseline first."""
from pathlib import Path
import hashlib,subprocess,struct,sys
ROOT=Path(__file__).resolve().parents[1]; build=ROOT/'build/arcade-unified'; variants=ROOT/'build/arcade-variants'
out=ROOT/'build/dol-limit-16m'; out.mkdir(exist_ok=True)
sdk=Path('C:/devkitPro'); gcc=sdk/'devkitPPC/bin/powerpc-eabi-gcc.exe'; converter=sdk/'tools/bin/elf2dol.exe'
ogc=sdk/'libogc'; ppc=sdk/'portlibs/ppc'; wii=sdk/'portlibs/wii'
vendor=ROOT/'external/GRRLIB/GRRLIB'; gfx=vendor/'GRRLIB'; pngu=vendor/'lib/pngu'
arch=['-DGEKKO','-DHW_RVL','-mrvl','-mcpu=750','-meabi','-mhard-float']
common=arch+['-O2','-ffunction-sections','-fdata-sections','-Wall','-Wextra','-DEW_SD_LAYOUT','-DEW_UNIFIED_ARCADE','-DEW_TOKEN_PGM_PSIKYO','-DEW_PGM_BATCH_TEST','-DEW_PGM_LIBRARY_TEST','-DEW_INPUT_SCAN_TEST','-DEW_HARDWARE_RETURN_TEST','-DEW_CHANNEL_SCAN_TEST','-DEW_RETURN_HANDOFF']
inc=[gfx,pngu,build,ogc/'include',ppc/'include',ppc/'include/freetype2',wii/'include']
sources=sorted((ROOT/'source').glob('*.c'))+sorted((ROOT/'source').glob('*.S'))+sorted(gfx.glob('*.c'))+[pngu/'pngu.c']
libs=['-lfreetype','-lbrotlidec','-lbrotlicommon','-lbz2','-lpng','-ljpeg','-lz','-lfat','-lwiiuse','-lbte','-logc','-lm']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(*args):subprocess.run([str(x) for x in args],cwd=ROOT,check=True)
def link(name,replace=None):
    objs=[]
    for s in sources:
        o=(variants if s.stem=='rom_scan' else build)/(s.stem+'.o')
        if s.stem=='chain' and replace:o=replace
        objs.append(o)
    elf=out/(name+'.elf');dol=out/(name+'.dol')
    run(gcc,*arch,'-Wl,--gc-sections',*objs,f'-L{wii/"lib"}',f'-L{ppc/"lib"}',f'-L{ogc/"lib/wii"}',*libs,'-o',elf)
    run(converter,elf,dol);return dol
old=link('baseline')
assert sha(old)=='9500f2e94180c2ef870ab07f33f60a55105cb8ab97b556f25854b66b59c15980',sha(old)
print('Deployed frontend baseline exact',flush=True)
p=ROOT/'source/chain.c';src=p.read_bytes();oldline=b'#define MAX_DOL (12u * 1024u * 1024u)';newline=b'#define MAX_DOL (16u * 1024u * 1024u)'
assert src.count(oldline)==1
# Verify compile of the original source yields the exact original object before replacing the limit.
baseobj=out/'baseline-chain.o'
run(gcc,*common,*(f'-I{x}' for x in inc),'-c',p,'-o',baseobj)
assert sha(baseobj)==sha(build/'chain.o'),(sha(baseobj),sha(build/'chain.o'))
# Update tracked source; if compilation fails, restore only our own edit.
new=src.replace(oldline,newline,1)
try:
    p.write_bytes(new)
    obj=out/'chain.o';run(gcc,*common,*(f'-I{x}' for x in inc),'-c',p,'-o',obj)
    candidate=link('frontend',obj)
except BaseException:
    if p.read_bytes()==new:p.write_bytes(src)
    raise
print('New frontend SHA256',sha(candidate),flush=True)
# Strictly re-evaluate the unchanged dol_plan rules, then report sizes that would be refused.
def verify_dol(p):
    data=p.read_bytes();size=len(data)
    if size<256 or size>16*1024*1024:return False,'size'
    u=lambda i:struct.unpack_from('>I',data,i)[0]
    entry,bss,bs=u(224),u(216),u(220)
    valid=lambda a,n:0x80003100<=a<0x81800000 and n<=0x81800000-a
    if entry&3 or not valid(entry,32) or (bs and not valid(bss,bs)):return False,'entry/bss'
    intervals=[];args=False
    for i in range(18):
        off,a,n=u(i*4),u(72+i*4),u(144+i*4)
        if not n:continue
        if off<256 or off>size or n>size-off or not valid(a,n):return False,'section bounds'
        if any(a<ea+en and ea<a+n for ea,en in intervals):return False,'overlap'
        if i<7 and entry>=a and n>=32 and entry-a<=n-32:args=u(off+entry-a+4)==0x5f617267
        intervals.append((a,n))
    return args,'ok' if args else 'argv'
switch=Path(sys.argv[1])/'apps/emulation_wii/cores'
for d in sorted(switch.glob('*/boot.dol')):
    ok,why=verify_dol(d)
    print(d.parent.name,d.stat().st_size,ok,why, 'previously oversized' if d.stat().st_size>12*1024*1024 else '')
    if d.parent.name in ('mame_corea','fbneo_neogeo'):assert ok,(d,why)