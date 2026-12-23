
from pathlib import Path
ROOT=Path.cwd()
scope={'__file__':str(ROOT/'tools/build_dol_limit_fix.py')}
exec((ROOT/'tools/build_dol_limit_fix.py').read_text(encoding='utf8').split("old=link('baseline')",1)[0],scope)
build,run,sha,gcc,arch,common,inc,sources,libs,wii,ppc,ogc,converter=(scope[k] for k in ['build','run','sha','gcc','arch','common','inc','sources','libs','wii','ppc','ogc','converter'])
common.remove('-DEW_TOKEN_PGM_PSIKYO')
prior=ROOT/'build/frontend-v0.8.2'; expansion=ROOT/'build/frontend-v0.8.0'
out=ROOT/'build/frontend-v0.8.3';out.mkdir(exist_ok=True)
chain=ROOT/'build/dol-limit-16m/chain.o'
def link(name,main):
    objs=[main if s.stem=='main' else chain if s.stem=='chain' else (expansion if s.stem in ('rom_scan','return_policy') else build)/(s.stem+'.o') for s in sources]
    elf=out/(name+'.elf');dol=out/(name+'.dol')
    run(gcc,*arch,'-Wl,--gc-sections',*objs,f'-L{wii/"lib"}',f'-L{ppc/"lib"}',f'-L{ogc/"lib/wii"}',*libs,'-o',elf)
    run(converter,elf,dol);return dol
base=link('baseline',prior/'main.o')
assert sha(base)==sha(prior/'frontend.dol')=='9988b3e51f3eb33ee488e16a4d06c674f7855520e2516b77988ae719aa09e055'
print('v0.8.2 baseline exact',flush=True)
assets=(prior/'assets.h').read_bytes(); assert assets.count(b'#define EMU_VERSION "0.8.2"')==1
(out/'assets.h').write_bytes(assets.replace(b'#define EMU_VERSION "0.8.2"',b'#define EMU_VERSION "0.8.3"',1))
p=ROOT/'source/main.c';old=p.read_bytes();s=old.decode('utf8')
changes=[
('    // Keep the build version in the unused right side of the footer.\n    label(448, 454, "v" EMU_VERSION, 14, colors[MUTED], 154);',
 '    // Keep the author credit and build version together at the right of the footer.\n    label(402, 454, "by:86\u5e74\u590d\u53e4\u6e38\u620f\u5385  v" EMU_VERSION, 14, colors[MUTED], 200);'),
('        label(66, 221, "Wii \u590d\u53e4\u6e38\u620f\u524d\u7aef", 24, colors[LIGHT], 497);\n        label(66, 269, "\u6309\u673a\u79cd\u67e5\u770b\uff0c\u652f\u6301\u4e2d\u6587\u540d\u79f0\u3001\u5c01\u9762\u548c\u6e38\u620f\u8d44\u6599\u3002", 18, colors[MUTED], 497);\n        label(66, 306, "\u6e38\u620f\u7531\u5404\u673a\u79cd\u7684\u6a21\u62df\u5668\u8fd0\u884c\u3002", 18, colors[MUTED], 497);',
 '        label(66, 205, "by:86\u5e74\u590d\u53e4\u6e38\u620f\u5385", 22, colors[LIGHT], 497);\n        label(66, 242, "\u672c\u7a0b\u5e8f\u7531 AI \u4e3b\u5bfc\u7f16\u8bd1", 18, colors[EDGE], 497);\n        label(66, 278, "Wii \u590d\u53e4\u6e38\u620f\u524d\u7aef", 22, colors[LIGHT], 497);\n        label(66, 315, "\u6309\u673a\u79cd\u67e5\u770b\uff0c\u652f\u6301\u4e2d\u6587\u540d\u79f0\u3001\u5c01\u9762\u548c\u6e38\u620f\u8d44\u6599\u3002", 18, colors[MUTED], 497);\n        label(66, 348, "\u6e38\u620f\u7531\u5404\u673a\u79cd\u7684\u6a21\u62df\u5668\u8fd0\u884c\u3002", 18, colors[MUTED], 497);')]
for before,after in changes:
    assert s.count(before)==1,before
    s=s.replace(before,after,1)
new=s.encode('utf8')
try:
    p.write_bytes(new);obj=out/'main.o'
    run(gcc,*common,*(f'-I{x}' for x in [out,*inc]),'-c',p,'-o',obj)
    candidate=link('frontend',obj)
except BaseException:
    if p.read_bytes()==new:p.write_bytes(old)
    raise
q=ROOT/'tools/build_arcade_unified.py';b=q.read_bytes();assert b.count(b'else "0.8.2"')==1
q.write_bytes(b.replace(b'else "0.8.2"',b'else "0.8.3"',1))
print('v0.8.3',sha(candidate),flush=True)
