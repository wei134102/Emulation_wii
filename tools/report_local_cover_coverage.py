from import_local_console_covers import *
sd=Path('F:/');app=sd/'apps/emulation_wii'
actual={p.relative_to(sd/'roms').as_posix().casefold() for p,n in scan(sd/'roms') if n>0}
covers={p.relative_to(app/'covers').as_posix().casefold():n for p,n in scan(app/'covers')}
rows=read_catalog(app);stats=defaultdict(Counter);missing=[]
plans={r['rom']:r for r in csv.DictReader((REPORT/'manifest.tsv').open(encoding='utf8'),delimiter='\t')}
for r in rows:
    sys,title,*_,rel,status=r
    if rel.casefold() not in actual:continue
    if covers.get((rel+'.gx').casefold())==SIZE:stats[sys]['covered']+=1
    else:
        stats[sys]['missing']+=1
        q=plans.get(rel,{})
        missing.append((sys,rel,title,q.get('state',''),q.get('art','')))
with (REPORT/'missing.tsv').open('w',encoding='utf8',newline='') as f:
    w=csv.writer(f,delimiter='\t');w.writerow(['system','rom','title','match_state','source']);w.writerows(missing)
total=Counter()
for sys,c in sorted(stats.items()):print(sys,dict(c));total.update(c)
print('TOTAL',dict(total))