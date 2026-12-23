"""Exploratory joint optimization on full histories selected by the prior open test."""
from pathlib import Path
import sys, csv, json, math, warnings
from collections import deque,Counter
from fractions import Fraction
root=Path(__file__).resolve().parents[2]
age=root/'repair/age'
sys.path.insert(0,str(age))
from limits import preflight,guard
preflight()
from decode import histories
import numpy as np
import scipy
from scipy.optimize import linprog, OptimizeWarning
from scipy.sparse import coo_matrix

def cases():
    with (root/'repair-7/continuous.csv').open() as f:
        return {r['key']+'_'+r['m']:r for r in csv.DictReader(f)
                if r['ages']=='both' and r['shift']=='?'}

def peel(x,a,g,J):
    # End a unit of a younger run just when it would enter A12 if a
    # departing A12 unit can be extended instead. Keep only net rises.
    z=a[6]
    w=a[12]
    delta=np.diff(np.r_[0,w,0])
    q=deque()
    forced=[]
    for i in np.flatnonzero(delta).tolist():
        c=int(delta[i])
        if c>0:
            assert 0<=i-2*g<=J
            q.append([i-2*g,c])
        while c<0:
            part=min(q[0][1],-c)
            forced.append([q[0][0],i,part])
            c+=part
            q[0][1]-=part
            if not q[0][1]:q.popleft()
    assert not q
    cap=x-z
    mid=z-w
    for s,e,c in forced:
        cap[s:s+g]-=c
        mid[s+g:s+2*g]-=c
    assert min(cap.min(),mid.min())>=0 and not mid[:g].any()
    return forced,cap,mid

def intervals(cap,mid,g,J):
    # Every remaining six-hour entrant starts at i-g. Its stay in
    # the medium band lasts 1..g ticks. Exclude zero-capacity prefixes.
    pos=np.flatnonzero(mid)
    zeros=np.r_[0,(cap==0).cumsum()]
    eligible=pos[(pos<=J+g)&(zeros[pos]==zeros[pos-g])]
    stops=np.minimum(np.searchsorted(np.flatnonzero(np.r_[mid==0,True]),eligible),len(mid))
    end=np.flatnonzero(np.r_[mid==0,True])[stops]
    widths=np.minimum(g,end-eligible)
    I=np.repeat(eligible,widths)
    E=I+np.arange(len(I))-np.repeat(np.cumsum(widths)-widths,widths)+1
    assert np.all((E>I)&(E-I<=g))
    return I,E

def complete(cap,mid,g,J,extra):
    left=cap.copy()
    rem=mid.copy()
    for s,e,c in extra:
        assert 0<=s<=J and g<e-s<=2*g and c>0
        left[s:s+g]-=c
        rem[s+g:e]-=c
    assert not rem.any() and left.min()>=0
    if np.any(np.diff(left[J:])>0) or left[J+g:].any():
        raise ValueError('unsupported residual tail')
    runs=[[i,i+1,int(left[i])] for i in np.flatnonzero(left[:J]).tolist()]
    for i,d in enumerate(np.diff(np.r_[left[J:],0])):
        if d:runs.append([J,J+i+1,int(-d)])
    return runs

def build(I,E,cap,mid,g,J):
    # Include one capacity row per occupied prefix tick and one equality
    # per occupied middle tick. Tail constraints can be relaxed for a bound.
    n=len(mid)
    m=len(I)
    idx=np.arange(m)
    count=E-I
    rows=I[:,None]-np.arange(1,g+1)
    col=np.repeat(idx,g)
    used=np.unique(rows)
    A=coo_matrix((np.ones(len(col)),(rows.ravel(),col)),shape=(n,m)).tocsr()[used]
    end_offsets=np.repeat(np.cumsum(count)-count,count)
    col=np.repeat(idx,count)
    row=I[col]+np.arange(len(col))-end_offsets
    active=np.unique(row)
    B=coo_matrix((np.ones(len(col)),(row,col)),shape=(n,m)).tocsr()[active]
    return A,B,used,active

def dual_scaled(v):
    denom=1
    for f in np.unique(v):
        denom=math.lcm(denom,Fraction(float(f)).limit_denominator(1000).denominator)
        if denom>100000:raise ValueError('denominator')
    r=np.rint(v*denom).astype(np.int64)
    if np.max(np.abs(r))>10000000:raise ValueError('size')
    return denom,r

def solve(I,E,cap,mid,g,J,mat,sign,lag):
    A,B,used,active=mat
    cost=sign*np.maximum(E-I-lag,0)
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore',category=OptimizeWarning,message='Unrecognized options.*')
        res=linprog(cost,A,cap[used],B,mid[active],method='highs-ds',
                    options={'threads':1,'time_limit':1.25,'parallel':False})
    if res.status!=0:return {'failure':int(res.status)}
    X=np.rint(res.x).astype(np.int64)
    retry=bool(np.any(np.abs(res.x-X)>1e-6))
    if retry:
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore',category=OptimizeWarning,message='Unrecognized options.*')
            mip=linprog(cost,A,cap[used],B,mid[active],method='highs',integrality=1,
                options={'threads':1,'time_limit':1.25,'parallel':False,'mip_rel_gap':0.0})
        if mip.x is None:return {'failure':'no integer incumbent'}
        X=np.rint(mip.x).astype(np.int64)
    assert np.all(X>=0)
    extra=[[int(I[j])-g,int(E[j]),int(X[j])] for j in np.flatnonzero(X)]
    try:
        den,y=dual_scaled(np.r_[res.ineqlin.marginals,res.eqlin.marginals])
    except ValueError as error:
        return {'failure':str(error)}
    u=np.zeros_like(cap);v=np.zeros_like(mid)
    u[used]=y[:len(used)]
    v[active]=y[len(used):]
    p=np.r_[0,u.cumsum()];q=np.r_[0,v.cumsum()]
    assert u.max()<=0 and (p[I]-p[I-g]+q[E]-q[I]<=cost*den).all()
    value=int(cost@X)
    bound=int(u@cap+v@mid)
    if bound!=den*value:
        return dict(failure='gap',bound=bound,den=den,value=value)
    sparse=lambda a:[[j,int(a[j])] for j in np.flatnonzero(a).tolist()]
    return dict(opt=sign*value,medium=extra,den=den,prefix=sparse(u),band=sparse(v),retry=retry)

def components(I,E,g):
    # Within each block, every medium and prefix constraint row is
    # independent of all other blocks. Pack small ones for efficiency.
    breaks=np.r_[0,np.flatnonzero(np.diff(I)>=g)+1,len(I)].tolist()
    begin=0
    for a,b in zip(breaks,breaks[1:]):
        if a>begin and b-begin>5000:
            yield begin,a
            begin=a
    if begin<len(I):yield begin,len(I)

def combine(parts,cap,mid,g,J):
    for sol in parts:
        if 'failure' in sol:return sol
    extra=[row for p in parts for row in p['medium']]
    try:complete(cap,mid,g,J,extra)
    except ValueError as exc:return dict(failure=str(exc))
    den=math.lcm(*(p['den'] for p in parts))
    def join(key):
        return [[i,v*(den//p['den'])] for p in parts for i,v in p[key]]
    return dict(opt=sum(p['opt'] for p in parts),medium=extra,den=den,
                prefix=join('prefix'),band=join('band'),retry=sum(int(p['retry']) for p in parts))

def driver():
    known=cases()
    assert len(known)==18
    print('Python',sys.version.split()[0],'NumPy',np.__version__,'SciPy',scipy.__version__)
    for k,m,(x,r,a) in histories(age/'run-01',only=known):
        key=k+'_'+str(m)
        g=360//m;J=366*1440//m
        fixed,cap,mid=peel(x,a,g,J)
        I,E=intervals(cap,mid,g,J)
        print(key,len(x),len(fixed),int((mid>0).sum()),len(I),
              'max block',max(b-a for a,b in components(I,E,g)),flush=True)
        guard(64<<20)
if __name__=='__main__':driver()
