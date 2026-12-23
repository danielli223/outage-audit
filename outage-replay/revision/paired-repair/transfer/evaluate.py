"""Post-review transfer. No tuning or outcome-dependent changes to cohorts."""
import sys,csv,json,gzip
from pathlib import Path
from collections import Counter
from receiver import *
from witness import check
import pandas as pd
from screen import _mass

def save(path,rows):
    if not rows:return
    with path.open('x',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def controls():
    ref={}
    with gzip.open(S/'results/run/records.jsonl.gz') as f:
        for line in f:
            r=json.loads(line)
            if r['variant'] in ('base','m30','clean_rows','single_end','collapse','collapse_order'):
                ref[r['key'],r['variant']]=(r['rows'],r['T'],r['P']['8'],r['C'],r['E'])
    return ref

def treatments(df,clean):
    yield 'base',df
    if 'order' not in df.columns:return
    if clean:yield 'clean_rows',df
    for name,cols in [('collapse',['s','e','w']),('collapse_order',['s','e','w','order'])]:
        drop=df.duplicated(cols).to_numpy()
        if name=='collapse_order':drop&=df.order.to_numpy()>0
        yield name,df[~drop]
    multi=df.groupby('order',sort=False)['e'].transform('nunique')>1
    yield 'single_end',df[~(multi&(df.order!=0))]

def run(year,private,dest):
    preflight()
    dest.mkdir(exist_ok=False)
    data=json.loads((private/'ledger.json').read_text())
    prior=controls() if year==2024 else {}
    values=[]
    labels=[]
    probes=[]
    marks=[]
    zeroes=[]
    for i,(key,meta) in enumerate(data.items(),1):
        guard(112<<20)
        with np.load(private/(key+'.npz'),allow_pickle=False) as inp:
            df=pd.DataFrame({k:inp[k] for k in inp.files})
        assert len(df)==meta['valid']
        for treatment,view in treatments(df,meta['clean']):
            s,e,w=[view[f].to_numpy() for f in ('s','e','w')]
            C=_mass(e-s,w,int(w.sum()))
            E=_mass(np.maximum(0,e-s-28800000),w,int(w.sum()))
            for m in (15,30):
                guard(90<<20)
                x,r,J,z,a,q,vis=grid(s,e,w,year,m)
                T,P=int(x.sum()),int(q.sum())
                u=m*60000
                b=480//m
                h=120//m
                if year==2024 and (m==15 or treatment=='base'):
                    tag=treatment if m==15 else 'm30'
                    assert prior[key,tag]==(len(view),T,P,C,E)
                if not T:
                    zeroes.append(dict(key=key,treatment=treatment,m=m,C=C))
                    continue
                assert C>0 and int((np.maximum(0,vis[2]-vis[1]-b)*vis[3]).sum())==P
                row=dict(key=key,op=meta['op'],touch=int(meta['seen']),m=m,treatment=treatment,
                         rows=len(view),T=T,P=P,C=C,E=E)
                true='A' if 10*P<=T else 'R'
                continuous='A' if 10*E<=C else 'R'
                result=clocks(x,z,a,h,J,q,C,E,m)
                if treatment=='base':
                    adj,est=points(x,r,J,b,P)
                    result.update(adj)
                    for method,(field,v) in est.items():
                        # For midpoints save exact numerator via adjacent bounds.
                        labels.append(dict(key=key,m=m,method=method,field=field,score=str(v)))
                    if year==2024:
                        stress_result=stress(x,z,a,h,J,q,vis,m)
                        counts=dict(key=key,m=m)
                        for name,p in stress_result.items():
                            if isinstance(p,tuple):
                                result[name]=p
                            else:
                                counts[name]=p
                        marks.append(counts)
                for name,(L,U) in result.items():
                    trusted=name.startswith('trusted_')
                    ref,den=(E,C) if trusted else (P,T)
                    assert 0<=L<=ref<=U
                    cls=label(L,U,den)
                    assert cls in ('?',continuous if trusted else true)
                    row[name+'_L']=L
                    row[name+'_U']=U
                    row[name]=cls
                values.append(row)
                if year==2024 and key in ('K0048','K0103','K0153'):
                    for arow in check(key,m,x,r,J,vis,T,P,row['both']):
                        probes.append(dict(key=key,m=m,treatment=treatment,**arow))
        if i%40==0:print('completed',i,len(values),guard(),flush=True)
    assert len(values)>0
    save(dest/'base.csv',[v for v in values if v['treatment']=='base'])
    save(dest/'treatments.csv',[v for v in values if v['treatment']!='base'])
    save(dest/'predictions.csv',labels)
    save(dest/'stress.csv',marks)
    save(dest/'probes.csv',probes)
    save(dest/'zero.csv',zeroes)
    print('done',year,len(data),len(values),len(labels),len(zeroes),guard())

if __name__=='__main__':
    run(int(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
