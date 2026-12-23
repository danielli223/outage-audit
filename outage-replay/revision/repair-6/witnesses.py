"""Exploratory constructive checks for BOTH cadences, no raw source required."""
from pathlib import Path
import csv,sys,gzip
from collections import Counter,defaultdict
here=Path(__file__).resolve().parent
age=here.parent/'repair/age'
sys.path.insert(0,str(age))
from limits import guard, preflight
preflight()
from decode import histories
import numpy as np
obs=defaultdict(Counter)
with gzip.open(here/'cases.csv.gz','rt') as f:
    for key,m,s,d,w in list(csv.reader(f))[1:]:
        obs[(key,int(m))][int(s),int(s)+int(d)]+=int(w)
ref={(v['key'],int(v['minutes'])):v for v in csv.DictReader(open(age/'refined.csv'))}
def materialize(episodes,h=0):
    starts=np.zeros(n+1,dtype='i8'); ends=starts.copy()
    for (s,e),c in episodes.items():
        assert c>=0 and 0<=s<=J and s<e<=n
        if s+h<e:
            starts[s+h]+=c;ends[e]+=c
    return (starts-ends).cumsum()[:-1]
def alt_low_cut(x,z,g):
    # Each horizontal level of z is a union of intervals. Its active pieces,
    # with their starts moved back by g, form the mandatory long runs.
    # Work in simultaneous batches of identical levels via an interval stack.
    starts=[]
    runs=Counter()
    prev=0
    for t in np.flatnonzero(np.diff(np.r_[0,z,0])).tolist():
        now=int(z[t]) if t<n else 0
        if now>prev:starts.append((prev,now,t-g))
        while now<prev:
            a,c,s=starts.pop()
            assert prev==c
            runs[s,t]+=c-max(a,now)
            if a<now:starts.append((a,now,s))
            prev=max(a,now)
        prev=now
    assert not starts
    spare=x-materialize(runs)
    assert np.all(spare>=0)
    for t in np.flatnonzero(spare[:J]).tolist():runs[t,t+1]+=int(spare[t])
    for t in range(J,n):
        diff=int(spare[t])-(int(spare[t+1]) if t+1<n else 0)
        assert diff>=0
        if diff:assert t-J<g;runs[J,t+1]+=diff
    assert np.array_equal(materialize(runs),x)
    assert np.array_equal(materialize(runs,g),z)
    return runs
def two_exchanges(x,orig):
    after=orig.copy();seen=[]
    for d,f,offset in [(35,30,9),(30,42,5)]:
        feasible=[s for s,e in sorted(orig) if e==s+d and after[s,e] and after[s+offset,s+offset+f]]
        assert feasible
        s=feasible[0];a=s+offset;e=s+d;u=a+f
        assert a+6*k<=e<u<=s+12*k
        seen.append((s,d,offset,f,orig[s,e],orig[a,u]))
        after[s,e]-=1;after[a,u]-=1;after[s,u]+=1;after[a,e]+=1
    assert len({(s,s+d) for s,d,o,f,c,y in seen}|{(s+o,s+o+f) for s,d,o,f,c,y in seen})==4
    for h in [0,1,k,3*k,6*k,12*k,24*k,48*k]:
        assert np.array_equal(materialize(orig,h),materialize(after,h))
    print('Coexisting swaps (first tick, length, start difference, second length, available weights)',seen)
    return after
for key,m,(x,r,a) in histories(age/'run-01',{f'{i}_{j}' for i,j in obs}):
    o=obs[key,m];v=ref[key,m]
    n=len(x); k=60//m; J=366*24*k; b=8*k
    assert np.array_equal(materialize(o),x) and np.array_equal(materialize(o,1),r)
    for h,series in a.items():assert np.array_equal(materialize(o,h*k),series)
    T=int(x.sum());P=int(materialize(o,b).sum());assert T==int(v['T']) and P==int(v['P'])
    print(key,m,'T, P, maximum acceptable, continuous reject',T,P,T//10,v['continuous_reject'])
    if key=='K0153':
        for h in (1,3,6):
            alt=alt_low_cut(x,a[h],h*k);p=int(materialize(alt,b).sum())
            assert 10*P<=T<10*p
            assert p==int(np.lib.stride_tricks.sliding_window_view(np.pad(a[h],((8-h)*k,0)),(8-h)*k+1).min(axis=-1).sum())
            print('Threshold, opposite excess',h,p)
    if key=='K0048':
        assert not x[J:].any()
        split=Counter()
        for (s,e),w in o.items():
            if e-s>12*k:split[s,e]+=w
            else:
                for t in range(s,e):split[t,t+1]+=w
        for h in [0,12,24,48]:
            assert np.array_equal(materialize(o,h*k),materialize(split,h*k))
        p=int(materialize(split,b).sum())
        number=sum(w for (s,e),w in o.items() if e-s>12*k)
        assert 10*p<=T<10*P and p==int(a[12].sum())+4*k*number
        print('12,24,48 preserved. Original weighted long runs and new P',number,p)
    if key=='K0103' and m==15:
        after=two_exchanges(x,o);p=int(materialize(after,b).sum())
        assert 10*P<=T<10*p and p-P==9
        print('All six thresholds and carries preserved. P after both',p)
    guard()
assert len(obs)==6
print('Finished',guard())
