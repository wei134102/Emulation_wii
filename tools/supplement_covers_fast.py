"""Match remaining covers using local playlist aliases and already recorded ROM SHA256."""
from import_local_console_covers import REPORT,sources,idx,pick,fold,norm
from supplement_local_console_covers import sets,exts,local_file,candidate
from pathlib import Path
from collections import defaultdict,Counter
from concurrent.futures import ThreadPoolExecutor
import csv,json,hashlib,re,zipfile
root=Path('G:/retroarch')
pack=Path('H:/Emulation-Wii-Expansion-20261223')
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    path=REPORT/'manifest.tsv'
    with path.open(encoding='utf8',newline='') as f:
        rd=csv.DictReader(f,delimiter='\t');fields=rd.fieldnames;rows=list(rd)
    with (pack/'roms.tsv').open(encoding='utf-8-sig',newline='') as f:
        local={Path(r['destination']).relative_to(pack/'roms').as_posix():r for r in csv.DictReader(f,delimiter='\t')}
    totals=Counter();sha_cache={}
    for sys in sets:
        target=[r for r in rows if r['system']==sys and r['state'] in ('missing','ambiguous')]
        if not target:continue
        exact,normal=idx(sources[sys])
        identities=defaultdict(list);byname=defaultdict(list)
        for r in target:
            p=Path(r['rom'])
            for n in {norm(p.stem),norm(r['title'])}:byname[n].append(r)
            if p.suffix.lower()!='.zip' and r['rom'] in local:
                meta=local[r['rom']];identities[(int(meta['bytes']),meta['sha256'].lower())].append(r)
        sizes={n for n,h in identities}
        work={}
        for stem in sets[sys]:
            for folder in ('playlists','playlists0','playlists1'):
                fp=root/folder/(stem+'.lpl')
                if not fp.is_file():continue
                try:items=json.loads(fp.read_text(encoding='utf-8-sig')).get('items',[])
                except (OSError,ValueError):continue
                for item in items:
                    s=item.get('path','');label=item.get('label','')
                    p=Path(s);name=p.stem
                    if p.suffix.lower() not in exts[sys] and p.suffix.lower()!='.zip':continue
                    art=candidate(exact,normal,label,name,re.sub(r'^\d{3}\s+','',label))
                    if not art:continue
                    for alias in {norm(name),norm(label),norm(re.sub(r'^\d{3}\s+','',label))}:
                        if len(byname.get(alias,[]))==1:
                            r=byname[alias][0]
                            if r['state']!='matched':
                                r.update(state='matched',method='exact local playlist name',art=str(art));totals[sys]+=1
                    if sizes and p.suffix.lower() in exts[sys]:
                        q=local_file(s)
                        if q and q.stat().st_size in sizes:work.setdefault(q,set()).add(art)
        def hash_one(q):
            try:return q,q.stat().st_size,digest(q)
            except OSError:return q,0,''
        if work:
            with ThreadPoolExecutor(max_workers=4) as pool:
                for q,n,h in pool.map(hash_one,work):
                    rr=identities.get((n,h),[])
                    if not rr:continue
                    aa=work[q]
                    if len(aa)!=1:continue
                    for r in rr:
                        if r['state']!='matched':
                            r.update(state='matched',method='local playlist identical SHA256',art=str(next(iter(aa))));totals[sys]+=1
        # Checkpoint each platform so progress survives interruption.
        with path.open('w',encoding='utf8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=fields,delimiter='\t');w.writeheader();w.writerows(rows)
        print(sys,'additional box covers',totals[sys],flush=True)
    print('Additional',sum(totals.values()),dict(Counter(r['state'] for r in rows)),flush=True)
if __name__=='__main__':main()