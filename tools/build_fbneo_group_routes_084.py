
from pathlib import Path
from fontTools.ttLib import TTFont
ROOT=Path.cwd()
scope={'__file__':str(ROOT/'tools/build_dol_limit_fix.py')}
exec((ROOT/'tools/build_dol_limit_fix.py').read_text(encoding='utf8').split("old=link('baseline')",1)[0],scope)
build,run,sha,gcc,arch,common,inc,sources,libs,wii,ppc,ogc,converter=(scope[k] for k in ('build','run','sha','gcc','arch','common','inc','sources','libs','wii','ppc','ogc','converter'))
common.remove('-DEW_TOKEN_PGM_PSIKYO')
prior=ROOT/'build/frontend-v0.8.3'; expansion=ROOT/'build/frontend-v0.8.0';out=ROOT/'build/frontend-v0.8.4';out.mkdir(exist_ok=True)
chain=ROOT/'build/dol-limit-16m/chain.o'
def link(name,main,route):
    objs=[main if s.stem=='main' else route if s.stem=='arcade_route' else chain if s.stem=='chain' else (expansion if s.stem in ('rom_scan','return_policy') else build)/(s.stem+'.o') for s in sources]
    elf=out/(name+'.elf');dol=out/(name+'.dol')
    run(gcc,*arch,'-Wl,--gc-sections',*objs,f'-L{wii/"lib"}',f'-L{ppc/"lib"}',f'-L{ogc/"lib/wii"}',*libs,'-o',elf)
    run(converter,elf,dol);return dol
base=link('baseline',prior/'main.o',build/'arcade_route.o')
assert sha(base)==sha(prior/'frontend.dol')=='b67f3c8a8e3796d6bf4165c1103ac0d029af2989412ea91cde7378eb6d4bed8c'
print('v0.8.3 exact baseline',flush=True)
assets=(prior/'assets.h').read_bytes();assert assets.count(b'#define EMU_VERSION "0.8.3"')==1
(out/'assets.h').write_bytes(assets.replace(b'#define EMU_VERSION "0.8.3"',b'#define EMU_VERSION "0.8.4"'))
groups=[('konami','Konami'),('sega','Sega'),('cave_toaplan','CAVE / Toaplan'),('taito_dataeast','Taito / Data East'),('classic','Classic'),('other90s','Other 90s')]
p=ROOT/'source/arcade_route.c';o=p.read_bytes();s=o.decode('utf8')
mark='static const ArcadeRoute m92={"M92",PREFIX "mame_m92/boot.dol","M92"};'
add='\n/* FBNeo board groups share the existing general arcade list. */\n'+''.join(f'static const ArcadeRoute fbneo_{k}={{"M92",PREFIX "fbneo_{k}/boot.dol","FBNeo {name}"}};\n' for k,name in groups)
newroute=s.replace(mark,mark+add,1)
mark2='    if ((n=after(relative,"cps/cps3/"))) return zip(n) ? &cps3 : NULL;'
newroute=newroute.replace(mark2,mark2+'\n'+''.join(f'    if ((n=after(relative,"fbneo_other/{k}/"))) return zip(n) ? &fbneo_{k} : NULL;\n' for k,_ in groups),1)
assert newroute!=s and all(newroute.count('fbneo_other/'+k+'/')==1 for k,_ in groups)
q=ROOT/'source/main.c';b=q.read_bytes();m=b.decode('utf8')
assert m.count('"MAME街机"')==1
font=TTFont('F:/apps/emulation_wii/font.ttf');assert all(ord(c) in font.getBestCmap() for c in '综合街机')
newmain=m.replace('"MAME街机"','"综合街机"',1)
try:
    p.write_text(newroute,encoding='utf8',newline='\n')
    q.write_text(newmain,encoding='utf8',newline='\n')
    for n,path in [('arcade_route',p),('main',q)]:
        run(gcc,*common,*(f'-I{x}' for x in [out,*inc]),'-c',path,'-o',out/(n+'.o'))
    candidate=link('frontend',out/'main.o',out/'arcade_route.o')
except BaseException:
    p.write_bytes(o);q.write_bytes(b);raise
version=ROOT/'tools/build_arcade_unified.py';v=version.read_bytes();assert v.count(b'else "0.8.3"')==1;version.write_bytes(v.replace(b'else "0.8.3"',b'else "0.8.4"',1))
test=ROOT/'tests/arcade_route_test.c';t=test.read_text(encoding='utf8')
samples={'konami':'xmen','sega':'astorm','cave_toaplan':'agallet','taito_dataeast':'boogwing','classic':'narc','other90s':'aligator'}
a='    return 0;'
assert t.count(a)==1
t=t.replace(a,''.join(f'    match("fbneo_other/{g}/{rom}.zip","M92","/fbneo_{g}/");\n' for g,rom in samples.items())+'    assert(!ew_arcade_route("fbneo_other/unknown/foo.zip"));\n    assert(!ew_arcade_route("fbneo_other/sega/../xmen.zip"));\n    assert(!ew_arcade_route("cave_cv1000/mushisam.zip"));\n'+a)
test.write_text(t,encoding='utf8',newline='\n')
print('v0.8.4',sha(candidate),flush=True)
