from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
scope={'__file__':str(ROOT/'tools/build_dol_limit_fix.py')}
exec((ROOT/'tools/build_dol_limit_fix.py').read_text(encoding='utf8').split("old=link('baseline')",1)[0],scope)
build,run,sha,gcc,arch,common,inc,sources,libs,wii,ppc,ogc,converter=(scope[k] for k in ['build','run','sha','gcc','arch','common','inc','sources','libs','wii','ppc','ogc','converter'])
common.remove('-DEW_TOKEN_PGM_PSIKYO')
prior=ROOT/'build/frontend-v0.8.1'; expansion=ROOT/'build/frontend-v0.8.0'
out=ROOT/'build/frontend-v0.8.2';out.mkdir(exist_ok=True)
chain=ROOT/'build/dol-limit-16m/chain.o'
def link(name,main):
    objs=[main if s.stem=='main' else chain if s.stem=='chain' else (expansion if s.stem in ('rom_scan','return_policy') else build)/(s.stem+'.o') for s in sources]
    elf=out/(name+'.elf');dol=out/(name+'.dol')
    run(gcc,*arch,'-Wl,--gc-sections',*objs,f'-L{wii/"lib"}',f'-L{ppc/"lib"}',f'-L{ogc/"lib/wii"}',*libs,'-o',elf)
    run(converter,elf,dol);return dol
base=link('baseline',prior/'main.o')
assert sha(base)==sha(prior/'frontend.dol')=='9541a35aed8610fcaaab0c7747d1871d0be6a2ad8f34595faeeca40baa4413da'
print('v0.8.1 baseline exact',flush=True)
assets=(prior/'assets.h').read_bytes(); assert assets.count(b'#define EMU_VERSION "0.8.1"')==1
(out/'assets.h').write_bytes(assets.replace(b'#define EMU_VERSION "0.8.1"',b'#define EMU_VERSION "0.8.2"',1))
p=ROOT/'source/main.c';old=p.read_bytes();s=old.decode('utf8')
changes=[
('const int top = 131, left = 38, split = 387, right = 602;',
 'const int top = 131, left = 38, right = 602;\n    // Keep the cover size; give the unused horizontal space to the list.\n    const int split = right - (int)(COVER_W * 1.25f * (widescreen ? 0.75f : 1.0f)) - 12;'),
('const int list_w = split - left - 18;', 'const int list_w = split - left - 18;\n        const unsigned title_w = split - left - 101;'),
('selected_title(left + 15, y + 6, row->title, 248);','selected_title(left + 15, y + 6, row->title, title_w);'),
('title_label(left + 15, y + 6, row->title, 21, colors[LIGHT], 248);','title_label(left + 15, y + 6, row->title, 21, colors[LIGHT], title_w);'),
('label(split + 15, top + 27, "封面预览", 18, colors[MUTED], 181);','label(split + 10, top + 27, "封面预览", 18, colors[MUTED], right - split - 20);')]
for before,after in changes:
    if before in s:
        assert s.count(before)==1,(before,s.count(before))
        s=s.replace(before,after,1)
    else: assert after in s,before
new=s.encode('utf8')
try:
    p.write_bytes(new);obj=out/'main.o'
    run(gcc,*common,*(f'-I{x}' for x in [out,*inc]),'-c',p,'-o',obj)
    candidate=link('frontend',obj)
except BaseException:
    if p.read_bytes()==new:p.write_bytes(old)
    raise
q=ROOT/'tools/build_arcade_unified.py';b=q.read_bytes()
assert b.count(b'else "0.8.1"')+b.count(b'else "0.8.2"')==1
q.write_bytes(b.replace(b'else "0.8.1"',b'else "0.8.2"',1))
for wide in (False,True):
    split=602-int(160*1.25*(.75 if wide else 1))-12
    title_w=split-38-101
    assert 53+title_w<=split-78 and split-69+50<=split-15
    for compact in (False,True):
        scale=.52 if compact else 1.25
        w=int(160*scale*(.75 if wide else 1));h=int(208*scale)
        x=(split+602)//2;y=141;bottom=263 if compact else 412
        assert x-w//2-1>=split and x-w//2+w+2<=602 and y-1>=131 and y+h+3<=bottom
    print('wide',wide,'split',split,'cover panel',602-split,'title width',title_w)
print('v0.8.2',sha(candidate),flush=True)

