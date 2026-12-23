"""Post hoc common halving on existing private cache only."""
from evaluate import *
from screen import _mass
from tabulate import summarize
def repeat(private,original,dest):
    preflight()
    ledger=json.loads((private/'ledger.json').read_text())
    dest.mkdir(exist_ok=False)
    with (original/'base.csv').open() as f:
        old={(r['key'],int(r['m'])):r for r in csv.DictReader(f)}
    screens=[]
    estimates=[]
    classes=Counter()
    stats=Counter()
    for key,meta in ledger.items():
        guard(118<<20)
        with np.load(private/(key+'.npz'),allow_pickle=False) as inp:
            df=pd.DataFrame({k:inp[k] for k in inp.files})
        assert len(df)==meta['valid']
        freq=df.groupby(['s','e','w'],sort=False).size()
        mult=Counter(map(int,freq))
        classes.update(mult)
        assert all(m%2==0 for m in mult)
        view=df.loc[df.groupby(['s','e','w'],sort=False).cumcount()%2==0]
        assert 2*len(view)==len(df)
        stats['rows']+=len(df)
        stats['kept']+=len(view)
        stats['histories_with_repetition']+=int(len(view)<len(df))
        s,e,w=[view[k].to_numpy() for k in ('s','e','w')]
        C=_mass(e-s,w,int(w.sum()))
        E=_mass(np.maximum(0,e-s-28800000),w,int(w.sum()))
        for m in (15,30):
            guard(96<<20)
            x,r,J,z,a,q,vis=grid(s,e,w,2025,m)
            T,P=int(x.sum()),int(q.sum())
            assert T>0
            row=dict(key=key,op=meta['op'],touch=int(meta['seen']),m=m,treatment='base',
                         rows=len(view),T=T,P=P,C=C,E=E)
            prev=old[key,m]
            assert all(int(prev[k])==2*row[k] for k in ('rows','T','P','C','E'))
            B=clocks(x,z,a,120//m,J,q,C,E,m)
            adj,est=points(x,r,J,480//m,P)
            for method,(field,v) in est.items():
                estimates.append(dict(key=key,m=m,method=method,field=field,score=str(v)))
            B.update(adj)
            for name,(L,U) in B.items():
                truth,den=(E,C) if name.startswith('trusted_') else (P,T)
                assert 0<=L<=truth<=U
                cls=label(L,U,den)
                assert cls in ('?', 'R' if 10*truth>den else 'A')
                row[name+'_L']=L
                row[name+'_U']=U
                row[name]=cls
                if name in ('six','both','flag','exact','stock','reserved','trusted_both','trusted_six'):
                    stats[str(m)+'_changes_'+name]+=int(cls!=prev[name])
            stats[str(m)+'_changes_reference']+=int((10*P>T)!=(10*int(prev['P'])>int(prev['T'])))
            screens.append(row)
    save(dest/'base.csv',screens)
    save(dest/'predictions.csv',estimates)
    summarize(dest,2025)
    assert 2*stats['kept']==stats['rows']==1486056 and sum(k*v for k,v in classes.items())==stats['rows']
    with (dest/'halving.json').open('x') as f:
        json.dump(dict(stats=stats,classes=dict(sorted(classes.items()))),f,indent=2)
    print(stats,guard())
if __name__=='__main__':repeat(*(Path(x) for x in sys.argv[1:]))
