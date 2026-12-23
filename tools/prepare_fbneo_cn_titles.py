
from pathlib import Path
import csv,sys,re,hashlib,shutil,os
root=Path('E:/code/wii/Emulation_wii');work=root/'build/fbneo-other-import-20261223'
app=Path('F:/apps/emulation_wii');assert (app.parent.parent/'Emulation-Wii-Arcade-Test.txt').is_file()
out=root/'build/fbneo-cn-titles-20261223';out.mkdir(exist_ok=True)
sys.path.insert(0,str(root/'external/pypinyin'))
from pypinyin import lazy_pinyin
mapping=dict(line.split('\t',1) for line in (root/'tools/fbneo-new-cn-titles.tsv').read_text(encoding='utf8').splitlines() if line)
assert len(mapping)==100
report=list(csv.DictReader((work/'new-title-report.tsv').open(encoding='utf8'),delimiter='\t'))
assert set(mapping)=={Path(r['path']).stem for r in report}
original={r['rom']:r['title'] for r in csv.DictReader((work/'manifest.tsv').open(encoding='utf8'),delimiter='\t') if r['dat_status']!='excluded_duplicate'}
targets={r['path'] for r in report}
extra={'agallet':['火狐','空战之翼'],'batrider':['武装警察','蝙蝠骑士'],'bgaregga':['战斗加雷加'],'boogwing':['摇摆之翼','木马屠城记'],'fixeight':['八人特攻队'],'guwange':['具万具'],'cyvern':['龙之兵器'],'metamrph':['变身战士'],'nslashers':['午夜煞星','午夜杀戮'],'s1945iii':['打击者1999'],'ddp3':['怒首领蜂 III'],'vendetta2pu':['复仇战士'],'ssridersubc':['荒野大镖客']}
# User's existing PGM batch version retains its own name; only imported entries changed.
def cap(s,n):return s.encode('utf8')[:n-1].decode('utf8','ignore')
def tokens(x):
    t=lazy_pinyin(x);return ''.join(re.findall('[a-z0-9]+',''.join(t).lower())),''.join(c[0].lower() for c in t if c and c[0].isascii() and c[0].isalnum())
def transform(lines,cached):
    hit=set();outrows=[]
    for old in lines:
        f=old.split('\t')
        assert len(f)==(9 if cached else 8),(len(f),old)
        rel=f[7]
        if rel in targets:
            n=Path(rel).stem;title=mapping[n]
            origin=original[Path(rel).name]
            full,initial=tokens(title)
            # Original English and short name remain searchable; previous aliases are retained.
            aliases='|'.join(dict.fromkeys((n,origin,f[1],title,*extra.get(n,[]),*f[5].split('|'))))
            search=' '.join(dict.fromkeys((n,full,initial,*re.findall('[a-z0-9]+',origin.lower()),*f[6].split())))
            f[1]=cap(title,192);f[3]=cap(full,192);f[4]=cap(initial,96);f[5]=cap(aliases,256);f[6]=cap(search,256)
            if f[0]=='M92' and rel.startswith('fbneo_other/'):f[0]='FBNEO'
            if cached and rel=='psikyo/s1945iii.zip':f[8]='3'
            hit.add(rel)
        outrows.append('\t'.join(f))
    return outrows,hit
for name in ('catalog.tsv','scan-cache-v2.tsv'):
    p=app/name;old=p.read_bytes();lines=old.decode('utf8').splitlines();header=lines[0]
    result,hit=transform(lines[1:],name.startswith('scan-cache'))
    assert hit==targets,(name,len(hit),targets-hit)
    (out/name).write_bytes(('\n'.join([header,*result])+'\n').encode('utf8'))
    print(name,len(hit),flush=True)
# Also preserve staging metadata for future builds.
with (out/'titles.tsv').open('w',encoding='utf8',newline='') as f:
    w=csv.writer(f,delimiter='\t');w.writerow(('path','chinese_title','original_title','note'))
    for r in report:
        n=Path(r['path']).stem;w.writerow((r['path'],mapping[n],original[Path(r['path']).name],'Chinese display title; original preserved for search'))
# Only supplement missing glyphs, with the already-used local OFL Noto Sans SC donor.
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
old=app/'font.ttf';font=TTFont(old);before=dict(font.getBestCmap())
needed={ord(c) for t in mapping.values() for c in t if not c.isspace()}
missing=needed-set(before)
print('Font missing',len(missing),''.join(chr(c) for c in sorted(missing)),flush=True)
if missing:
    donor=TTFont('C:/Windows/Fonts/NotoSansSC-VF.ttf')
    assert 'SIL Open Font License' in donor['name'].getDebugName(13)
    assert font['head'].unitsPerEm==donor['head'].unitsPerEm
    copyright=donor['name'].getDebugName(0)
    sub=subset.Subsetter();sub.populate(unicodes=missing);sub.subset(donor)
    donor=instantiateVariableFont(donor,{'wght':400},inplace=True)
    dmap=donor.getBestCmap();gs=donor.getGlyphSet();order=list(font.getGlyphOrder())
    for cp in sorted(missing):
        name='ewTitle%04X'%cp;assert name not in order
        source=dmap[cp];rec=DecomposingRecordingPen(gs);gs[source].draw(rec)
        pen=TTGlyphPen(None);rec.replay(pen);order.append(name)
        font['glyf'].glyphs[name]=pen.glyph();font['hmtx'].metrics[name]=donor['hmtx'].metrics[source]
        if 'vmtx' in font:font['vmtx'].metrics[name]=donor['vmtx'].metrics.get(source,(1000,0)) if 'vmtx' in donor else (1000,0)
        for table in font['cmap'].tables:
            if table.isUnicode() and table.format in (4,12,13):table.cmap[cp]=name
    font.setGlyphOrder(order)
    notice=font['name'].getDebugName(0) or ''
    font['name'].setName(notice+'\nAdditional Chinese title glyphs from Noto Sans SC: '+copyright,0,3,1,0x409)
    font.save(out/'font.ttf')
    check=TTFont(out/'font.ttf')
    assert needed<=set(check.getBestCmap()) and all(check.getBestCmap()[cp]==name for cp,name in before.items())
    (out/'FONT-OFL.txt').write_text('Additional Chinese title glyphs from Noto Sans SC (SIL OFL 1.1): '+copyright+'\n\n'+(app/'FONT-OFL.txt').read_text(encoding='utf-8-sig'),encoding='utf8',newline='\n')
else:shutil.copyfile(old,out/'font.ttf')
print('staged verified titles, glyphs and font',flush=True)
