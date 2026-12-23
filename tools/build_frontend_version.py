from pathlib import Path
import hashlib,subprocess
ROOT=Path(__file__).resolve().parents[1]
scope={'__file__':str(ROOT/'tools/build_dol_limit_fix.py')}
exec((ROOT/'tools/build_dol_limit_fix.py').read_text(encoding='utf8').split("old=link('baseline')",1)[0],scope)
build=scope['build'];variants=scope['variants'];run=scope['run'];sha=scope['sha'];gcc=scope['gcc'];arch=scope['arch'];common=scope['common'];inc=scope['inc'];sources=scope['sources'];libs=scope['libs'];wii=scope['wii'];ppc=scope['ppc'];ogc=scope['ogc'];converter=scope['converter']
out=ROOT/'build/frontend-v0.7.1';out.mkdir(exist_ok=True)
prior=ROOT/'build/dol-limit-16m'
def link(name, main):
    objs=[main if s.stem=='main' else prior/'chain.o' if s.stem=='chain' else (variants if s.stem=='rom_scan' else build)/(s.stem+'.o') for s in sources]
    elf=out/(name+'.elf');dol=out/(name+'.dol')
    run(gcc,*arch,'-Wl,--gc-sections',*objs,f'-L{wii/"lib"}',f'-L{ppc/"lib"}',f'-L{ogc/"lib/wii"}',*libs,'-o',elf)
    run(converter,elf,dol);return dol
base=link('baseline',build/'main.o');assert sha(base)==sha(prior/'frontend.dol')=='257ab9db54f01a926d9ab27ccd16aab319fed2e04c3788ca513c4b18102dfead'
print('Deployed 16 MiB frontend reproduced',flush=True)
p=ROOT/'source/main.c';orig=p.read_bytes()
baseobj=out/'baseline-main.o'
def compile_main(obj,includes,source=p):
    run(gcc,*common,*(f'-I{x}' for x in includes),'-c',source,'-o',obj)
compile_main(baseobj,inc)
if sha(baseobj)!=sha(build/'main.o'):
    common.remove('-DEW_TOKEN_PGM_PSIKYO')
    compile_main(baseobj,inc)
assert sha(baseobj)==sha(build/'main.o'),('Main source differs from deployed binary',sha(baseobj),sha(build/'main.o'))
print('Main source matches deployed frontend',flush=True)
anchor=b'    GRRLIB_Render();\n    // Finish the queued XFB copy before waiting for input.'
nl=b'\r\n' if b'\r\n' in orig else b'\n'
anchor=anchor.replace(b'\n',nl)
assert orig.count(anchor)==1
new=orig.replace(anchor, (b'    // Keep the build version in the unused right side of the footer.'+nl+
    b'    label(448, 454, "v" EMU_VERSION, 14, colors[MUTED], 154);'+nl+anchor),1)
assets=(build/'assets.h').read_bytes()
assert assets.count(b'#define EMU_VERSION "0.7.0-arcade-unified"')==1
(out/'assets.h').write_bytes(assets.replace(b'#define EMU_VERSION "0.7.0-arcade-unified"',b'#define EMU_VERSION "0.7.1"',1))
try:
    p.write_bytes(new)
    obj=out/'main.o'
    compile_main(obj,[out,*inc])
    result=link('frontend',obj)
    assert b'0.7.1' in result.read_bytes() and b'0.7.0-arcade-unified' not in result.read_bytes()
except BaseException:
    if p.read_bytes()==new:p.write_bytes(orig)
    raise
# Normal non-test builds use the same version as the displayed text and SESSION log.
q=ROOT/'tools/build_arcade_unified.py';s=q.read_bytes();old=b'else "0.7.0-arcade-unified"';assert s.count(old)==1;q.write_bytes(s.replace(old,b'else "0.7.1"',1))
print('Version 0.7.1 candidate SHA256',sha(result),flush=True)