"""Small exact and deterministic checks on fabricated histories. No source data."""
from limits import guard,preflight
from replay import *
from statistics_support import changes
from bounds import lag
from windows import extreme

def case(n,k,runs,J=None):
    if J is None:
        J=n-1
    a={h:np.zeros(n,dtype=np.int64) for h in (0,1,3,6,8,12,24,48)}
    r=np.zeros(n,dtype=np.int64)
    for s,e,w in runs:
        assert 0<=s<=J and s<e<=n and w>0
        r[s+1:e]+=w
        for h in a:
            a[h][s+h*k:e]+=w
    x=a.pop(0)
    g=Grid(x)
    m=g.m
    truth=a.pop(8)
    flag=(np.where(m==r,m,0),m-(m>r))
    results=solve(x,a,k,flag,(r,r),J)
    P=int(truth.sum())
    assert all(0<=l<=P<=u<=g.T for l,u in results.values())
    if k==4:
        U=int(extreme(r,32).sum())
        eligible=(m>0)&(np.arange(n)<=J)
        brute=0
        for j in np.flatnonzero(eligible&(m>r)):
            rr=r.copy()
            rr[j]=m[j]
            brute=max(brute,int(extreme(rr,32).sum())-U)
        assert changes(m,r,eligible,32)==brute
    a[8]=truth
    old,_=_age(a,g.T,P,k,x,k*24)
    assert old['tight'][0]<=results['block'][0] and old['tight'][1]>=results['block'][1]
    assert results['lag4'][0]>=results['block'][0] and results['lag4'][1]<=results['block'][1]
    return results,old

def main():
    preflight()
    rng=np.random.default_rng(218951)
    for k in (4,2):
        results,old=case(20*k,k,[(0,7*k,1),(10*k,20*k,1)])
        assert old['tight']==[k,2*k] and results['lag3']==(2*k,2*k)
        print('M05',60//k,'minutes',old['tight'],results)
        for repeat in range(140):
            n=int(rng.integers(2,160))
            J=int(rng.integers(n))
            runs=[]
            for _ in range(rng.integers(1,18)):
                s=int(rng.integers(J+1))
                runs.append((s,int(rng.integers(s+1,n+1)),int(rng.integers(1,10))))
            case(n,k,runs,J)
            if repeat%15==0:
                guard()
    print('280 synthetic histories checked',guard())
    n=366*DAY
    rows=[(0,n+1,1),(n-1,n+10,5),(0,1,2),(0,2,3),(86400000,86400001,4)]
    df=pd.DataFrame(rows,columns=['s','e','w'])
    df['order']='test'
    from screen import analyze
    for k in (4,2):
        rec=analyze(df,2024,step_minutes=60//k,full=k==4)
        rec['key']='test'
        x,r,J,a=sample(df,k)
        result,g,flag=evaluate(rec,x,r,J,a,k)
        data=encode(x,r,[a[h] for h in (1,3,6,12,24)])
        assert len(x)==J+1 and x[J]==6 and J==366*24*k
        if k==4:
            companion('test',g,r,J,flag,csv.writer(io.StringIO()),csv.writer(io.StringIO()))
        print('checked leap-year, year-end, sparse coding and closures',k,len(data),guard())

from screen import _age
if __name__=='__main__':
    main()
