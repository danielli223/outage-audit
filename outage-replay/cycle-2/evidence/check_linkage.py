"""Offline cross-check of integer restricted bounds using sampled, locally numbered matches."""
from pathlib import Path
import sys,csv
from collections import Counter
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'revision/repair/age'))
from limits import guard,preflight
preflight()
import numpy as np
from scipy.ndimage import minimum_filter1d
def readrows(path):return list(csv.DictReader((here/path).open()))
def packet(panel,mode,key):
    path=here/'matches-01'/panel/mode/(key+'.npz')
    if not path.exists():
        assert panel=='year'
        return np.zeros((5,0),dtype='i8')
    with np.load(path,allow_pickle=False) as z:return z['data'].astype('i8')
def arrays(s,e,w,n):
    dx=np.zeros(n+1,dtype='i8')
    np.add.at(dx,s,w)
    first=dx[:-1].copy()
    np.add.at(dx,e,-w)
    x=dx[:-1].cumsum()
    assert not dx.sum() and (x>=first).all()
    return x,first
def score(x,first):
    assert (x>=first).all() and (first>=0).all()
    carried=x-first
    assert (carried<=np.r_[0,x[:-1]]).all()
    counts=np.r_[np.zeros(32,dtype='i8'),first.cumsum()]
    low=np.maximum(0,x-(counts[32:]-counts[:-32])).sum()
    high=minimum_filter1d(carried,size=32,origin=15,mode='constant',cval=0).sum()
    return int(low),int(high)
def fixed(x,first,s,e,m):
    dx,df=arrays(s,e,m,len(x))
    val=int((np.maximum(0,e-s-32)*m).sum())
    return tuple(v+val for v in score(x-dx,first-df))
def label(l,u,t):return 'A' if 10*u<=t else 'R' if 10*l>t else '?'
def verify(r,base,hit,dedup):
    s,e,w,c=base
    idx=s<e
    m=w if dedup else w*c
    x,first=arrays(s[idx],e[idx],m[idx],int(e.max()))
    p=int((m*np.maximum(0,e-s-32)).sum())
    T=int(x.sum())
    assert int(r['T'])==T and int(r['P'])==p
    a,b,v,k,tag=hit
    mask=tag>0
    a,b,v,k,tag=[f[mask] for f in hit]
    ids,i=np.unique(tag,return_index=True)
    assert len(ids)==int(r['orders'])
    assert len(set(zip(a,b,tag)))==len(ids)
    low,high=score(x,first)
    one=fixed(x,first,a[i],b[i],np.ones_like(i))
    all_=fixed(x,first,a,b,v if dedup else v*k)
    assert low<=one[0]<=all_[0]<=p<=all_[1]<=one[1]<=high
    for nam,lab,(l,u) in [('', 'base',(low,high)),('unit_','unit',one),('all_','all',all_)]:
        assert (l,u,label(l,u,T))==(int(r[nam+'L']),int(r[nam+'U']),r[lab])
def example():
    hit=packet('slice2','number','K0003')
    source=packet('example','number','K0003')
    assert (source[:4]==hit[:4]).all()
    s,e,w,c,t=hit
    o=source[4]
    # Equal sampled tuples can arise from distinct raw clocks. Collapse was verified before rounding.
    # Exact doubling in this group lets us reproduce the reduced totals by halving matched counts.
    assert all(v==2 for v in Counter(zip(s,e,w,o)).values())
    candidates=[k for k in np.unique(t[e-s==137]) if k and w[t==k].sum()==66]
    assert len(candidates)==1
    i=np.flatnonzero(t==candidates[0]);assert w[i].tolist()==[33,33]
    for index,total,upper,expect in [(np.arange(len(s)),799206,81398,[81375,80639,79872]),(np.unique(source,axis=1,return_index=True)[1],399603,40699,[40676,39936])]:
        x,f=arrays(s[index],e[index],w[index],int(e.max()))
        assert x.sum()==total and score(x,f)[1]==upper
        for amount,u in zip((1,33,66),expect):assert fixed(x,f,s[i[:1]],e[i[:1]],np.array([amount]))[1]==u
def execute():
    rows=readrows('annual-02/annual.csv')
    assert len(rows)==239*6
    for r in rows:
        guard(35<<20)
        key='K%04d'%int(r['group'])
        with np.load(here/'ticks-01/25'/(key+'.npz'),allow_pickle=False) as z:
            s,e,w,o,c=z['data'].astype('i8')
        tags=packet('year',r['panel'],key)
        verify(r,(s,e,w,c),tags,r['view']=='unique')
    print('Annual endpoints matched',len(rows),guard(),flush=True)
    for i,n in [(1,98),(2,115)]:
        rows=readrows(f'alt-02/cohort-{i}.csv')
        assert len(rows)==3*n
        for r in rows:
            guard(35<<20)
            tags=packet('slice'+str(i),r['view'],'K%04d'%int(r['group']))
            verify(r,tags[:4],tags,False)
        print('Segment endpoints matched',i,len(rows),guard(),flush=True)
    example()
    print('Matched both clock segments, annual views and the single-order example.',guard())
if __name__=='__main__':execute()
