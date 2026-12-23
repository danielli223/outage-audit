"""Python 3.9+, standard library. Run without -O, from any working directory."""
from pathlib import Path
from collections import Counter, defaultdict, deque
from itertools import accumulate
import csv,gzip,sys,time
if not __debug__: raise RuntimeError('Run with assertions enabled.')
root=Path(__file__).resolve().parent
start=time.monotonic()
cpu=time.process_time()
def pause():
    # Conservative local pacing. --paced is optional and changes no calculation.
    if '--paced' not in sys.argv: return
    import resource
    ram=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
    used=time.process_time()-cpu
    assert ram<640*2**20 and used<89 and time.monotonic()-start<295
    time.sleep(max(0,used/.32-(time.monotonic()-start)))
def profiles(steps,n,J,method,upper):
    # Consume endings before same-tick starts. No change at an unlisted tick,
    # except for the stock-only lower bound through J, handled separately.
    live=deque(); previous=0
    durations=Counter()
    for t,x,r,m in steps+[(n,0,0,0)]:
        if method=='exact': carry=r
        elif method=='flag': carry=m if m==r else (m-1 if upper else 0)
        else: carry=m
        remove=previous-carry if live else 0
        while remove:
            s,c=live.pop() if upper else live.popleft()
            w=min(remove,c)
            durations[t-s]+=w
            remove-=w
            if w<c:
                (live.append if upper else live.appendleft)((s,c-w))
        if x>carry: live.append((t,x-carry))
        previous=x
    assert not live
    return durations
def tail_lower(steps,n,J):
    # All units get fresh starts at or before J. Only the tail can exceed one tick.
    lengths=Counter()
    y=0
    for t,x,r,m in steps+[(n,0,0,0)]:
        if t>J:
            assert x<=y
            lengths[t-J]+=y-x
        y=x
    return lengths
def excess(lengths,b):
    return sum((k-b)*w for k,w in lengths.items() if k>b)
def first(lengths,T):
    lo=0;hi=max(lengths)
    assert 10*excess(lengths,lo)>T
    while hi-lo>1:
        b=(lo+hi)//2
        if 10*excess(lengths,b)<=T:hi=b
        else:lo=b
    return hi
def label(l,u,T):
    return 'A' if 10*u<=T else 'R' if 10*l>T else '?'
summaries=defaultdict(Counter)
totals=defaultdict(Counter)
sensitive=Counter()
observed={}
ledger={}
patterns=Counter()
with gzip.open(root/'changes.csv.gz','rt') as f, (root/'ledger.csv').open() as g:
    events=csv.reader(f);next(events)
    for row in csv.DictReader(g):
        key=row.pop('key')
        r={k:int(v) for k,v in row.items() if v and not k.endswith('_decision')}
        T,m,n,J=(r[k] for k in ('T','minutes','n','J'))
        assert m in (15,30) and J==366*24*60//m and (key,m) not in ledger
        ledger[key,m]=r
        z=0;prev=-1;steps=[]
        for event in events:
            t,s,e=map(int,event)
            if t<0: assert (t,s,e)==(-1,0,0);break
            assert prev<t<n and s>=0 and 0<=e<=z and (s==0 or t<=J)
            carry=z-e;new=carry+s
            steps.append((t,new,carry,min(z,new)))
            z=new;prev=t
        else:raise AssertionError('unfinished changes')
        assert sum((v[0]-u[0])*u[1] for u,v in zip(steps,steps[1:]+[(n,)]))==T
        if key in ('K0048','K0103','K0153'):observed[key,m]=steps
        k=60//m
        menu=(2,4,8,12,24) if m==15 else (8,)
        earliest={}
        for name in ('stock','flag','exact'):
            for upper,end in [(False,'lo'),(True,'hi')]:
                d=tail_lower(steps,n,J) if (not upper and name=='stock') else profiles(steps,n,J,name,upper)
                if upper or name!='stock':assert excess(d,0)==T
                for h in menu:
                    assert excess(d,h*k)==r[f'{name}{h}_{end}'], (key,m,name,h,end)
                if upper and m==15 and name in ('stock','flag'):
                    earliest[name]=first(d,T)
            for h in menu:
                assert r[f'{name}{h}_lo']<=r[f'P{h}']<=r[f'{name}{h}_hi']
        if m==15:
            delta=earliest['stock']-earliest['flag']
            assert delta>=0
            patterns[delta]+=1
            for end in ('lo','hi'):
                v=[next((h for h in menu if 10*r[f'{name}{h}_{end}']<=T),None) for name in ('stock','flag')]
                sensitive[end,'changed']+=int(v[0]!=v[1])
                sensitive[end,'stock-none']+=int(v[0] is None)
                sensitive[end,'flag-none']+=int(v[1] is None)
        continuous='A' if 10*r['E']<=r['C'] else 'R'
        for name in ('stock8','flag8','exact8','balanced','small','uniform','reserved','dyadic','sqrt','basic','convex','planned','six','both','paired'):
            a,b=(r[name+'_lo'],r[name+'_hi']) if name!='paired' else (r['P8'],r['P8'])
            assert a<=r['P8']<=b
            ans=label(a,b,T);stats=summaries[m,name]
            stats[ans]+=1
            if name+'_decision' in row: assert ans==row[name+'_decision']
            if ans!='?':stats['time']+=T
            field=name.removesuffix('8')+'_block'
            if field in r:stats['block']+=int(label(r[field],b,T)!='?')
            if ans!='?' and ans!=continuous: stats['false'+ans]+=1
        a,b=r['exact8_lo'],r['exact8_hi']
        totals[m].update(T=T,C=r['C'],width=b-a)
        if 10*a<=T<10*b:
            totals[m].update(openT=T,openwidth=b-a,below10=T-10*a,above10=10*b-T,severe=int(100*a<=8*T<12*T<100*b))
        pause()
    assert next(events,None) is None and len(ledger)==472
for (m,name),z in sorted(summaries.items()):
    print(m,name,'A R ? false-A false-R',*[z[q] for q in ('A','R','?','falseA','falseR')])
    print('  time',round(100*z['time']/totals[m]['T'],2),'block',z['block'] or '-')
    assert z['A']+z['R']+z['?']==236
assert summaries[15,'exact8']['?']==52 and totals[15]['severe']==20
for m in sorted(totals): print(m,dict(totals[m]))
print('menu comparisons',dict(sensitive))
print('15 min, first guaranteed tick improvement and count',dict(patterns))
# Six full paired inputs are anonymous weighted (first tick, length) tables.
original=defaultdict(Counter)
with gzip.open(root/'cases.csv.gz','rt') as f:
    rows=csv.reader(f);next(rows)
    for key,m,s,k,w in rows:original[key,int(m)][int(s),int(s)+int(k)]+=int(w)
assert set(original)==set(observed)
def timeline(runs,lag):
    delta=[0]*(n+1)
    for (s,e),w in runs.items():
        assert 0<=s<=J and s<e<=n and w>=0
        if s+lag<e:delta[s+lag]+=w;delta[e]-=w
    return list(accumulate(delta))[:-1]
def check(alt,lags):
    for lag in lags:assert timeline(alt,lag)==timeline(base,lag)
    p=sum(timeline(alt,8*k))
    assert (10*p<=T)!=(10*P<=T)
    print('  same tick-lags',lags,'alternative',p)
    return p
for (key,m),base in sorted(original.items()):
    r=ledger[key,m];n,J,T,P=(r[q] for q in ('n','J','T','P8'));k=60//m
    x=timeline(base,0);carry=timeline(base,1)
    expected=[(t,v,carry[t],min(v,x[t-1] if t else 0)) for t,v in enumerate(x)
              if v!=carry[t] or (t>0 and x[t-1]!=carry[t])]
    assert expected==observed[key,m] and sum(timeline(base,8*k))==P
    print(key,m,'T P floor(T/10)',T,P,T//10)
    if key=='K0103' and m==15:
        alt=base.copy()
        for s,a,e,u in [(796,805,831,835),(21347,21352,21377,21394)]:
            assert alt[s,e] and alt[a,u]
            alt[s,e]-=1;alt[a,u]-=1;alt[s,u]+=1;alt[a,e]+=1
        assert check(alt,[0,1]+[h*k for h in (1,3,6,12,24,48)])==P+9
    if key=='K0048':
        assert not any(x[J:])
        alt=Counter({(s,e):w for (s,e),w in base.items() if e-s>12*k})
        for t,q in enumerate(timeline(alt,0)):
            if x[t]>q:alt[t,t+1]+=x[t]-q
        check(alt,[0,12*k,24*k,48*k])
    if key=='K0153':
        for g in (k,3*k,6*k):
            a=timeline(base,g)
            starts=[];alt=Counter();prev=0
            for t,v in enumerate(a+[0]):
                if v>prev:starts.append((t-g,v-prev))
                while prev>v:
                    s,count=starts.pop();take=min(count,prev-v)
                    alt[s,t]+=take;prev-=take
                    if take<count:starts.append((s,count-take))
                prev=v
            assert not starts
            spare=[v-q for v,q in zip(x,timeline(alt,0))]+[0]
            assert min(spare)>=0
            for t,w in enumerate(spare[:J]):
                if w:alt[t,t+1]+=w
            for t in range(J,n):
                d=spare[t]-spare[t+1];assert d>=0
                if d:alt[J,t+1]+=d
            check(alt,[0,g])
    pause()
print('All checks passed.')
