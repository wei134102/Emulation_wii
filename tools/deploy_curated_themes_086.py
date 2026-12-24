from pathlib import Path
import shutil,os,re,sys,csv,hashlib,json
from PIL import Image,ImageDraw,ImageFont
root=Path('E:/code/wii/Emulation_wii')
stage=root/'build/frontend-v0.8.6-themes'; app=Path('F:/apps/emulation_wii')
sd=app.parent.parent
assert (sd/'Emulation-Wii-Arcade-Test.txt').is_file()
sys.path.insert(0,str(root/'tools'))
from deploy_arcade_bezel_profiles import apply,sha
old_hash='e54816d38bac66252e0667a981fd011b3adbe18f66ac1fe85c36b8d332435185'
new_hash='96354ed652925a092cb329209aee3927d2e6d634045df13278f0e54d2b72819c'
assert sha((app/'frontend.dol').read_bytes())==old_hash
b=(stage/'frontend.dol').read_bytes();assert sha(b)==new_hash
report=json.loads((stage/'theme-report.json').read_text(encoding='utf8'))
assert len(report)==4
log=(stage/'screenshots/theme-test.log').read_bytes()
assert b'Emulation Wii 0.8.6' in log and all(('THEME_CURATED  '+r['theme']).encode() in log for r in report)
oldpref=(app/'theme-choice.txt').read_bytes() if (app/'theme-choice.txt').exists() else None
changes={}
def add(p,new):
    assert p.resolve().is_relative_to(app.resolve())
    old=p.read_bytes() if p.is_file() else None
    if old!=new:changes[p]=(old,new)
for r in report:
    q=stage/'apps/emulation_wii/themes/curated'/(r['theme']+'.ewt')
    data=q.read_bytes()
    assert sha(data)==r['sha256'] and len(data)==307228 and data[:4]==b'EWT1'
    add(app/'themes/curated'/q.name,data)
backup=app/'frontend.pre-themes-0.8.5.dol'
assert not backup.exists() or sha(backup.read_bytes())==old_hash
add(backup,(app/'frontend.dol').read_bytes())
add(app/'frontend.dol',b)
meta=(app/'meta.xml').read_bytes()
newmeta,n=re.subn(rb'<version>[^<]*</version>',b'<version>0.8.6</version>',meta,count=1)
assert n==1
add(app/'meta.xml',newmeta)
(stage/'apps/emulation_wii/frontend.dol').write_bytes(b)
(stage/'apps/emulation_wii/meta.xml').write_bytes(newmeta)
# Documentation retains fresh actual UI screenshots, not a mockup.
doc=root/'docs/images/themes';doc.mkdir(parents=True,exist_ok=True)
for r in report:
    key=r['theme']
    src=stage/'screenshots'/f'Media-060-{key}.png'
    with Image.open(src) as im:assert im.size==(640,480)
    shutil.copyfile(src,doc/(key+'.png'))
    shutil.copyfile(stage/'preview'/(key+'.png'),doc/(key+'-art.png'))
shutil.copyfile(stage/'screenshots/Media-060-theme-page2-before.png',doc/'menu-page2.png')
font=ImageFont.truetype('C:/Windows/Fonts/NotoSansSC-VF.ttf',26)
headerfont=ImageFont.truetype('C:/Windows/Fonts/NotoSansSC-VF.ttf',32)
sheet=Image.new('RGB',(1360,1120),'#101623');d=ImageDraw.Draw(sheet)
d.text((26,18),'EMULATION WII · v0.8.6   四套原创主题',font=headerfont,fill='#F5F8FF')
for i,r in enumerate(report):
    x=26+(i%2)*668;y=80+(i//2)*520
    d.text((x,y),r['name'],font=font,fill='#F5F8FF')
    with Image.open(doc/(r['theme']+'.png')) as im:sheet.paste(im,(x,y+34))
sheet.save(doc/'four-themes.png',optimize=True)
print('Deploying',len(changes),'paths; preserving selected theme',oldpref,flush=True)
apply(sd,changes,allocation_unit=32768)
assert sha((app/'frontend.dol').read_bytes())==new_hash
assert ((app/'theme-choice.txt').read_bytes() if (app/'theme-choice.txt').exists() else None)==oldpref
assert all(sha((app/'themes/curated'/(r['theme']+'.ewt')).read_bytes())==r['sha256'] for r in report)
print('Verified SD v0.8.6; existing preferences and cores untouched.',flush=True)
