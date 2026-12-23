"""Independent integer check, no optimizer, raw source, or author verifier."""
import os,sys,time,resource,json,csv,gzip,struct,zipfile,hashlib
from pathlib import Path
from collections import Counter,deque
from itertools import accumulate
stamp=time.monotonic()
assert sys.flags.optimize==0 and os.getpriority(os.PRIO_PROCESS,0)>=15
assert all(os.environ[k]=='1' for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'])
def guard():
    elapsed=time.monotonic()-stamp
    assert time.process_time()<85 and elapsed<295
    assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)<575*1024**2
    time.sleep(max(0,time.process_time()/0.32-elapsed))
R=Path(__file__).resolve().parents[1]
E=R/'paired-repair'/'exact'
def rows(path):
    with open(path) as f:
        return list(csv.DictReader(f))
ref={t['key']+'_'+t['m']:t for t in rows(R/'repair-7/continuous.csv') if t['ages']=='both'}
stat={z['key']:z for z in rows(E/'exact.csv')}
time_out={z['key']:z for z in rows(E/'elapsed.csv')}
data=gzip.decompress((E/'pairs.json.gz').read_bytes())
print('pairs',hashlib.sha256(data).hexdigest())
pairs=json.loads(data)
assert len(ref)==472 and set(stat)==set(time_out)==set(pairs)=={k for k,v in ref.items() if v['shift']=='?'}
assert len(pairs)==18 and sum(map(len,pairs.values()))==42378
assert all((R.parent/p).is_file() for p in json.loads((E/'packet-files.json').read_text()))
def fields(buf):
    n,k=struct.unpack_from('<II',buf)
    assert k==7
    p=8
    arr=[]
    for c in range(k):
        z=struct.unpack_from('<I',buf,p)[0]; p+=4
        def column(q,sz,sign):
            return [int.from_bytes(buf[q+j:q+z*sz:z],'little',signed=sign) for j in range(z)]
        times=accumulate(column(p,2,False));vals=column(p+2*z,4,True);p+=6*z
        a=[0]*n
        for t,v in zip(times,vals): a[t]=v
        arr.append(a if c<2 else list(accumulate(a)))
    assert p==len(buf)
    x=list(accumulate(a-b for a,b in zip(*arr[:2])))
    return [x,[a-b for a,b in zip(x,arr[0])]]+arr[2:]
def tally(runs,h,n):
    y=[0]*(n+1)
    for i,j,c in runs:
        if i+h<j:y[i+h]+=c;y[j]-=c
    z=list(accumulate(y))
    assert z[-1]==0
    return z[:-1]
def dense(a,n):
    assert len(a)==len(dict(a))
    d=[0]*n
    for i,v in a:
        assert 0<=i<n and type(v)==int
        d[i]=v
    return d
def pref(a):return [0]+list(accumulate(a))
def checksets(key,allfields):
    row=stat[key];clock=time_out[key];m=int(key.split('_')[1]);step=m*60
    g=360//m;b=480//m;J=366*1440//m
    base=pairs[key];x,r,a1,a3,z,w,a24=allfields;n=len(x)
    D=int(clock['D'])
    assert D*1000==int(row['D_ms'])==int(ref[key]['C_ms'])
    assert sum(x)==int(row['T'])
    for h,a in zip((0,1,60//m,180//m,g,2*g,4*g),allfields):
        assert tally(base,h,n)==a
    # Build old runs in LIFO order, matching the retained elapsed verifier.
    runs=[];incs=[];old=deque()
    for t,(a,c) in enumerate(zip([0]+w,w+[0])):
        if c>a:old.append((t-2*g,c-a));incs.append((t,c-a))
        while c<a:
            i,v=old.pop();q=min(v,a-c);runs.append((i,t,q));a-=q
            if v>q:old.append((i,v-q))
    assert not old
    C=[v-u for v,u in zip(x,z)];M=[v-u for v,u in zip(z,w)]
    for t,c in incs:
        for u in range(t-g,t):
            C[u-g]-=c; M[u]-=c
    assert min(C+M)>=0
    fixed=sum(c for _,c in incs)
    cert=json.loads(gzip.decompress((E/'fit-03'/(key+'.json.gz')).read_bytes()))
    layouts={}
    for tag,sig,threshold in [('L',1,b),('U',-1,b),('L_shift',1,b+1),('U_shift',-1,b-1)]:
        d=cert[tag]; q=d['den']; assert type(q)==int and q>0
        u=dense(d['prefix'],n);v=dense(d['band'],n)
        assert max(u)<=0
        cost=sum(c*p for c,p in zip(C,u))+sum(c*p for c,p in zip(M,v))
        U,V=pref(u),pref(v); c0=pref([int(i==0) for i in C])
        cols=0
        for start in range(min(J+1,n-g)):
            i=start+g
            if c0[i]!=c0[start]:continue
            for j in range(i+1,min(n,i+g)+1):
                if not M[j-1]:break
                cols+=1
                assert U[i]-U[start]+V[j]-V[i]<=sig*q*max(0,j-start-threshold)
        assert cols==int(row['variables'])
        const=sum(w)+(2*g-threshold)*fixed
        assert sig*q*(int(row[tag+'_exact'])-const)==cost==sig*q*d['opt']
        assert d['total']==int(row[tag+'_exact'])
        partial=runs+d['medium']
        fill=[a-c for a,c in zip(x,tally(partial,0,n))]
        assert min(fill)>=0
        full=partial+[(t,t+1,c) for t,c in enumerate(fill[:J]) if c]
        for t in range(J,n):
            f=fill[t]-(fill[t+1] if t+1<n else 0)
            assert f>=0
            if f:
                assert t<J+g
                full.append((J,t+1,f))
        assert all(0<=i<=J and i<j<=n and c>0 and all(type(l)==int for l in (i,j,c)) for i,j,c in full)
        for h,a in [(0,x),(g,z),(2*g,w)]: assert tally(full,h,n)==a
        assert sum(c*max(j-i-threshold,0) for i,j,c in full)==d['total']
        layouts[tag]=full
        guard()
    # Verify original elapsed formulas, then test whether spare visible time can absorb all filler at unchanged excess.
    def timer(a,high,which,pad):
        total=exc=spare=0
        for i,j,c in a:
            t=(i-1)*step+1 if high and j-i>=b else i*step-1
            s=max(0,t);e=j*step-1 if high and j-i>=b else (j-1)*step+1
            assert (i-1)*step<s<=i*step and (j-1)*step<e<=j*step and 0<=s<J*step and s<e
            total+=(e-s)*c
            exc+=max(e-s-28800,0)*c
            spare+=c*max(0,min(28800,j*step-max(0,(i-1)*step+1))-(e-s))
        left=D-total
        assert left==int(clock[pad])>=0 and exc==int(clock[which])
        v,h=divmod(left,step-2)
        assert v*(step-2)+h==left and 0<=h<step-2<28800
        assert left<=spare
        need=left
        total2=excess2=mass2=0
        for i,j,c in a:
            t=(i-1)*step+1 if high and j-i>=b else i*step-1
            s=max(0,t);e=j*step-1 if high and j-i>=b else (j-1)*step+1
            extra=max(0,min(28800,j*step-max(0,(i-1)*step+1))-(e-s))
            grant=min(need,extra*c)
            need-=grant
            part,rem=divmod(grant,c)
            for delta,count in ((part,c-rem),(part+1,rem)):
                if count==0:continue
                assert 0<=delta<=extra
                e2=min(e+delta,j*step)
                s2=s-(delta-(e2-e))
                assert 0<=s2<e2 and s2<J*step
                assert (s2+step-1)//step==i and (e2+step-1)//step==j
                assert max(e2-s2-28800,0)==max(e-s-28800,0)
                for h in (1,3,6,8,12,24,48):
                    assert (s2+3600*h+step-1)//step==i+h*60//m
                total2+=(e2-s2)*count
                excess2+=max(e2-s2-28800,0)*count
                mass2+=count
        assert need==0 and total2==D and excess2==exc and mass2==sum(c for _,_,c in a)
        return exc,left,need
    original=[timer(base,False,'short','filler_short'),timer(base,True,'long','filler_long')]
    varied=[timer(layouts['L_shift'],False,'reassigned_short','filler_low'),timer(layouts['U_shift'],True,'reassigned_long','filler_high')]
    for group,name in [(original,'original_opposite'),(varied,'reassigned_opposite')]:
        assert int(group[0][0]*10<=D<group[1][0]*10)==int(clock[name])
    assert (varied[0][0]*10<=D<varied[1][0]*10)==(clock['result']=='opposite')
    if clock['result']=='A':assert int(row['U_shift_exact'])*step*10<=D
    # Independent lower bound for fixed sampled pairings.
    low=sum(max(j-i-b-1,0)*step*c for i,j,c in base)
    print(key,'dualcols',cols,'fixed lower slack x10',10*low-D,'old/new filler %',*[round(100*f/D,3) for _,f,r in original+varied],'residual after no-filler construction',*[r for _,f,r in original+varied])
    guard()
seen=set()
for p in sorted((R/'repair/age/run-01').glob('series-*.zip')):
    with zipfile.ZipFile(p) as z:
        for key in z.namelist():
            if key not in stat:continue
            checksets(key,fields(z.read(key)))
            seen.add(key)
assert seen==set(stat)
for m in ('15','30'):
    counts=Counter(); exposure=Counter()
    for k,r in ref.items():
        if r['m']!=m:continue
        D=int(r['C_ms']);d=int(m)*60000
        label='A' if 10*int(r['U_shift'])*d<=D else 'R' if 10*int(r['L_shift'])*d>D else '?'
        assert label==r['shift']
        if label=='?':label=time_out[k]['result']
        counts[label]+=1;exposure[label]+=D
    print(m,counts,exposure)
print('All 72 no-filler timing assignments retain visible run counts, exact excess and D')
guard()
