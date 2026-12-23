"""Post hoc checks for the same three older treatments. Preserve sufficient counts."""
from six_witness import *
from six_exact import problem, solve as solve_six
import json, gzip
sys.path.insert(0,str(root/'revision/paired-repair/exact'))
from verify import check
sys.path.insert(0,str(root/'revision/paired-repair/transfer'))
from evaluate import treatments
from receiver import grid
import pandas as pd

def six(x,V,J,g,d,file,mode):
    q,R,U,due=problem(x,V,J,g,d)
    if mode=='solve':
        a,y,z=solve_six(R,U,due,g,d)
        np.savez_compressed(file,a=a,y=y,z=z)
    with np.load(file,allow_pickle=False) as f:a,y,z=[f[v] for v in ('a','y','z')]
    assert all(arr.dtype==np.int64 and arr.shape==x.shape for arr in (a,y,z))
    assert (a>=0).all() and (a<=U).all() and (occupied(a,g)<=R).all()
    assert y.min()>=0 and y.max()<=1 and z.min()>=0 and z.max()<=d
    dual=sum(int(v)*int(t) for v,t in zip(y,due))-sum(int(v)*int(t) for v,t in zip(z,R))
    for j in np.flatnonzero(U):
        dual-=int(U[j])*max(0,sum(map(int,y[j:j+d]))-sum(map(int,z[j-g:j])))
    lo=int(np.maximum(0,due-recent(a,d)).sum())
    _,lower=build(x,V,q+a,J,g,d,False)
    _,upper=build(x,V,q,J,g,d,True)
    assert lower==dual==lo
    return lower,upper

def pair(x,z,b,J,g,d,path,mode):
    if mode=='solve':
        import joint as jnt
        fixed,cap,mid=jnt.peel(x,{6:z,12:b},g,J)
        I,E=jnt.intervals(cap,mid,g,J)
        biggest=max((v-u for u,v in jnt.components(I,E,g)),default=0)
        print('size',path.name,len(I),biggest,flush=True)
        assert biggest<=18000
        record={}
        for endpoint,sign in [('L',1),('U',-1)]:
            parts=[]
            for a0,b0 in jnt.components(I,E,g):
                guard(160<<20)
                i,j=I[a0:b0],E[a0:b0]
                mat=jnt.build(i,j,cap,mid,g,J)
                parts.append(jnt.solve(i,j,cap,mid,g,J,mat,sign,d));del mat
            sol=jnt.combine(parts,cap,mid,g,J)
            assert 'opt' in sol,sol
            sol['total']=sol['opt']+sum((e-s-g-d)*c for s,e,c in fixed)
            record[endpoint]=sol
        with gzip.open(path,'xt') as f:json.dump(record,f,separators=(',',':'))
    with gzip.open(path,'rt') as f:record=json.load(f)
    for endpoint,sign in [('L',1),('U',-1)]:
        guard(80<<20)
        check(record[endpoint],x.tolist(),z.tolist(),b.tolist(),g,J,d,sign)
    return record['L']['total'],record['U']['total']

def run(mode,dest,cache):
    assert mode in ('solve','check')
    if mode=='solve':dest.mkdir(exist_ok=False)
    ledger=json.loads((cache/'ledger.json').read_text())
    fixed=Counter();seen=Counter();head=Counter();wrong=Counter()
    for r in csv.DictReader((root/'revision/paired-repair/transfer/run24-01/treatments.csv').open()):
        t=r['treatment'];m=int(r['m']);key=r['key']
        if t not in ('clean_rows','single_end','collapse'):continue
        for arm in ('six','both'):
            head[t,m,arm]+=1
            if r[arm]!='?':
                fixed[t,m,arm]+=1
                continue
            guard(100<<20)
            seen[arm]+=1
            with np.load(cache/(key+'.npz'),allow_pickle=False) as inp:
                df=pd.DataFrame({k:inp[k] for k in inp.files})
            view=dict(treatments(df,ledger[key]['clean']))[t]
            s,e,w=[view[f].to_numpy() for f in ('s','e','w')]
            C=sum(int(i)*int(a) for i,a in zip(e-s,w))
            E=sum(max(0,int(i)-28800000)*int(a) for i,a in zip(e-s,w))
            x,_,J,V,W,q,_=grid(s,e,w,2024,m)
            T,P=int(x.sum()),int(q.sum())
            assert (len(view),T,P,C,E)==tuple(int(r[i]) for i in ('rows','T','P','C','E'))
            g=360//m;d=120//m;name=f'{t}-{m}-{key}'
            if arm=='six':L,U=six(x,V,J,g,d,dest/(name+'.npz'),mode)
            else:L,U=pair(x,V,W,J,g,d,dest/(name+'.json.gz'),mode)
            assert int(r[arm+'_L'])<=L<=P<=U<=int(r[arm+'_U'])
            label='A' if 10*U<=T else 'R' if 10*L>T else '?'
            elapsed='A' if 10*E<=C else 'R'
            if label!='?':
                fixed[t,m,arm]+=1
                wrong[t,m,arm]+=label!=elapsed
            print('result',t,m,key,arm,T,P,L,U,label,elapsed,flush=True)
    assert seen=={'six':22,'both':6}
    for k,v in sorted(head.items()):print('total',*k,v,fixed[k],'new reversals',wrong[k])
    print(guard())
if __name__=='__main__':run(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]))
