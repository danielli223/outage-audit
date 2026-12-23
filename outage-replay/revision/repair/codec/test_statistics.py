"""Exploratory synthetic verification of the companion aggregate extraction."""
import os, sys
for n in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS',
          'MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[n]='1'
from examples import FIELDS, S, encode, decode, advertised, book, hist, oracle, pace
from analytic import sha
from compare import bill
from itertools import groupby, combinations
from random import Random
from pathlib import Path
from math import comb
import more_itertools as mi
sys.path[:0]=[str(S/'study'), str(S/'revision/repair/age')]
import numpy as np
from statistics_support import companion, changes, daily_fields, hist_fields
from windows import Grid

class Log:
    def __init__(self,fields):
        self.fields=fields
        self.rows=[]
    def writerow(self,values):
        self.rows.append(dict(zip(self.fields,values,strict=True)))


def verify(x,r,J):
    m=(0,)+tuple(map(min,x,x[1:]))
    eligible=[j for j,v in enumerate(m) if v>0 and j<=J]
    lo=tuple(c if c==y else 0 for c,y in zip(m,r,strict=True))
    hi=tuple(c-int(c>y) for c,y in zip(m,r,strict=True))
    ix=np.array(eligible,dtype=np.int64)
    g=Grid(np.array(x,dtype=np.int64))
    rvec=np.array(r,dtype=np.int64)
    daily,key=Log(daily_fields),Log(hist_fields)
    companion('fixture',g,rvec,J,(np.array(lo),np.array(hi)),daily,key)
    days=groupby(eligible,key=lambda j:j//96)
    n=0
    for (day,slots),row in zip(days,daily.rows,strict=True):
        slots=list(slots)
        caps=tuple(m[j] for j in slots)
        assert row['day']==day and row['M']==len(slots)
        for f in FIELDS:
            symbols=tuple(advertised(f,m[j],m[j]-r[j]) for j in slots)
            suffix='' if f in ('flag','exact') else '_'+f
            q=row['q'+suffix]
            V=0 if f=='flag' else row['V'+suffix]
            assert q==sum(v!=0 for v in symbols)
            assert V==sum((len(book(f,c))-2).bit_length() for c,v in zip(caps,symbols,strict=True) if v)
            packet=encode(f,caps,symbols)
            assert len(packet)==bill(len(slots),q,V)[2]
            assert decode(f,caps,packet)==symbols
            n+=1
    z,=key.rows
    for name,young in [('lower',True),('upper',False)]:
        assert z[name]==len(hist(oracle.witness(x,r,young)))
    for f,l,u in [('flag',lo,hi),('exact',r,r)]:
        L,U=oracle.proposed(x,l,u,32)
        Ltest,Utest=L,U
        for j in eligible:
            v=l[:j]+(0,)+l[j+1:]
            w=u[:j]+(m[j],)+u[j+1:]
            a,b=oracle.proposed(x,v,w,32)
            Ltest,Utest=min(Ltest,a),max(Utest,b)
        assert L-Ltest==z['drop_'+f]
        if f=='exact':
            assert Utest-U==changes(g.m,rvec,ix,32)
            if z['rise_exact']!='':
                assert Utest-U==z['rise_exact']
    return n


def test_histogram_counts():
    # Check support and multiplicity recovery from zero-based combination indices.
    n=0
    for s in range(1,7):
        for positions in combinations(range(6),s):
            for cuts in combinations(range(1,8),s-1):
                a=mi.combination_index(positions,range(6))
                b=mi.combination_index(cuts,range(1,8))
                assert 0<=a<comb(6,s) and 0<=b<comb(7,s-1)
                recovered=mi.nth_combination(range(6),s,a)
                stops=(0,)+mi.nth_combination(range(1,8),s-1,b)+(8,)
                assert all(stops[j+1]>stops[j] for j in range(s))
                assert recovered==positions and stops[1:-1]==cuts
                n+=1
    return n


if __name__=='__main__':
    assert __debug__
    print('Exploratory fixture comparisons only',sys.version.split()[0],np.__version__,mi.__version__)
    print('Companion implementation',sha(S/'revision/repair/age/statistics_support.py'))
    print('Checked support and composition ranks',test_histogram_counts())
    cases=[((1,)*36,(0,)+(1,)*35,35),((1,)*36,(0,)+(1,)*17+(0,)+(1,)*17,35),
           ((3,)*36,(0,)+(3,)*17+(2,)+(3,)*17,35),
           ((1,), (0,), 0),((3,)*110,(0,)+(3,)*95+(0,)+(3,)*13,96)]
    rnd=Random(9541)
    for j in range(15):
        J=rnd.randrange(32,106)
        x=tuple(rnd.randrange(3,10) if i<=J else 2 for i in range(110))
        r=tuple(0 if i==0 else (rnd.randrange(min(x[i-1],x[i])+1) if i<=J else x[i]) for i in range(len(x)))
        cases.append((x,r,J))
    n=0
    for case in cases:
        n+=verify(*case)
        pace()
    print('Verified',len(cases),'cases,',n,'batches including midnight, singleton, forced tail, ties, changed flags and exact acceptance.')
