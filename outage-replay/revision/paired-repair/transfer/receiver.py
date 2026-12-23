"""Frozen transfer rules, plus the interval interpretation of boundary cutpoints."""
import sys,json,math
from pathlib import Path
from fractions import Fraction
here=Path(__file__).resolve().parent
S=here.parents[2]
sys.path[:0]=[str(S/'revision/repair/age'),str(S/'revision/repair-6'),str(S/'revision/repair-6/models')]
from limits import guard,preflight
from age_check import profile,at,span
from models import expectation,alternatives,label
from screen import _profile,_flow,indices,decode
from windows import Grid
from fields import symbol
import numpy as np

def grid(s,e,w,year,m):
    u=m*60000
    J=(366 if year==2024 else 365)*1440//m
    first=indices(s,u,0)
    end=indices(e,u,0)
    vis=first<end
    n=max(J,int(end[vis].max(initial=0)))
    assert n<100000 and len(w)<100000 and n*int(w.max(initial=0))*len(w)<2**59
    assert not (first>J).any()
    s=s[vis]
    first,end,w=first[vis],end[vis],w[vis]
    x=_profile(n,first,end,w,0)
    r=x-_flow(n,first,w)[:-1]
    assert int(x.sum())==int(((end-first)*w).sum()) and np.all(r>=0)
    assert np.array_equal(r,_profile(n,first,end,w,1))
    assert not (x-r)[J+1:].any()
    def a(h):return _profile(n,first,end,w,h*60//m)
    return x,r,J,a(6),a(12),a(8),(s,first,end,w)

def shifted(x,z,w,h,J,d):
    # Lower and upper for allowance 3h+d, with no changes to age cutpoints.
    assert 2*d<=3*h
    rise=np.maximum(0,z-at(z,-1))
    spare=x-z
    room=spare-span(rise,1,3*h,'sum')
    assert room.min()>=0
    l=np.maximum(0,z-span(rise,1-d,0,'sum')-span(room,-3*h,-d))
    u=span(z,-d,0)
    if w is not None:
        l=np.maximum(l,span(w,0,3*h-d,'max'))
        u=np.minimum.reduce([u,w+span(z-w,-d,0),span(x,-d,0)-at(z-w,3*h-d)])
    l[J+3*h+d:]=x[J+3*h+d:]
    y=z-l
    gap=np.maximum(0,y+at(y,-d)-at(spare,-2*d))
    assert (l<=u).all() and (y>=0).all()
    return int(l.sum())+(int(gap.sum())+1)//2,int(u.sum())

def box(x,zl,zu,wl,wu,h,J,q):
    # Same monotone interval extension as the original error experiment.
    assert np.all((0<=zl)&(zl<=zu)&(zu<=x)&(0<=wl)&(wl<=wu)&(wu<=zu))
    spare=x-zl
    rise=np.maximum(0,zl-at(zu,-1))
    room=spare-span(rise,1,3*h,'sum')
    assert room.min()>=0
    l=np.maximum(0,zl-span(rise,1-h,0,'sum')-span(room,-3*h,-h))
    u=span(zu,-h,0)
    l[J+4*h:]=x[J+4*h:]
    pairs={}
    for name in ('six','both'):
        if name=='both':
            l=np.maximum(l,span(wl,0,2*h,'max'))
            u=np.minimum.reduce([u,wu+span(zu-wl,-h,0),span(x,-h,0)-at(np.maximum(0,zl-wu),2*h)])
        gap=zl-l
        correction=np.maximum(0,gap+at(gap,-h)-at(spare,-2*h))
        assert ((l<=q)&(q<=u)).all() and (correction<=q-l+at(q-l,-h)).all()
        pairs[name]=int(l.sum())+(int(correction.sum())+1)//2,int(u.sum())
    return pairs

def stress(x,z,w,h,J,q,vis,m):
    s,first,end,weights=vis
    t={}
    for caption in ('physical','sampled'):
        diffs=[]
        for age,a in ((6,z),(12,w)):
            offset=age*60//m
            exact=(first+offset<end)
            if caption=='physical':exact&=(s%(m*60000)==0)
            v=_flow(len(x),first[exact]+offset,weights[exact])[:-1]
            assert np.all(v<=a)
            diffs.append(v)
            for key,value in dict(rows=exact.sum(),weight=v.sum(),ticks=(v>0).sum(),over_one=(v>1).sum(),peak=v.max()).items():
                t[f'{caption}_{age}_{key}']=int(value)
        for name,pair in box(x,z-diffs[0],z,w-diffs[1],w,h,J,q).items():
            t[caption+'_'+name]=pair
    return t

def clocks(x,z,w,h,J,q,C,E,m):
    u=m*60000
    bounds,_,_=profile(x,z,w,h,J,truth=q)
    result={f:bounds[f] for f in ['six_lag','six_rise','six','both_lag','both_rise','both']}
    for name,W in [('six',None),('both',w)]:
        L,U=result[name]
        assert (L,U)==shifted(x,z,W,h,J,h)
        p6=int(z.sum())
        ls,_=shifted(x,z,W,h,J,h+1)
        _,us=shifted(x,z,W,h,J,h-1)
        lower=max(ls,0,((h+1)*L-p6+h-1)//h)
        upper=min(us,((h-1)*U+p6)//h)
        assert lower*u<=E<=upper*u
        result['trusted_'+name]=(lower*u,upper*u)
    return result

def points(x,r,J,b,P):
    g=Grid(x)
    t=g.T
    reports=alternatives(x,r,J,b)
    chosen=(g.m>0)&(np.arange(len(x))<=J)
    sym=symbol('reserved',g.m[chosen],(g.m-r)[chosen])
    reports['reserved']=decode('reserved',x,J,sym)
    B={}
    estimates={}
    for f,(lo,hi) in reports.items():
        l,u,_=g.endpoints(g.message(lo,hi),b)
        L,U=int(l.sum()),int(u.sum())
        assert L<=P<=U
        B[f]=(L,U)
        estimates['mid_'+f]=(f,Fraction(L+U,2*t))
        if f in ('stock','exact'):
            estimates['uniform_'+f]=(f,expectation(x,(lo+hi)*.5,b)/t)
    estimates['net_uniform']=('stock',expectation(x,g.m,b)/t)
    for method,(f,est) in estimates.items():
        if not isinstance(est,Fraction):assert abs(est-0.1)>1e-12
        L,U=B[f]
        assert L/t-1e-12<=est<=U/t+1e-12
        assert label(L,U,t) in ('?', 'R' if est>Fraction(1,10) else 'A')
    return B,estimates
