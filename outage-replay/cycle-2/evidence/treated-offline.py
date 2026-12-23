"""Verify the 28 sampled treatment objectives using anonymous active, age and target counts."""
from treated import *
import hashlib
def main(mode,projection_dir,dest,cache=None):
    assert mode in ('project','check')
    if mode=='project':
        projection_dir.mkdir(exist_ok=False)
        ledger=json.loads((cache/'ledger.json').read_text())
    table=root/'revision/paired-repair/transfer/run24-01/treatments.csv'
    assert hashlib.sha256(table.read_bytes()).hexdigest()=='c849cdf83b9959762dda1362c7f2e7ed03ebd4498ea7938b74947ba04ed139d9'
    saved=set();output=[];head=Counter();fixed=Counter();wrong=Counter()
    for r in csv.DictReader(table.open()):
        t=r['treatment'];m=int(r['m']);key=r['key']
        if t not in ('clean_rows','single_end','collapse'):continue
        for arm in ('six','both'):
            head[t,m,arm]+=1
            if r[arm]!='?':
                fixed[t,m,arm]+=1
                continue
            guard(100<<20)
            name=f'{t}-{m}-{key}'
            fp=projection_dir/(name+'.npz')
            if mode=='project' and name not in saved:
                with np.load(cache/(key+'.npz'),allow_pickle=False) as inp:
                    df=pd.DataFrame({k:inp[k] for k in inp.files})
                view=dict(treatments(df,ledger[key]['clean']))[t]
                s,e,w=[view[f].to_numpy() for f in ('s','e','w')]
                C=sum(int(i)*int(a) for i,a in zip(e-s,w))
                E=sum(max(0,int(i)-28800000)*int(a) for i,a in zip(e-s,w))
                x,_,J,V,W,q,_=grid(s,e,w,2024,m)
                assert (len(view),C,E)==tuple(int(r[i]) for i in ('rows','C','E'))
                np.savez_compressed(fp,x=x,V=V,W=W,q=q)
            saved.add(name)
            with np.load(fp,allow_pickle=False) as f:
                x,V,W,q=[f[v] for v in ('x','V','W','q')]
            J=366*1440//m
            assert all(a.dtype==np.int64 and a.shape==x.shape for a in (x,V,W,q))
            assert np.all((x>=V)&(V>=q)&(q>=W)&(W>=0))
            T,P=int(x.sum()),int(q.sum())
            assert (T,P)==(int(r['T']),int(r['P']))
            g=360//m;d=120//m
            if arm=='six':L,U=six(x,V,J,g,d,dest/(name+'.npz'),'check')
            else:L,U=pair(x,V,W,J,g,d,dest/(name+'.json.gz'),'check')
            assert int(r[arm+'_L'])<=L<=P<=U<=int(r[arm+'_U'])
            label='A' if 10*U<=T else 'R' if 10*L>T else '?'
            elapsed='A' if 10*int(r['E'])<=int(r['C']) else 'R'
            if label!='?':
                fixed[t,m,arm]+=1
                wrong[t,m,arm]+=label!=elapsed
            output.append(' '.join(map(str,('result',t,m,key,arm,T,P,L,U,label,elapsed))))
    assert len(output)==28 and len(saved)==22
    for k,v in sorted(head.items()):output.append(' '.join(map(str,('total',*k,v,fixed[k],'new reversals',wrong[k]))))
    assert output==[l for l in (dest.parent/'treated-check-01.log').read_text().splitlines() if l.startswith(('result ','total '))]
    print('\n'.join(output))
    guard()
if __name__=='__main__':main(sys.argv[1],*[Path(x) for x in sys.argv[2:]])
