"""Add only missing title glyphs from a local OFL Noto Sans SC TrueType font."""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'build/frontend-v0.8.0'
old=Path('F:/apps/emulation_wii/font.ttf')
donor=Path('C:/Windows/Fonts/NotoSansSC-VF.ttf')
f=TTFont(old);original=dict(f.getBestCmap())
titles=[l.split('\t')[1] for l in (out/'scan-cache-v2.tsv').read_text(encoding='utf8').splitlines()[1:]]
missing={ord(c) for t in titles for c in t if not c.isspace()}-set(original)
assert len(missing)==15,missing
g=TTFont(donor)
assert 'SIL Open Font License' in g['name'].getDebugName(13)
assert f['head'].unitsPerEm==g['head'].unitsPerEm
copyright=g['name'].getDebugName(0)
sub=subset.Subsetter();sub.populate(unicodes=missing);sub.subset(g)
g=instantiateVariableFont(g,{'wght':400},inplace=True)
char_map=g.getBestCmap();gs=g.getGlyphSet();order=list(f.getGlyphOrder());existing=set(order)
for cp in sorted(missing):
    name=f'ewExtra{cp:04X}';assert name not in existing
    source=char_map[cp]
    rec=DecomposingRecordingPen(gs);gs[source].draw(rec)
    pen=TTGlyphPen(None);rec.replay(pen)
    glyph=pen.glyph();order.append(name);f['glyf'].glyphs[name]=glyph
    f['hmtx'].metrics[name]=g['hmtx'].metrics[source]
    if 'vmtx' in f:
        f['vmtx'].metrics[name]=g['vmtx'].metrics.get(source,(1000,0)) if 'vmtx' in g else (1000,0)
    for t in f['cmap'].tables:
        if t.isUnicode() and t.format in (4,12,13):t.cmap[cp]=name
f.setGlyphOrder(order)
# Preserve the current modified family name. Add the donor copyright and retain OFL notice.
names=f['name'];old_notice=names.getDebugName(0) or ''
names.setName(old_notice+'\nAdditional 15 glyphs from Noto Sans SC: '+copyright,0,3,1,0x409)
dest=out/'font-expanded.ttf';f.save(dest)
check=TTFont(dest);cmap=check.getBestCmap()
assert all(cp in cmap for cp in original) and missing<=set(cmap)
for cp in original:assert cmap[cp]==original[cp]
for cp in missing:assert check['glyf'][cmap[cp]].numberOfContours>0
license=(Path('F:/apps/emulation_wii/FONT-OFL.txt')).read_text(encoding='utf-8-sig')
(out/'FONT-OFL-expanded.txt').write_text('Additional glyphs from Noto Sans SC (SIL OFL 1.1): '+copyright+'\n\n'+license,encoding='utf8',newline='\n')
print('Added',len(missing),'glyphs; bytes',old.stat().st_size,'->',dest.stat().st_size)