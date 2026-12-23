"""Exploratory continuous-time replay using the archived anonymous series.

Run with nice -n 15 python3 -B /path/to/continuous.py from an empty directory.
Creates continuous.csv there. Inputs are located relative to the script.
"""
import sys, csv
from collections import defaultdict,Counter
from pathlib import Path
root = Path(__file__).resolve().parents[1]
age = root/'repair/age'
sys.path.insert(0,str(age))
from limits import preflight,guard
preflight()
from decode import histories
import numpy as np

def rows(name):
    with (root/'repair-6'/name).open() as f:
        yield from csv.DictReader(f)

def adjacent(a,d):
    y=np.zeros_like(a)
    if d>0:y[:-d]=a[d:]
    elif d<0:y[-d:]=a[:d]
    else:return a
    return y

def block(a,first,last,op=np.minimum):
    # Combine shifted rows, preserving zero padding and both endpoints.
    z=adjacent(a,first).copy()
    for j in range(first+1,last+1):
        if j<0:
            op(z[-j:],a[:j],out=z[-j:])
            op(z[:-j],0,out=z[:-j])
        elif j>0:
            op(z[:-j],a[j:],out=z[:-j])
            op(z[-j:],0,out=z[-j:])
        else: op(z,a,out=z)
    return z

def rises(y):return np.maximum(y-adjacent(y,-1),0)

def carry(y,g):
    # Into t, all current old units and all mandatory new arrivals into
    # this age class in (t,t+g) must have crossed in distinct episodes.
    gain=rises(y)
    prefix=np.r_[0,gain.cumsum(),np.full(g-1,gain.sum(),dtype=np.int64)]
    out=y+prefix[g:]-prefix[1:len(y)+1]
    assert out.sum()==y.sum()+(g-1)*gain.sum()
    return out

def lower(x,z,w,h,J,d):
    assert 2*d<=3*h
    small=x-z
    need=rises(z)
    available=small-block(need,1,3*h,np.add)
    assert available.min()>=0
    young=block(need,1-d,0,np.add)+block(available,-3*h,-d)
    H=np.maximum(0,z-young)
    if w is not None:H=np.maximum(H,block(w,0,3*h-d,np.maximum))
    H[J+3*h+d:]=x[J+3*h+d:]
    gap=z-H
    assert gap.min()>=0
    twice=np.maximum(gap+adjacent(gap,-d)-adjacent(small,-2*d),0)
    return int(H.sum())+(int(twice.sum())+1)//2

def upper(x,z,w,h,d):
    cap=block(z,-d,0)
    if w is not None:
        mid=z-w
        cap=np.minimum(cap,w+block(mid,-d,0))
        cap=np.minimum(cap,block(x,-d,0)-adjacent(mid,3*h-d))
    assert cap.min()>=0
    return int(cap.sum())

def decide(L,U,c,u):
    assert 0<=L<=U
    if 10*U*u<=c:return 'A'
    if 10*L*u>c:return 'R'
    return '?'

totals={}
stats=defaultdict(Counter)
seen=set()
for t in rows('models/run-01/continuous-detail.csv'):
    key,m,field=t['key'],int(t['minutes']),t['field']
    assert (key,m,field) not in seen
    seen.add((key,m,field))
    c,e,u=int(t['C']),int(t['E']),int(t['step_ms'])
    assert totals.setdefault(key,(c,e))==(c,e) and m*60000==u and c>0
    lo,hi=int(t['L_plus']),int(t['U_minus'])
    assert lo*u<=e<=hi*u
    label=decide(lo,hi,c,u)
    assert label==t['with_D']
    assert t['continuous']==('A' if 10*e<=c else 'R')
    assert (10*e-c)<=int(t['contrast_bound'])*u
    stats[m,field][label]+=1
    stats[m,field]['contrast']+=int(int(t['contrast_bound'])<=0)
    stats[m,field]['withoutD']+=int(t['without_D']=='A')
assert len(seen)==1416 and len(totals)==236
original={(s['key'],int(s['m']),s['variant']):s for s in rows('age-results.csv')
          if s['variant'] in ('six','both')}
assert len(original)==944
# The 17-hour thought experiment uses two observed runs (10 and 7 hours).
for m in (15,30):
    k=60//m
    lo=max(0,10*k-8*k-1)+max(0,7*k-8*k-1)
    hi=max(0,10*k-8*k+1)+max(0,7*k-8*k+1)
    print('Example',m,lo/k,'to',hi/k,'of 17 hours',decide(lo,hi,17*k,1))
guard()
seen=set()
with Path('continuous.csv').open('x',newline='') as f:
    writer=None
    for key,m,(x,r,a) in histories(age/'run-01'):
        assert m in (15,30) and (key,m) not in seen
        seen.add((key,m))
        u=m*60000
        h=120//m
        J=366*1440//m
        z=a[6]
        c,e=totals[key]
        truth='A' if 10*e<=c else 'R'
        mx=np.minimum(x,adjacent(x,-1))
        flag=np.where(r==mx,mx,0)
        tail=np.zeros_like(x)
        tail[J+1:]=x[J+1:]
        y1=carry(a[1],60//m)
        y6=carry(z,3*h)
        y12=carry(a[12],6*h)
        assert np.all(np.maximum.reduce([y1,y6,y12,flag,tail])<=r)
        p6=int(z.sum())
        for name,w in [('six',None),('both',a[12])]:
            old=original[key,m,name]
            L=lower(x,z,w,h,J,h)
            U=upper(x,z,w,h,h)
            assert (L,U,int(x.sum()))==(int(old['L']),int(old['U']),int(old['T']))
            assert L<=int(old['P'])<=U
            assert decide(L,U,int(x.sum()),1)==old['label']
            assert int(old['continuous'])==int(truth=='R')
            # Integer endpoints first. Only then multiply by ten and the step.
            lc=max(0,-((p6-(h+1)*L)//h))
            uc=((h-1)*U+p6)//h
            ls=lower(x,z,w,h,J,h+1)
            us=upper(x,z,w,h,h-1)
            rec=dict(key=key,m=m,ages=name,C_ms=c,E_ms=e,truth=truth,
                     L=L,U=U,L_chord=lc,U_chord=uc,L_shift=ls,U_shift=us)
            rep=stats[m,name]
            rep['total']+=c
            for method,bottom,top in [('chord',lc,uc),('shift',ls,us),
                                      ('intersection',max(lc,ls),min(uc,us))]:
                answer=decide(bottom,top,c,u)
                assert bottom*u<=e<=top*u and answer in ('?',truth)
                rec[method]=answer
                rep[method+'_'+answer]+=1
                if answer!='?':rep[method+'_covered']+=c
            if key in ('K0103','K0153'):
                assert truth=='R' and rec['intersection']=='?'
            # Aggregated carry floors from each reported information set.
            # Also check the pointwise maximum using only the same inputs.
            local=np.maximum(y6,tail)
            if w is not None:local=np.maximum(local,y12)
            floors=dict(plain=int(y6.sum()),one=max(int(y6.sum()),int(y1.sum())),
                        flag=int(flag.sum()),exact=int(r.sum()),
                        joint_plain=int(local.sum()),joint_one=int(np.maximum(local,y1).sum()),
                        joint_flag=int(np.maximum(local,flag).sum()))
            rec['contrast_before_carries']=8*us+2*U
            for q,B in floors.items():
                limit=8*us+2*U-B
                assert 10*e-c<=limit*u
                assert limit>0 or truth=='A'
                rec['B_'+q]=B
                rec['noD_'+q]='A' if limit<=0 else '?'
                rep['noD_'+q]+=int(limit<=0)
            if writer is None:
                writer=csv.DictWriter(f,fieldnames=list(rec),lineterminator='\n')
                writer.writeheader()
            writer.writerow(rec)
        guard()
assert len(seen)==472
for k in sorted(stats):
    v=stats[k]
    if 'total' in v:v['pct']=round(v['shift_covered']*100/v['total'],4)
    print(k,dict(sorted(v.items())))
print('Checked 1416 adjacent intervals, 944 age inputs, three D tests and seven no-D tests per age input.')
print(guard())
