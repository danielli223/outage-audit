"""Shifted-lag certificate checker for single-age abstentions. The solve option is unnecessary for verification."""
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
        assert 0<len(v)<=180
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
