"""Audit compact anonymous inputs without the underlying Parquet or identifiers."""
from limits import guard,preflight
from pathlib import Path
from collections import deque
import csv,gzip,hashlib,json,sys
from zipfile import ZipFile
import numpy as np
from decode import read,histories
from simple import variants

def rebuild(x,r,J,oldest):
    # At each boundary restore before admitting starts. Ending the oldest
    # first keeps the youngest and attains the lower extremum. Reverse for U.
    ages=deque()
    openings=x-r
    endings=np.r_[np.int64(0),x[:-1]-r[1:],x[-1]]
    consumed=np.zeros_like(openings)
    closed=np.zeros_like(endings)
    excess={h:0 for h in (2,4,8,12,24)}
    count=0
    assert not openings[J+1:].any()
    for t in np.flatnonzero((np.r_[openings,0]>0)|(endings>0)).tolist():
        need=int(endings[t])
        while need:
            s,mass=ages.popleft() if oldest else ages.pop()
            assert 0<=s<t and mass>0
            w=min(mass,need)
            consumed[s]+=w
            closed[t]+=w
            for h in excess:
                excess[h]+=w*max(0,t-s-4*h)
            count+=1
            need-=w
            if mass>w:
                (ages.appendleft if oldest else ages.append)((s,mass-w))
        if t<len(x) and openings[t]:
            ages.append((t,int(openings[t])))
    assert not ages
    assert np.array_equal(openings,consumed) and np.array_equal(endings,closed)
    assert np.array_equal((consumed-closed[:-1]).cumsum(),x)
    assert np.array_equal(x-consumed,r)
    return count,excess

def main(dest,original):
    preflight()
    mt=json.loads((dest/'manifest.json').read_text())
    for name,h in mt['files'].items():
        assert hashlib.sha256((dest/name).read_bytes()).hexdigest()==h
    assert mt['series_complete']
    frozen={}
    with gzip.open(original/'run/records.jsonl.gz') as archive:
        for line in archive:
            if b'"variant":"base"' not in line and b'"variant":"m30"' not in line:
                continue
            record=json.loads(line)
            frozen[record['key'],record['minutes']]=record
    follow={(r['key'],r['minutes']):r for r in map(json.loads,(dest/'screen.jsonl').open())}
    assert len(frozen)==len(follow)==472
    expected={key for (key,m),r in frozen.items() if m==15 and
              10*r['bounds']['exact']['8'][0]<=r['T']<10*r['bounds']['exact']['8'][1]}
    with ZipFile(dest/'witness.zip') as z:
        assert set(z.namelist())==expected and len(expected)==len(z.namelist())==52
        counts=[0,0]
        exposure=0
        for key in sorted(expected):
            x,r,a=read(z.read(key))
            assert not a
            ref=frozen[key,15]
            assert int(x.sum())==ref['T'] and len(x)==ref['n']
            exposure+=int(x.sum())
            for side,bound in enumerate(('lower','upper')):
                n,p=rebuild(x,r,ref['J'],side==0)
                counts[side]+=n
                assert n==ref['witness'][bound]['runs']
                for h,P in p.items():
                    assert P==ref['witness'][bound]['excess'][str(h)]==ref['bounds']['exact'][str(h)][side]
                assert (10*p[8]>ref['T'])==(side==1)
            guard()
        print('verified all 104 witnesses, five horizons each',counts,'T',exposure,guard())
        seen=set()
        for key,m,(x,r,a) in histories(dest):
            assert (key,m) not in seen
            seen.add((key,m))
            if m==15 and key in expected:
                x0,r0,_=read(z.read(key))
                assert np.array_equal(x,x0) and np.array_equal(r,r0)
            ref=frozen[key,m]
            assert len(x)==ref['n'] and int(x.sum())==ref['T']
            assert int((x-r).sum())==ref['sampled_starts'] and not (x-r)[ref['J']+1:].any()
            prev=x
            for h in [1,3,6,12,24]:
                assert np.all((a[h]>=0)&(a[h]<=prev))
                assert int(a[h].sum())==ref['age']['sums'][str(h)]
                prev=a[h]
            k=60//m
            out=follow[key,m]
            assert int(out['P'])==ref['P']['8']
            # Direct independently indexed sliding windows, no SciPy filters.
            def window(v,lo,hi,mode):
                start=4*k
                ext=np.pad(v,(start,start))
                return mode(np.lib.stride_tricks.sliding_window_view(
                    ext[start+lo*k:start+hi*k+len(v)],(hi-lo)*k+1),axis=1)
            L=np.maximum(window(a[12],0,4,np.max),a[6]-window(a[3]-a[6],-3,-2,np.min))
            L[ref['J']+8*k:]=x[ref['J']+8*k:]
            U=np.minimum(window(a[6],-2,0,np.min),a[12]+window(a[6]-a[12],-2,0,np.min))
            assert [int(L.sum()),int(U.sum())]==out['bounds']['lag3']
            end=np.r_[x[:-1]-r[1:],x[-1]]
            fut=np.convolve(end[::-1],np.ones(4*k,dtype=np.int64))[:len(x)][::-1]
            hi=np.minimum(U,np.r_[a[12][4*k:],np.zeros(4*k,dtype=np.int64)]+fut)
            assert int(L.sum())<=out['P']<=int(hi.sum())
            def classify(lo,hi):
                return 'R' if 10*lo>ref['T'] else 'A' if 10*hi<=ref['T'] else '?'
            assert classify(int(L.sum()),int(hi.sum()))==classify(*out['bounds']['joint_exact'])
            guard()
        assert seen==set(frozen)
        print('verified 472 aggregate series, age sums, three-threshold intervals and simple joint decisions',guard())

if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
