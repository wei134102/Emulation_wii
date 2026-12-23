from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
scope={'__file__':str(ROOT/'tools/build_dol_limit_fix.py')}
exec((ROOT/'tools/build_dol_limit_fix.py').read_text(encoding='utf8').split("old=link('baseline')",1)[0],scope)
build,run,sha,gcc,arch,common,inc,sources,libs,wii,ppc,ogc,converter=(scope[k] for k in ['build','run','sha','gcc','arch','common','inc','sources','libs','wii','ppc','ogc','converter'])
common.remove('-DEW_TOKEN_PGM_PSIKYO')
prior=ROOT/'build/frontend-v0.8.0'
out=ROOT/'build/frontend-v0.8.1';out.mkdir(exist_ok=True)
chain=ROOT/'build/dol-limit-16m/chain.o'
def link(name,main):
    objs=[main if s.stem=='main' else chain if s.stem=='chain' else (prior if s.stem in ('rom_scan','return_policy') else build)/(s.stem+'.o') for s in sources]
    elf=out/(name+'.elf');dol=out/(name+'.dol')
    run(gcc,*arch,'-Wl,--gc-sections',*objs,f'-L{wii/"lib"}',f'-L{ppc/"lib"}',f'-L{ogc/"lib/wii"}',*libs,'-o',elf)
    run(converter,elf,dol);return dol
base=link('baseline',prior/'main.o')
assert sha(base)==sha(prior/'frontend.dol')=='d3b0b6098f8c7c7de0948dac02f19717d42e302a768eca5fbeecb6ad610ec411'
print('v0.8.0 baseline exact',flush=True)
assets=(prior/'assets.h').read_bytes()
assert assets.count(b'#define EMU_VERSION "0.8.0"')==1
(out/'assets.h').write_bytes(assets.replace(b'#define EMU_VERSION "0.8.0"',b'#define EMU_VERSION "0.8.1"',1))
p=ROOT/'source/main.c';old=p.read_bytes()
s=old.decode('utf8')
oldscale='const float scale_y = compact ? 0.52f : 1.0f;'
newscale='const float scale_y = compact ? 0.52f : 1.25f;'
if oldscale in s:
    assert s.count(oldscale)==1
    s=s.replace(oldscale,newscale)
    start=s.index('        draw_cover(g, (split + right) / 2, top + (typing ? 10 : 13), typing);')
    end=s.index('    } else label(split + 15, top + 27,',start)
    s=s[:start]+'        draw_cover(g, (split + right) / 2, top + 10, typing);\n'+s[end:]
    s=s.replace('y + (compact ? 32 : 48), scale,','y + (compact ? 32 : h / 2 - 48), scale,',1)
    # Keep the status visible on the existing left detail footer, never under the cover.
    oldfooter='label(38, 454, "2 / Y 修改街机状态", 14, colors[EDGE], 330);'
    assert s.count(oldfooter)==1
    s=s.replace(oldfooter,'snprintf(buf, sizeof(buf), "2 / Y 修改街机状态  %s", rom_status_label(display_status(g)));\n            label(38, 454, buf, 14, colors[EDGE], 330);',1)
else:
    assert newscale in s and 'draw_cover(g, (split + right) / 2, top + 10, typing);' in s
new=s.encode('utf8')
try:
    p.write_bytes(new)
    obj=out/'main.o'
    run(gcc,*common,*(f'-I{x}' for x in [out,*inc]),'-c',p,'-o',obj)
    candidate=link('frontend',obj)
except BaseException:
    if p.read_bytes()==new:p.write_bytes(old)
    raise
q=ROOT/'tools/build_arcade_unified.py';b=q.read_bytes()
assert b.count(b'else "0.8.0"')+b.count(b'else "0.8.1"')==1
q.write_bytes(b.replace(b'else "0.8.0"',b'else "0.8.1"',1))
# Both aspect ratios and compact search must fit the actual right panel, including shadow and border.
for compact in (False,True):
    for wide in (False,True):
        scale=.52 if compact else 1.25
        w=int(160*scale*(.75 if wide else 1));h=int(208*scale)
        x=(387+602)//2;y=131+10;bottom=263 if compact else 412
        assert x-w//2-1>=387 and x-w//2+w+2<=602 and y-1>=131 and y+h+3<=bottom
        print('layout',compact,wide,w,h,'bounds passed')
print('v0.8.1',sha(candidate),flush=True)

