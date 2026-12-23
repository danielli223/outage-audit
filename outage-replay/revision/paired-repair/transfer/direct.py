"""Second implementation of the frozen endpoints and net estimator from private time/weight inputs."""
import csv,sys,json
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'repair/age'))
from limits import guard,preflight
import numpy as np

def bounds(x,z,w,h,J,d):
    n=len(x)
    pad=4*h
    def mov(a,i):
        return np.pad(a,pad)[pad+i:pad+i+n]
    def win(a,i,j,op):
        stride=np.lib.stride_tricks.sliding_window_view(np.pad(a,pad),j-i+1)
        return op(stride[pad+i:pad+i+n],axis=1)
    I=np.maximum(0,np.diff(z,prepend=0))
    S=x-z
    free=S-win(I,1,3*h,np.sum)
    assert np.all(free>=0)
    H=np.maximum(0,z-win(I,1-d,0,np.sum)-win(free,-3*h,-d,np.min))
    U=win(z,-d,0,np.min)
    if w is not None:
        H=np.maximum(H,win(w,0,3*h-d,np.max))
        U=np.minimum(U,w+win(z-w,-d,0,np.min))
        U=np.minimum(U,win(x,-d,0,np.min)-mov(z-w,3*h-d))
    H[J+3*h+d:]=x[J+3*h+d:]
    Y=z-H
    bump=np.maximum(0,Y+mov(Y,-d)-mov(S,-2*d))
    return int(H.sum())+(int(bump.sum())+1)//2,int(U.sum())

def audit(private,store,year):
    preflight()
    data=json.loads((private/'ledger.json').read_text())
    with (store/'base.csv').open() as f:
        refs={(z['key'],int(z['m'])):z for z in csv.DictReader(f)}
    with (store/'predictions.csv').open() as f:
        net={(z['key'],int(z['m'])):float(z['score']) for z in csv.DictReader(f) if z['method']=='net_uniform'}
    maxdiff=0.
    count=0
    for key in data:
        guard(90<<20)
        with np.load(private/(key+'.npz'),allow_pickle=False) as npz:
            s,e,w=(npz[i] for i in ['s','e','w'])
        for m in (15,30):
            guard(90<<20)
            ref=refs[key,m]
            step=m*60000
            h=120//m
            J=(366 if year==2024 else 365)*1440//m
            i=(s+step-1)//step
            j=(e+step-1)//step
            n=max(J,int(j[j>i].max()))
            assert int(np.sum((j-i)*w))==int(ref['T'])
            assert int(np.sum(np.maximum(0,j-i-4*h)*w))==int(ref['P'])
            def age(k):
                good=i+k<j
                starts=np.bincount(i[good]+k,weights=w[good],minlength=n+1)
                ends=np.bincount(j[good],weights=w[good],minlength=n+1)
                assert int(w.sum())<2**52
                return (starts-ends).astype('i8').cumsum()[:n]
            x=age(0)
            z=age(3*h)
            for prefix,w12 in [('six',None),('both',age(6*h))]:
                L,U=bounds(x,z,w12,h,J,h)
                assert L==int(ref[prefix+'_L']) and U==int(ref[prefix+'_U'])
                Ls=bounds(x,z,w12,h,J,h+1)[0]
                Us=bounds(x,z,w12,h,J,h-1)[1]
                lower=max(Ls,0,-((int(z.sum())-(h+1)*L)//h))
                upper=min(Us,((h-1)*U+int(z.sum()))//h)
                assert lower*step==int(ref['trusted_'+prefix+'_L'])
                assert upper*step==int(ref['trusted_'+prefix+'_U'])
            b=4*h
            product=x[:-b].astype('f8')
            ratio=np.divide(np.minimum(x[1:],x[:-1]),x[:-1],where=x[:-1]>0,out=np.zeros(len(x)-1))
            for t in range(b):product*=ratio[t:t+n-b]
            score=float(product.sum())/int(x.sum())
            maxdiff=max(maxdiff,abs(score-net[key,m]))
            count+=1
    assert count==len(refs)==len(net) and maxdiff<1e-12
    print('Verified paired totals, sampled and trusted continuous age endpoints plus net uniform',year,
          'histories/grids',count,'max score difference',maxdiff,guard())

if __name__=='__main__':audit(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]))
