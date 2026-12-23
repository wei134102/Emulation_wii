
from pathlib import Path
import csv,os,re,shutil,hashlib
root=Path('E:/code/wii/Emulation_wii');out=root/'build/fbneo-cn-titles-20261223'
app=Path('F:/apps/emulation_wii');assert (app.parent.parent/'Emulation-Wii-Arcade-Test.txt').is_file()
targets={r['path'] for r in csv.DictReader((out/'titles.tsv').open(encoding='utf8'),delimiter='\t')}
assert len(targets)==100
def write_atomic(p,data):
    t=p.with_name(p.name+'.cn.tmp');t.write_bytes(data);assert data==t.read_bytes();os.replace(t,p);assert p.read_bytes()==data
for name in ('catalog.tsv','scan-cache-v2.tsv'):
    p=app/name;old=p.read_bytes();new=(out/name).read_bytes()
    a=old.decode('utf8').splitlines();b=new.decode('utf8').splitlines()
    assert a[0]==b[0] and len(a)==len(b)
    n=0
    for x,y in zip(a[1:],b[1:]):
        xx=x.split('\t');yy=y.split('\t')
        assert xx[7]==yy[7] and xx[0]==yy[0]
        if xx[7] in targets:
            assert re.search('[\u3400-\u9fff]',yy[1])
            assert xx[2]==yy[2] # keep original edition
            if len(xx)==9 and xx[7]!='psikyo/s1945iii.zip':assert xx[8]==yy[8]
            n+=1
        else:assert x==y
    assert n==100
    backup=out/(name+'.pre-cn');backup.write_bytes(old)
    write_atomic(p,new)
    print(name,'100 names updated; other rows unchanged')
marks=app/'arcade-status.tsv'
old=marks.read_bytes();lines=old.decode('utf8').splitlines();assert lines[0]=='EWARCADE1'
m={x.split('\t',1)[1]:x.split('\t',1)[0] for x in lines[1:] if x}
assert len(m)==len(lines)-1
m['psikyo/s1945iii.zip']='3'
(out/'arcade-status.pre-s1945iii.tsv').write_bytes(old)
write_atomic(marks,('EWARCADE1\n'+''.join(f'{v}\t{k}\n' for k,v in sorted(m.items()))).encode('utf8'))
# Previous font already covers every translated display name, so leave it byte-identical.
assert hashlib.sha256((app/'font.ttf').read_bytes()).digest()==hashlib.sha256((out/'font.ttf').read_bytes()).digest()
# Persist independent CV1000 titles as documentation, not as launchable entries.
cv=dict(akatana='赤刀',ddpdfk='怒首领蜂 大复活',ddpsdoj='怒首领蜂 最大往生',deathsml='死亡微笑',dfkbl='怒首领蜂 大复活 黑版',dsmbl='死亡微笑 黑标版',espgal2='长空超翼神2',futari15='虫姬二人 1.5',futaribl='虫姬二人 黑版',ibara='铸蔷薇',ibarablk='铸蔷薇 黑版',mmpork='肉肉猪',mushisam='虫姬',pinkswts='粉红甜心')
with (out/'cv1000-cn-not-playable.tsv').open('w',encoding='utf8',newline='') as f:
    w=csv.writer(f,delimiter='\t');w.writerow(('rom','display_title','status'));w.writerows([(n+'.zip',t,'not-available-on-Wii-yet') for n,t in cv.items()])
print('s1945iii issue recorded; other marks preserved; font unchanged',flush=True)
