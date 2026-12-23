"""Independent implementation check by the repair author, no source rows."""
from limits import guard,preflight
from decode import histories
import csv,json,gzip,math,sys
from pathlib import Path
import numpy as np

def direct(x,A3,A6,A12,k,J):
    # All possible time displacements evaluated by aligned arrays.
    n=len(x)
    def shift(v,offset):
        z=np.pad(v,4*k)
        return z[4*k+offset:4*k+offset+n]
    def envelope(v,i,j,op):
        out=shift(v,i).copy()
        for delta in range(i+1,j+1):
            op(out,shift(v,delta),out=out)
        return out
    l0=envelope(A12,0,4*k,np.maximum)
    lo=np.maximum(l0,A6-envelope(A3-A6,-3*k,-2*k,np.minimum))
    for t in range(J+8*k,n):
        lo[t]=x[t]
    hi=envelope(A6,-2*k,0,np.minimum)
    young=shift(A6,4*k)-shift(A12,4*k)
    for t in range(2*k+1):
        hi=np.minimum(hi,shift(A6,-t)-shift(A12,-t)+A12)
        hi=np.minimum(hi,shift(x,-t)-young)
    return l0,lo,hi

def independent_price(x,series):
    # Whole-batch scalar rank tally over predictor exceptions.
    M=int(np.count_nonzero(x))
    total=0
    for v in series:
        exceptions=np.flatnonzero(v!=np.minimum(x,np.r_[0,v[:-1]]))
        val=sum((int(x[i])-1).bit_length() for i in exceptions)
        total+=M.bit_length()+(math.comb(M,len(exceptions))-1).bit_length()+val
    return (total+7)//8

def validate(root,table):
    preflight()
    rng=np.random.default_rng(9211251)
    for k in (4,2):
        for i in range(121):
            n=int(rng.integers(1,220))
            J=int(rng.integers(n))
            runs=[]
            for _ in range(rng.integers(1,15)):
                s=int(rng.integers(J+1))
                runs.append((s,int(rng.integers(s+1,n+1)),int(rng.integers(1,31))))
            if i==0:
                n,J=20*k,20*k-1
                runs=[(0,7*k,1),(10*k,20*k,1)]
            def count(h):
                t=np.arange(n)
                return sum(w*((s+h*k<=t)&(t<e)) for s,e,w in runs)
            lo2,lo,hi=direct(count(0),count(3),count(6),count(12),k,J)
            assert np.all((lo2<=lo)&(lo<=count(8))&(count(8)<=hi))
            if i==0:
                assert lo.sum()==2*k==hi.sum()
                print('M05',60//k,'min',int(lo.sum()),int(hi.sum()))
        guard()
    print('240 other synthetic histories pass pointwise containment')
    with table.open() as f:
        rows={(r['key'],int(r['minutes'])):r for r in csv.DictReader(f)}
    raw={(r['key'],r['minutes']):r for r in map(json.loads,(root/'screen.jsonl').open())}
    seen=set()
    for key,m,(x,r,a) in histories(root):
        k=60//m
        l2,l,u=direct(x,a[3],a[6],a[12],k,366*24*k)
        row=rows[key,m]
        assert int(l.sum())==int(row['three_L'])
        assert int(l2.sum())==int(row['two_L'])
        assert int(u.sum())==int(row['two_U'])==int(row['three_U'])
        assert int(row['P'])==raw[key,m]['P']
        assert independent_price(x,[a[3],a[6],a[12]])==raw[key,m]['prices']['whole_age3_enum']
        seen.add((key,m))
        guard()
    assert len(seen)==len(rows)==len(raw)==472
    print('472 direct three-tail and two-tail interval comparisons, whole three-tail rank prices pass',guard())

if __name__=='__main__':
    validate(Path(sys.argv[1]),Path(sys.argv[2]))
