"""Anonymous panel counts and original quota ordering. Standard library only."""
from pathlib import Path
from fractions import Fraction
from collections import defaultdict
import csv,sys,json
def load(p):
    with p.open() as f:return list(csv.DictReader(f))
def save(path,rows):
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def summarize(path,year):
    panel=defaultdict(list)
    for file in ('base.csv','treatments.csv'):
        if not (path/file).exists():continue
        for r in load(path/file):
            for k in ('T','P','C','E','rows','m','touch'):r[k]=int(r[k])
            r['sample']='A' if 10*r['P']<=r['T'] else 'R'
            r['continuous']='A' if 10*r['E']<=r['C'] else 'R'
            panel[r['treatment'],r['m']].append(r)
            if year==2025 and not r['touch']:panel['exclude_prior',r['m']].append(r)
    preds={(p['key'],int(p['m']),p['method']):(p['field'],Fraction(p['score']) if p['method'].startswith('mid_') else float(p['score']))
           for p in load(path/'predictions.csv')}
    coverage=[]
    selective=[]
    for (t,m),group in sorted(panel.items()):
        n=len(group)
        assert n==len(set(r['key'] for r in group))
        base=dict(year=year,treatment=t,m=m,n=n,operators=len(set(r['op'] for r in group)),rows=sum(r['rows'] for r in group),
                  T=sum(r['T'] for r in group),C=sum(r['C'] for r in group))
        for method in ['sample']+[k[:-2] for k in group[0] if k.endswith('_L')]:
            certain=[r for r in group if r[method]!='?']
            def count(g,est,target):
                return sum(r[method]==est and r['continuous']==target for r in g)
            ex='exact' if method=='sample' else 'both'
            match=method.rsplit('_',1)[1] if method.startswith(('physical_','sampled_')) else 'both'
            coverage.append(dict(**base,method=method,settled=len(certain),accepted=sum(r[method]=='A' for r in certain),
                 rejected=sum(r[method]=='R' for r in certain),open=n-len(certain),
                 Tsettled=sum(r['T'] for r in certain),Csettled=sum(r['C'] for r in certain),
                 continuous_FA=count(certain,'A','R'),continuous_FR=count(certain,'R','A'),
                 gain_over_pair=sum(r['both']=='?' for r in certain),
                 loss_vs_pair=sum(r[method]=='?' and r['both']!='?' for r in group),
                 change_vs_inclusive=sum(r[method]!=r[match] for r in group) if method.startswith(('physical_','sampled_')) else ''))
        if t not in ('base','exclude_prior'):continue
        for method in sorted({k for _,mm,k in preds if mm==m}):
            scored=[]
            threshold=Fraction(1,10)
            for r in group:
                f,v=preds[r['key'],m,method]
                scored.append(((r[f]=='?',-abs(v-threshold),r['key']),'A' if v<=threshold else 'R',r))
            scored.sort(key=lambda x:x[0])
            for quota in sorted({(9*n+9)//10,n}):
                cut=scored[:quota]
                ties=int(quota<n and scored[quota-1][0][:2]==scored[quota][0][:2])
                g=sum(s[0] for s,y,r in cut)
                selective.append(dict(**base,method=method,answered=quota,certain=quota-g,guesses=g,ties=ties,
                   accepted=sum(y=='A' for s,y,r in cut),rejected=sum(y=='R' for s,y,r in cut),
                   sample_FA=sum(y=='A' and r['sample']=='R' for s,y,r in cut),
                   sample_FR=sum(y=='R' and r['sample']=='A' for s,y,r in cut),
                   continuous_FA=sum(y=='A' and r['continuous']=='R' for s,y,r in cut),
                   continuous_FR=sum(y=='R' and r['continuous']=='A' for s,y,r in cut),
                   answered_T=sum(r['T'] for s,y,r in cut)))
    save(path/'coverage.csv',coverage)
    save(path/'selective.csv',selective)
    if (path/'stress.csv').exists():
        detail=load(path/'stress.csv')
        table=[]
        for m in [15,30]:
            g=[r for r in detail if int(r['m'])==m]
            v={k:(sum if not k.endswith('_peak') else max)(int(r[k]) for r in g) for k in g[0] if k not in ('key','m')}
            table.append(dict(m=m,**v))
        save(path/'stress-summary.csv',table)
if __name__=='__main__':summarize(Path(sys.argv[1]),int(sys.argv[2]))
