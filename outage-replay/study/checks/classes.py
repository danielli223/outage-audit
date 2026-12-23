"""Independent scalar class oracle. Production values are tested only after grouping."""
from collections import defaultdict, Counter
import itertools
import os
from pathlib import Path
import sys
import time

for opt in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS',
            'MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[opt]='1'
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import fields
checks=Counter()


def book(name,m,d):
    if name=='stock':return 0
    if name=='exact':return d
    if name=='flag':return int(bool(d))
    if name=='small':return int(d>=min(2,m))
    if name=='dyadic':return min(7,d.bit_length())
    if name in ('uniform','balanced'):
        return divmod((8 if name=='uniform' else 2)*d,m+1)[0]
    if name=='reserved':return 0 if not d else 1+divmod(7*(d-1),m)[0]
    assert name=='sqrt'
    if not d:return 0
    for j in range(7):
        a,b=1-(-m*j*j//49),1-(-m*(j+1)**2//49)
        if a<=d<b:return j+1
    raise AssertionError('unclassified')


def denied(func,*args):
    try:func(*args)
    except (ValueError,TypeError,OverflowError):return
    raise AssertionError('accepted illegal input')


def books():
    for m in [*range(130),255,257,10007,2**31+5,2**53+99,fields.MAX_CAPACITY]:
        for field in fields.FIELDS:
            if m<=257:
                ds=list(range(m+1))
            else:
                pivots=[0,1,2,4,8,16,32,64,m,m-1]
                for i in range(9):
                    pivots += [(m+1)*i//8,1+m*i//7,1+m*i*i//49]
                ds=sorted({i+delta for i in pivots for delta in range(-2,3) if 0<=i+delta<=m})
            msg=[book(field,m,d) for d in ds]
            classes=defaultdict(list)
            for code,d in zip(msg,ds):
                classes[code].append(d)
            cv=np.full(len(ds),m,np.int64)
            got=fields.symbol(field,cv,ds)
            assert got.tolist()==msg,(field,m)
            lo,hi=fields.invert(field,cv,got)
            ranks,K=fields.rank_info(field,cv,got)
            assert fields.unrank(field,cv,ranks).tolist()==msg
            assert fields.bit_width(cv).tolist()==[m.bit_length()]*len(ds)
            for d,s,l,h,r,k in zip(ds,msg,*[a.tolist() for a in (lo,hi,ranks,K)]):
                assert 0<=l<=d<=h<=m
                assert book(field,m,l)==s==book(field,m,h)
                assert l==0 or book(field,m,l-1)!=s
                assert h==m or book(field,m,h+1)!=s
                if field=='exact':
                    assert (l,h,r,k)==(d,d,d,m+1)
                else:
                    assert (l,h)==(classes[s][0],classes[s][-1])
                    assert r==sorted(classes).index(s) and k==len(classes)
                checks['forward_and_inverse']+=1
            max_code={'stock':0,'flag':1,'balanced':1,'small':1,'exact':m}.get(field,7)
            bad=[-1,max_code+1]+([] if field=='exact' else list(set(range(max_code+1))-set(msg)))
            for b in bad:
                denied(fields.invert,field,[m],[b])
                denied(fields.rank_info,field,[m],[b])
                checks['unreachable_codes']+=1
            denied(fields.unrank,field,[m],[int(K[0])])
            checks['unreachable_ranks']+=1
        if m%32==0:time.sleep(.07)
    print('codebooks',dict(checks),flush=True)


def histories():
    # Enumerate multisets of the ten possible runs by multiplicity, pruning
    # only when an occupied tick would exceed the population bound of two.
    choices=list(itertools.combinations(range(5),2))
    def rec(i,x,v):
        if i==len(choices):
            yield tuple(x),tuple(v)
            return
        a,z=choices[i]
        for q in range(3-max(x[a:z])):
            y=list(x)
            for t in range(a,z):y[t]+=q
            yield from rec(i+1,y,v+[(a,z)]*q)
    yield from rec(0,[0]*4,[])


def obs(runs):
    x=tuple(sum(a<=i<e for a,e in runs) for i in range(4))
    r=tuple(sum(a<i<e for a,e in runs) for i in range(4))
    P=tuple(sum(max(0,e-a-b) for a,e in runs) for b in range(1,5))
    return x,r,P


def build(x,r,young):
    alive,closed=[],[]
    for t,stock in enumerate(x):
        alive.sort(reverse=young)
        closed.extend((s,t) for s in alive[r[t]:])
        alive=alive[:r[t]]+[t]*(stock-r[t])
    return tuple(closed+[(s,4) for s in alive])


def classes():
    import screen,windows
    seen=list(histories())
    assert len(seen)==len(set(seen))==405
    allstock_failures=0
    computed={}
    for j in range(5):
        source=[(x,a) for x,a in seen if all(s<=j for s,_ in a)]
        for field in fields.FIELDS:
            grouped=defaultdict(list)
            for x,a in source:
                y,r,p=obs(a)
                assert y==x
                code=tuple(book(field,min(x[t-1:t+1]),min(x[t-1:t+1])-r[t])
                           for t in range(1,min(4,j+1)) if min(x[t-1:t+1])>0)
                grouped[x,code].append((r,p))
            for (x,code),vectors in grouped.items():
                stocks=np.asarray(x,dtype=np.int64)
                lo,hi=screen.decode(field,stocks,j,np.asarray(code,dtype=np.int64))
                rs,ps=zip(*vectors)
                for allowed,young,fn in ((lo,True,min),(hi,False,max)):
                    rr=tuple(fn(col) for col in zip(*rs))
                    assert tuple(allowed)==rr,(field,x,j,code,rr,allowed)
                    y,r,wit=obs(build(x,rr,young))
                    assert y==x and r==rr and (r,wit) in vectors
                    assert wit==tuple(fn(col) for col in zip(*ps))
                    checks['simultaneous_witnesses']+=1
                key=x,tuple(lo),tuple(hi)
                if key not in computed:
                    computed[key]=[windows.endpoints(stocks,lo,hi,b) for b in range(1,5)]
                for b,((low,high,B),vals) in enumerate(zip(computed[key],zip(*ps)),1):
                    assert (int(low.sum()),int(high.sum()))==(min(vals),max(vals))
                    assert 0<=B<=min(vals)
                    # Mutation check. The all-stock receiver can replace every
                    # unit on each tick inside the year. Any positive lower
                    # endpoint there provides an explicit counterexample.
                    if j==4 and min(vals)>0 and field!='stock':
                        allstock_failures+=1
                    checks['field_class_horizons']+=1
            checks['field_classes']+=len(grouped)
        time.sleep(.12)
    assert allstock_failures>0
    checks['all_stock_mutant_caught']=allstock_failures
    print('history classes',dict(checks),flush=True)


def ties():
    import screen
    for p in range(101):
        for t in [100,100*123456789,100*(2**54+7)]:
            border=p*(t//100)
            assert screen.verdict(border,border,t,p)=='accept'
            if p>0:assert screen.verdict(border-1,border,t,p)=='accept'
            if p<100:
                assert screen.verdict(border+1,border+1,t,p)=='reject'
                assert screen.verdict(border,border+1,t,p)=='abstain'
            checks['integer_thresholds']+=1
    assert screen.verdict(0,0,0,10) is None
    print('threshold cases',checks['integer_thresholds'],flush=True)


if __name__=='__main__':
    assert __debug__
    books()
    if '--books-only' not in sys.argv:
        classes()
        ties()
    print('PASS',dict(checks))
