"""Compile controller legend as a UI-only change on v0.7.1."""
from pathlib import Path
import subprocess,hashlib
ROOT=Path(__file__).resolve().parents[1]
scope={'__file__':str(ROOT/'tools/build_dol_limit_fix.py')}
exec((ROOT/'tools/build_dol_limit_fix.py').read_text(encoding='utf8').split("old=link('baseline')",1)[0],scope)
build,variants,run,sha,gcc,arch,common,inc,sources,libs,wii,ppc,ogc,converter=(scope[k] for k in ['build','variants','run','sha','gcc','arch','common','inc','sources','libs','wii','ppc','ogc','converter'])
common.remove('-DEW_TOKEN_PGM_PSIKYO')
prior=ROOT/'build/frontend-v0.7.1';chain=ROOT/'build/dol-limit-16m/chain.o';out=ROOT/'build/frontend-v0.7.2';out.mkdir(exist_ok=True)
def link(name,main):
    objs=[main if s.stem=='main' else chain if s.stem=='chain' else (variants if s.stem=='rom_scan' else build)/(s.stem+'.o') for s in sources]
    elf=out/(name+'.elf');dol=out/(name+'.dol')
    run(gcc,*arch,'-Wl,--gc-sections',*objs,f'-L{wii/"lib"}',f'-L{ppc/"lib"}',f'-L{ogc/"lib/wii"}',*libs,'-o',elf);run(converter,elf,dol);return dol
baseline=link('baseline',prior/'main.o')
assert sha(baseline)==sha(prior/'frontend.dol')=='0b60393290410606f62c5d8373b06b3689904390fea342d89879b8c7f66baa40'
p=ROOT/'source/main.c';orig=p.read_bytes()
def compile_main(obj,header):run(gcc,*common,*(f'-I{x}' for x in [header,*inc]),'-c',p,'-o',obj)
baseobj=out/'baseline-main.o';compile_main(baseobj,prior)
assert sha(baseobj)==sha(prior/'main.o'),(sha(baseobj),sha(prior/'main.o'))
print('v0.7.1 baseline exact',flush=True)
nl=b'\r\n' if b'\r\n' in orig else b'\n'
text=orig.decode('utf8').replace('\r\n','\n')
start=text.index('        label(64, 126, "手柄按键映射"')
end=text.index('        char line[160];',start)
legend='''        static const char *const guide[][4] = {
            {"操作", "Wii 直柄", "经典手柄", "NGC 手柄"},
            {"移动 / 翻页", "方向键", "方向键/摇杆", "方向键/摇杆"},
            {"确认 / 返回", "A / B", "A / B", "A / B"},
            {"切换机种", "+ / -", "+ / -", "L / R"},
            {"收藏", "1", "X", "X"},
            {"设置 / 标记", "2", "Y", "Y"},
            {"退出", "HOME", "HOME", "START"}
        };
        static const int xs[] = {64, 194, 313, 443};
        static const unsigned ws[] = {124, 113, 124, 132};
        for (unsigned r = 0; r < sizeof(guide) / sizeof(*guide); ++r) {
            if (r == 0) box(58, 119, 524, 25, colors[FOCUS]);
            else if (r & 1) box(58, 119 + (int)r * 24, 524, 23, 0xffffff09u);
            for (unsigned c = 0; c < 4; ++c)
                label(xs[c], 123 + (int)r * 24, guide[r][c], 15,
                      r == 0 ? colors[EDGE] : colors[LIGHT], ws[c]);
        }
        label(64, 298, "鸡腿柄：摇杆移动，C 确认，Z 返回", 15, colors[MUTED], 500);
'''
text=text[:start]+legend+text[end:]
text=text.replace('        label(64, 326, line, 16, colors[MUTED], 500);','        label(64, 322, line, 15, colors[MUTED], 500);',1)
text=text.replace('        label(64, 354, line, 17, colors[EDGE], 500);\n        label(48, 426, "任意按键测试    B / HOME 返回", 17, colors[LIGHT], 544);','        label(64, 348, line, 16, colors[EDGE], 500);\n        label(64, 375, "以上为前端操作，游戏内按键由核心决定。", 13, colors[MUTED], 500);\n        label(48, 426, "任意按键测试    B / HOME 返回", 17, colors[LIGHT], 544);',1)
new=text.encode('utf8').replace(b'\n',nl)
assert new!=orig
assets=(prior/'assets.h').read_bytes();assert assets.count(b'#define EMU_VERSION "0.7.1"')==1
(out/'assets.h').write_bytes(assets.replace(b'#define EMU_VERSION "0.7.1"',b'#define EMU_VERSION "0.7.2"',1))
try:
    p.write_bytes(new);obj=out/'main.o';compile_main(obj,out);result=link('frontend',obj)
    assert b'0.7.2' in result.read_bytes() and '鸡腿柄：摇杆移动'.encode() in result.read_bytes()
except BaseException:
    if p.read_bytes()==new:p.write_bytes(orig)
    raise
q=ROOT/'tools/build_arcade_unified.py';s=q.read_bytes();assert s.count(b'else "0.7.1"')==1;q.write_bytes(s.replace(b'else "0.7.1"',b'else "0.7.2"',1))
print('v0.7.2 SHA256',sha(result),flush=True)