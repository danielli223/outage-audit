"""Observed sampled error versus deferral. No cost parameters have been fitted."""
from pathlib import Path
from fractions import Fraction as F
import sys,csv
from collections import Counter
base=Path(__file__).resolve().parent
def records(path): return list(csv.DictReader(path.open()))
scores=records(base/'correction-01/detail.csv')
old=records(base/'correction-01/summary.csv')
out=[]
for y,m in [('24','15'),('24','30'),('25','15'),('25','30')]:
    panel={r['key']:r for r in records(base.parents[1]/f'revision/paired-repair/transfer/run{y}-01/base.csv') if r['m']==m}
    N=len(panel)
    count={f:sum(r[f]!='?' for r in panel.values()) for f in ('stock','flag','exact')}
    for method,field in [('net_uniform','stock'),('mid_flag','flag'),('mid_exact','exact')]:
        for adjustment in ('0','1'):
            rows=[r for r in scores if (r['year'],r['grid'],r['method'],r['adjust'])==(y,m,method,adjustment)]
            assert len(rows)==len({r['key'] for r in rows})==N
            assert sum(int(v['certain']) for v in rows)==count[field]
            assert rows==sorted(rows,key=lambda r:(-int(r['certain']),-abs(F(r['score'])-F(1,10)),r['key']))
            for j,r in enumerate(rows):
                t=panel[r['key']];truth='A' if 10*int(t['P'])<=int(t['T']) else 'R'
                assert j+1==int(r['rank'])
                assert (truth!=r['vote'])==bool(int(r['error']))
                if j<count[field]:assert t[field]==r['vote']==truth
            for n in sorted(set(count.values())|{(9*N+9)//10,N}):
                if n<count[field]:continue
                take=rows[:n];z=Counter(r['vote'] for r in take if int(r['error']))
                FA,FR=z['A'],z['R']
                CA=sum(r['vote']=='A' for r in take)
                p=n-count[field]
                if n in ((9*N+9)//10,N):
                    a=next(r for r in old if (r['year'],r['grid'],r['method'],r['adjusted'],int(r['quota']))==(y,m,method,adjustment,n))
                    assert [FA,FR]==[int(a[i]) for i in ('FA','FR')]
                out.append(dict(year=y,minutes=m,method=method,adjusted=adjustment,available=n,accept=CA,reject=n-CA,defer=N-n,FA=FA,FR=FR,guesses=p,tie_equal=str(F(p,FA+FR)) if FA+FR else ('infinite' if p else '-'),loss_FA10_FR1=N-n+10*FA+FR,loss_FA1_FR10=N-n+FA+10*FR))
with open(sys.argv[1],'x') as f:
    w=csv.DictWriter(f,fieldnames=out[0],lineterminator='\n');w.writeheader();w.writerows(out)
