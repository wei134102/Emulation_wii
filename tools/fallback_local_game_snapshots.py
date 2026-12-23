"""For games lacking a matched box cover, select only exact local screenshots as fallback."""
from import_local_console_covers import REPORT,G,sources,scan,pick,fold,norm,aliases,EXT
from supplement_local_console_covers import sets,local_file,exts
from collections import defaultdict,Counter
from pathlib import Path
import csv,json,re,zipfile
pack=Path('H:/Emulation-Wii-Expansion-20261223/roms')
root=Path('G:/retroarch')
def key(s):
    return norm(re.sub(r'^\d{2,3}\s+(?=\D)','',s))
def main():
    path=REPORT/'manifest.name-only.tsv'
    with path.open(encoding='utf8',newline='') as f:
        read=csv.DictReader(f,delimiter='\t');fields=read.fieldnames;rows=list(read)
    result=[];counts=Counter()
    for sys in sets:
        target=[r for r in rows if r['system']==sys and r['state'] in ('missing','ambiguous')]
        if not target:continue
        # Existing boxart roots determine exact known system group names.
        roots=list(dict.fromkeys(p.parent/'Named_Snaps' for p in sources.get(sys,[]) if p.name=='Named_Boxarts' and p.is_relative_to(G)))
        exact=defaultdict(list);normal=defaultdict(list)
        for rank,d in enumerate(roots):
            if not d.is_dir():continue
            for p,n in scan(d):
                if p.suffix.casefold() not in EXT or not 0<n<=16*1024*1024:continue
                for a in aliases(p):
                    exact[a].append((rank,p));normal[key(a)].append((rank,p))
        # Playlist-provided aliases link labels and ROM basename without guessing.
        labels=defaultdict(set)
        for stem in sets[sys]:
            for folder in ('playlists','playlists0','playlists1'):
                path=root/folder/(stem+'.lpl')
                if not path.is_file():continue
                try:items=json.loads(path.read_text(encoding='utf-8-sig')).get('items',[])
                except (OSError,ValueError):continue
                for item in items:
                    p=Path(item.get('path',''));label=item.get('label','')
                    if p.suffix.lower() not in exts[sys] and p.suffix.lower()!='.zip':continue
                    if label:labels[key(p.stem)].add(label)
        targetcounts=Counter(key(Path(r['rom']).stem) for r in target)
        for r in target:
            p=Path(r['rom']);names=[p.name,p.stem,r['title']]
            for n in list(names):
                found=labels.get(key(n))
                if found and len(found)==1:names.extend(found)
            chosen=None
            for n in names:
                chosen,state=pick(exact.get(fold(n)))
                if state=='matched':break
            if not chosen and targetcounts[key(p.stem)]==1:
                for n in names:
                    chosen,state=pick(normal.get(key(n)))
                    if state=='matched':break
            if chosen:
                row=dict(r);row.update(state='matched',method='local screenshot fallback',art=str(chosen))
                result.append(row);counts[sys]+=1
        print(sys,'snapshot fallback candidates',counts[sys],flush=True)
    with (REPORT/'snapshot-fallback.tsv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,delimiter='\t');w.writeheader();w.writerows(result)
    print('Fallback candidates',sum(counts.values()),flush=True)
if __name__=='__main__':main()