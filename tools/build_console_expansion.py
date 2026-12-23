from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
scope={'__file__':str(ROOT/'tools/build_dol_limit_fix.py')}
exec((ROOT/'tools/build_dol_limit_fix.py').read_text(encoding='utf8').split("old=link('baseline')",1)[0],scope)
build,variants,run,sha,gcc,arch,common,inc,sources,libs,wii,ppc,ogc,converter=(scope[k] for k in ['build','variants','run','sha','gcc','arch','common','inc','sources','libs','wii','ppc','ogc','converter'])
common.remove('-DEW_TOKEN_PGM_PSIKYO')
prior=ROOT/'build/frontend-v0.7.2';chain=ROOT/'build/dol-limit-16m/chain.o'
out=ROOT/'build/frontend-v0.8.0';out.mkdir(exist_ok=True)
def link(name,replace):
    objs=[replace.get(s.stem,prior/'main.o' if s.stem=='main' else chain if s.stem=='chain' else (variants if s.stem=='rom_scan' else build)/(s.stem+'.o')) for s in sources]
    elf=out/(name+'.elf');dol=out/(name+'.dol')
    run(gcc,*arch,'-Wl,--gc-sections',*objs,f'-L{wii/"lib"}',f'-L{ppc/"lib"}',f'-L{ogc/"lib/wii"}',*libs,'-o',elf)
    run(converter,elf,dol);return dol
base=link('baseline',{})
assert sha(base)==sha(prior/'frontend.dol')=='9096475ef85aa6afa9510ddf3ffe6bc5aff66d34ab850eabdf3f027681dac85e'
print('v0.7.2 baseline exact',flush=True)
assets=(prior/'assets.h').read_bytes(); assert assets.count(b'#define EMU_VERSION "0.7.2"')==1
(out/'assets.h').write_bytes(assets.replace(b'#define EMU_VERSION "0.7.2"',b'#define EMU_VERSION "0.8.0"',1))
repl={}
for name in ('main','rom_scan','return_policy'):
    obj=out/(name+'.o')
    run(gcc,*common,*(f'-I{x}' for x in [out,*inc]),'-c',ROOT/'source'/(name+'.c'),'-o',obj)
    repl[name]=obj
candidate=link('frontend',repl)
assert b'0.8.0' in candidate.read_bytes()
for slug in ('md','pce','sms','gg','gb','gbc','s32x','ngp','lynx','ws','vb','fds'):
    assert ('cores/'+slug+'/boot.dol').encode() in candidate.read_bytes(),slug
q=ROOT/'tools/build_arcade_unified.py';s=q.read_bytes();assert s.count(b'else "0.7.2"')+s.count(b'else "0.8.0"')==1;q.write_bytes(s.replace(b'else "0.7.2"',b'else "0.8.0"',1))
print('Expansion v0.8.0 SHA256',sha(candidate),flush=True)