"""Small certificate checker for single-age abstentions. The solve option is unnecessary for verification."""
from six_witness import *
def problem(x,V,J,g,d):
    q=np.maximum(0,np.diff(V,prepend=0));S=x-V
    R=S-occupied(q,g)
    U=V-q
    U[:g]=0;U[J+g+1:]=0
    if J<len(x):U[J+1:]=np.minimum(U[J+1:],-np.diff(S[J:])-q[J+1:])
    assert min(R.min(),U.min())>=0
    for j in np.flatnonzero(U):
        if not R[j-g:j].min():U[j]=0
    due=np.maximum(0,V-recent(q,d))
    return q,R,U,due
def solve(R,U,due,g,d):
    import warnings
    from scipy.optimize import linprog,OptimizeWarning
    from scipy import sparse
    a=np.zeros_like(U);y=np.ones_like(U);z=np.zeros_like(U)
    pos=np.flatnonzero(U)
    groups=np.split(pos,np.flatnonzero(np.diff(pos)>=g)+1)
    blocks=[];current=[]
    for v in groups:
        assert 0<len(v)<=150
        if sum(map(len,current))+len(v)>400:
            blocks.append(np.concatenate(current));current=[]
        current.append(v)
    if current:blocks.append(np.concatenate(current))
    for j in blocks:
        guard(72<<20)
        # Rows of B record young capacity, rows of A recent age entries.
        def design(offset):
            b=(j[:,None]+offset)
            i=np.repeat(np.arange(len(j)),len(offset))
            yes=b.ravel()<len(U)
            t,r=np.unique(b.ravel()[yes],return_inverse=True)
            return t,sparse.csr_matrix((np.ones(len(r)),(r,i[yes])),shape=(len(t),len(j)))
        p,B=design(np.arange(-g,0));t,A=design(np.arange(d))
        mat=sparse.bmat([[B,None],[-A,-sparse.eye(len(t))]],format='csr')
        assert mat.shape[0]<17500 and mat.nnz<=20000
        bounds=[(0,int(cap)) for cap in U[j]]+[(0,None)]*len(t)
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore',category=OptimizeWarning)
            res=linprog(np.r_[np.zeros(len(j)),np.ones(len(t))],mat,np.r_[R[p],-due[t]],bounds=bounds,method='highs-ds',options={'threads':1,'time_limit':1.25,'parallel':False})
        assert res.success,res.message
        a[j]=np.rint(res.x[:len(j)]).astype('i8')
        prices=np.rint(-res.ineqlin.marginals).astype('i8')
        z[p]=prices[:len(p)];y[t]=prices[len(p):]
    return a,y,z
def execute():
    mode=sys.argv[1];path=Path(sys.argv[2])
    assert mode in ('solve','check')
    if mode=='solve':path.mkdir(exist_ok=False)
    totals=Counter()
    for year in (24,25):
        for r in csv.DictReader((root/f'revision/paired-repair/transfer/run{year}-01/base.csv').open()):
            if r['six']!='?':continue
            guard(48<<20)
            key=r['key'];m=int(r['m']);k=m//15;g=360//m;d=120//m
            with np.load(here/f'ticks-01/{year}/{key}.npz',allow_pickle=False) as h:s,e,w,o,c=h['data'].astype('i8')
            J=(366 if year==24 else 365)*1440//m
            e=(e+k-1)//k;s=(s+k-1)//k
            n=max(J,int(e.max()))
            raw=(s,e,w*c)
            x=profile(raw,n);V=profile(raw,n,g)
            T=int(x.sum());p=int(profile(raw,n,g+d).sum())
            assert (T,p)==(int(r['T']),int(r['P']))
            q,R,U,due=problem(x,V,J,g,d)
            file=path/(f'{year}-{m}-{key}.npz')
            if mode=='solve':
                a,y,z=solve(R,U,due,g,d)
                np.savez_compressed(file,a=a,y=y,z=z)
            with np.load(file,allow_pickle=False) as f:a,y,z=[f[v] for v in ('a','y','z')]
            assert all(arr.dtype==np.int64 and arr.shape==x.shape for arr in (a,y,z))
            assert (a>=0).all() and (a<=U).all() and (occupied(a,g)<=R).all()
            assert y.min()>=0 and y.max()<=1 and z.min()>=0 and z.max()<=d
            dual=sum(int(v)*int(demand) for v,demand in zip(y,due))-sum(int(v)*int(cap) for v,cap in zip(z,R))
            for j in np.flatnonzero(U):
                price=max(0,sum(map(int,y[j:j+d]))-sum(map(int,z[j-g:j])))
                dual-=int(U[j])*price
            lo=int(np.maximum(0,due-recent(a,d)).sum())
            assert dual==lo,(year,m,key,dual,lo)
            _,lower=build(x,V,q+a,J,g,d,False)
            _,upper=build(x,V,q,J,g,d,True)
            assert lower==lo and int(r['six_L'])<=lo<=p<=upper==int(r['six_U'])
            decision='A' if 10*upper<=T else 'R' if 10*lo>T else '?'
            print(year,m,key,T,p,int(r['six_L']),lower,upper,decision,flush=True)
            totals[year,m,decision]+=1
    assert sum(totals.values())==16
    print('Verified both endpoints of 16 six-hour inputs.',sorted(totals.items()))
    guard()
if __name__=='__main__':execute()
