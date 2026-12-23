"""Counterexamples for the observed single six-hour report. Original rows are never changed."""
from pathlib import Path
import sys,csv
from collections import deque,Counter
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'revision/repair/age'))
from limits import guard,preflight
preflight()
import numpy as np
here=root/'cycle-2/evidence'
def profile(r,n,g=0):
    a,b,w=r
    live=b>a+g
    v=np.zeros(n+1,dtype='i8')
    np.add.at(v,a[live]+g,w[live]);np.add.at(v,b[live],-w[live])
    assert v.sum()==0
    return v[:-1].cumsum()
def occupied(q,g):
    p=np.r_[0,q.cumsum()]
    return np.pad(p,(0,g),mode='edge')[g+1:]-p[1:]
def recent(q,d):
    p=np.r_[np.zeros(d,dtype='i8'),q.cumsum()]
    return p[d:]-p[:-d]
def build(x,V,q,J,g,d,high):
    n=len(x);a=deque()
    runs=Counter()
    for t in np.flatnonzero(np.diff(np.r_[0,V,0])|np.r_[q,0]).tolist():
        prior=int(V[t-1]) if t else 0
        now=int(V[t]) if t<n else 0
        born=int(q[t]) if t<n else 0
        die=prior+born-now
        assert 0<=die<=prior
        while die:
            i,v=a.pop() if high else a.popleft()
            use=min(v,die);die-=use
            runs[i,t]+=use
            if v>use:
                if high:a.append((i,v-use))
                else:a.appendleft((i,v-use))
        if born:a.append((t-g,born))
    assert not a
    spare=x-V-occupied(q,g)
    assert spare.min()>=0
    for j in np.flatnonzero(spare[:J]).tolist():runs[j,j+1]+=int(spare[j])
    for j,mass in enumerate(-np.diff(np.r_[spare[J:],0]),J):
        assert mass>=0 and (not mass or j<J+g)
        if mass:runs[J,j+1]+=int(mass)
    assert all(0<=i<j<=n and i<=J and v>0 for (i,j),v in runs.items())
    t=np.array([(i,j,z) for (i,j),z in sorted(runs.items())],dtype='i8').T
    assert np.array_equal(profile(t,n),x)
    assert np.array_equal(profile(t,n,g),V)
    return t,int(profile(t,n,g+d).sum())
def greedy(x,V,q,J,g,d,way):
    q=q.copy()
    S=x-V
    cap=V-q
    cap[:g]=0;cap[J+g+1:]=0
    if J<len(x):
        cap[J+1:]=np.minimum(cap[J+1:],-np.diff(S[J:])-q[J+1:])
    assert (cap>=0).all()
    R=S-occupied(q,g)
    due=np.maximum(0,V-recent(q,d))
    idx=np.flatnonzero(cap).tolist()
    if way=='late':idx.reverse()
    elif way=='gain':idx.sort(key=lambda j:(-(due[j:j+d]>0).sum(),-int(due[j:j+d].sum()),j))
    for j in idx:
        if due[j:j+d].max()<=0:continue
        z=min(int(cap[j]),int(R[j-g:j].min()),int(due[j:j+d].max()))
        if z>0:
            R[j-g:j]-=z;q[j]+=z;due[j:j+d]-=z
    assert (R>=0).all()
    return q
def execute():
    cases=[]
    for year in (24,25):
        with (root/f'revision/paired-repair/transfer/run{year}-01/base.csv').open() as f:
            for row in csv.DictReader(f):
                if row['six']=='?':cases.append((year,row))
    assert len(cases)==16
    for year,r in cases:
        guard(40<<20)
        key=r['key'];m=int(r['m']);k=m//15;g=360//m;d=120//m
        with np.load(here/f'ticks-01/{year}/{key}.npz',allow_pickle=False) as h:s,e,w,o,c=h['data'].astype('i8')
        J=(366 if year==24 else 365)*1440//m
        e=(e+k-1)//k;s=(s+k-1)//k
        n=max(J,int(e.max()))
        raw=(s,e,w*c)
        x=profile(raw,n);V=profile(raw,n,g)
        T=int(x.sum());p=int(profile(raw,n,g+d).sum())
        assert (T,p)==(int(r['T']),int(r['P']))
        q=np.maximum(0,np.diff(V,prepend=0))
        high=10*p<=T
        options=['oldest'] if high else ['early','late','gain']
        trials=[];best=None
        for way in options:
            qq=q if high else greedy(x,V,q,J,g,d,way)
            alt,result=build(x,V,qq,J,g,d,high)
            if not high:assert result==int(np.maximum(0,V-recent(qq,d)).sum())
            assert int(r['six_L'])<=result<=int(r['six_U'])
            trials.append((way,result))
            if best is None or (result>best[1] if high else result<best[1]):best=(way,result)
        flip=high!=(10*best[1]<=T)
        print(year,m,key,T,p,trials,best,flip,flush=True)
    guard()
if __name__=='__main__':execute()
