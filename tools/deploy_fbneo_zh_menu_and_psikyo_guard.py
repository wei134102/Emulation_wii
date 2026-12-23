
from pathlib import Path
import hashlib,os,shutil,csv,struct
sd=Path('F:/');assert (sd/'Emulation-Wii-Arcade-Test.txt').is_file()
app=sd/'apps/emulation_wii'
root=Path('E:/code/wii/FBNeo-PGM-Wii/release/other-wii/zh-menu')
orig=Path('E:/code/wii/FBNeo-PGM-Wii/release/fbneo-other-wii/apps/emulation_wii/cores')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def install(source,target):
    target.parent.mkdir(parents=True,exist_ok=True)
    t=target.with_name(target.name+'.zh.tmp');shutil.copy2(source,t)
    assert sha(t)==sha(source);os.replace(t,target);assert sha(target)==sha(source)
report=[]
for name in ('konami','sega','cave_toaplan','taito_dataeast','classic','other90s'):
    group='fbneo_'+name;src=root/group;dst=app/'cores'/group
    old=dst/'boot.dol';new=src/'boot.dol'
    assert sha(old)==sha(orig/group/'boot.dol'),group
    b=new.read_bytes()
    assert 256<=len(b)<=16*1024**2
    a,n=struct.unpack_from('>2I',b,216);assert a+n<=0x81800000
    assert '主菜单'.encode('utf8') in b and '加载' .encode('utf8') in b
    assert set((src/'drivers.txt').read_text().splitlines())==set((dst/'drivers.txt').read_text().splitlines())
    cfg=(dst/'retroarch.cfg').read_text(encoding='utf8')
    assert 'user_language = "12"' in cfg and 'assets_directory = "sd:/apps/emulation_wii/cores/'+group+'/assets"' in cfg
    for f in (src/'assets').rglob('*'):
        if not f.is_file():continue
        target=dst/f.relative_to(src)
        if target.exists():assert sha(target)==sha(f),target
        else:install(f,target)
    install(new,old)
    report.append((group,len(b),sha(old),'menu_zh','preserved config'))
    print(*report[-1],flush=True)
# Guard the exact verified localized Psikyo binary without changing config or game assets.
dst=app/'cores/fbneo_psikyo/boot.dol'
guard=Path('E:/code/wii/Emulation_wii/build/psikyo-xfb-guard/boot.dol')
assert sha(dst)=='bfdc43c7d4fe6023fa63c76ee43e0f39d9d92a2d9687e45c4f7904dd9a793dd6'
assert sha(guard)=='433e37e39aba989de6a94617f880dfcaccbb30382884095321590369e093e409'
install(guard,dst)
report.append(('fbneo_psikyo',dst.stat().st_size,sha(dst),'xfb_allocation_guard','preserved config'))
assert '3\tpsikyo/s1945iii.zip' in (app/'arcade-status.tsv').read_text(encoding='utf8')
assert sha(app/'frontend.dol')=='e54816d38bac66252e0667a981fd011b3adbe18f66ac1fe85c36b8d332435185'
with (root/'sd-deployment.tsv').open('w',encoding='utf8',newline='') as f:
    w=csv.writer(f,delimiter='\t');w.writerow(('core','bytes','sha256','change','config'));w.writerows(report)
print('All six Chinese cores and Psikyo guard verified on SD',flush=True)
