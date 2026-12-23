"""Read-only verification. Solver-independent integer arithmetic on all certificates."""
import csv,gzip,json,sys
from pathlib import Path
from collections import Counter
from itertools import accumulate
root=Path(__file__).resolve().parents[2]
here=Path(__file__).resolve().parent
age=root/'repair/age'
sys.path.insert(0,str(age))
from limits import preflight,guard
preflight()
from decode import histories
import numpy as np

def input_rows():
    with (root/'repair-7/continuous.csv').open() as f:
        rows=[r for r in csv.DictReader(f) if r['ages']=='both' and r['shift']=='?']
    cases={r['key']+'_'+r['m']:r for r in rows}
    assert len(cases)==len(rows)==18
    return cases

def recover(q,g,J):
    # LIFO old intervals, independent of the fit's FIFO convention.
    old=[]
    stack=[]
    last=0
    for t,c in enumerate(q+[0]):
        if c>last:
            assert 0<=t-2*g<=J
            stack.append((t-2*g,c-last))
        while c<last:
            s,r=stack.pop()
            take=min(r,last-c)
            old.append((s,t,take))
            if r>take:stack.append((s,r-take))
            last-=take
        last=c
    assert not stack
    return old

def replay(runs,x,z,w,g,J):
    n=len(x)
    fields=[[0]*(n+1) for _ in range(3)]
    for s,e,c in runs:
        assert all(type(k)==int for k in (s,e,c))
        assert 0<=s<=J and s<e<=n and c>0
        for j,h in enumerate((0,g,2*g)):
            if s+h<e:
                fields[j][s+h]+=c
                fields[j][e]-=c
    for a,b in zip(fields,(x,z,w)):
        assert list(accumulate(a))==b+[0]

def dense(pairs,n):
    a=[0]*n
    for i,c in pairs:
        assert type(i)==type(c)==int and 0<=i<n and a[i]==0
        a[i]=c
    return a

def check(sol,x,z,w,g,J,lag,sign):
    n=len(x)
    old=recover(w,g,J)
    cap=[a-b for a,b in zip(x,z)]
    mid=[a-b for a,b in zip(z,w)]
    for s,e,c in old:
        for t in range(s,s+g):
            cap[t]-=c
            mid[t+g]-=c
    assert min(cap)>=0 and min(mid)>=0
    den=sol['den']
    assert type(den)==int and den>0
    u=dense(sol['prefix'],n)
    v=dense(sol['band'],n)
    assert max(u)<=0
    # Every possible medium interval is checked, including columns never
    # used in the primal. Prefix or band zeros rule out the others.
    columns=0
    for i,b in enumerate(mid):
        if not b or i<g or i>J+g or min(cap[i-g:i])==0:continue
        cost=sum(u[i-g:i])
        for t in range(i,min(i+g,n)):
            if mid[t]==0:break
            cost+=v[t]
            assert cost<=den*sign*max(t+1-i-lag,0)
            columns+=1
    obj=sum(c*vj+d*uj for c,vj,d,uj in zip(mid,v,cap,u))
    assert sign*sol['opt']*den==obj
    extra=sol['medium']
    for s,e,c in extra:
        assert 0<=s<=J and g<e-s<=2*g and e<=n and c>0
        for t in range(s,s+g):cap[t]-=c
    assert min(cap)>=0 and all(c==0 for c in cap[J+g:])
    # The start cap is enforced directly on this witness, even though
    # the upper/lower proof relaxed the residual at the right boundary.
    fill=[(i,i+1,c) for i,c in enumerate(cap[:J]) if c]
    for t in range(J,n):
        drop=cap[t]-(cap[t+1] if t+1<n else 0)
        assert drop>=0
        if drop:fill.append((J,t+1,drop))
    runs=old+extra+fill
    replay(runs,x,z,w,g,J)
    excess=lambda a:sum(c*max(0,e-s-g-lag) for s,e,c in a)
    assert excess(extra)==sol['opt']
    assert excess(runs)==sol['total']==sol['opt']+excess(old)
    return runs,columns

def label(L,U,T):
    assert 0<=L<=U and T>0
    return 'A' if 10*U<=T else 'R' if 10*L>T else '?'

def generate(folder):
    known=input_rows()
    for k,m,(x,r,a) in histories(age/'run-01',only=known):
        key=k+'_'+str(m)
        g=360//m;J=366*1440//m
        with gzip.open(folder/(key+'.json.gz'),'rt') as f:cert=json.load(f)
        sets={}
        x,z,w=x.tolist(),a[6].tolist(),a[12].tolist()
        row=known[key]
        board={}
        board.update(key=key,T=sum(x),D_ms=int(row['C_ms']))
        for field,sign,off in [('L',1,0),('U',-1,0),('L_shift',1,1),('U_shift',-1,-1)]:
            sol=cert[field]
            runs,columns=check(sol,x,z,w,g,J,120//m+off,sign)
            sets[field]=runs
            board['variables']=columns
            board[field]=int(row[field])
            board[field+'_exact']=sol['total']
            board[field+'_gap']=sign*(sol['total']-int(row[field]))
            assert board[field+'_gap']>=0
            guard(64<<20)
        board['before']=label(board['L'],board['U'],sum(x))
        board['after']=label(board['L_exact'],board['U_exact'],sum(x))
        board['shift_after']=label(board['L_shift_exact']*m*60000,board['U_shift_exact']*m*60000,int(row['C_ms']))
        assert board['before']=='?' or board['before']==board['after']
        yield key,board,sets,(x,z,w),row
if __name__=='__main__':
    data=[board for _,board,*_ in generate(Path(sys.argv[1]))]
    assert len(data)==18
    out=csv.DictWriter(sys.stdout,list(data[0]),lineterminator='\n')
    out.writeheader();out.writerows(data)
