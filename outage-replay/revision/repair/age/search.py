"""Additional exploratory tests on the residual age-only histories.
No source data. Auxiliary temporal information from compatible age thresholds.
"""
from limits import guard,preflight
import json,sys
import numpy as np
from decode import histories
from windows import extreme,trailing
from bounds import lag

def stronger(x,r,a,k):
    A={0:x,**a}
    upper=np.minimum(extreme(a[6],2*k+1),a[12]+extreme(a[6]-a[12],2*k+1))
    best=upper.copy()
    def candidate(c):
        nonlocal best
        best=np.minimum(best,c)
    out={'lag3':int(upper.sum())}
    # Every 12h entrance inside [u+1,t] is from [6,12) at u if
    # t-u<=2h. It is not among current survivors aged [8,12).
    inc=np.maximum(0,a[12]-lag(a[12],1))
    for p in range(1,2*k+1):
        candidate(a[12]+lag(a[6]-a[12],p)-trailing(inc,p))
    out['force']=int(best.sum())
    # A future [g,H) band lies entirely in a prior [h,8-p) strip.
    for h in [0,1,3,6]:
        for p in range((8-h)*k+1):
            for H in [12,24]:
                for g in [3,6,12]:
                    if g>=H: continue
                    for q in range((H-8)*k,(g-h)*k-p+1):
                        candidate(lag(A[h],p)-lag(A[g]-A[H],-q))
    out['cross']=int(best.sum())
    # Per-tick can infer that some continuous carries exist from age data.
    # A_h(t+u) crosses into t for 0 <=u<h.
    ell=np.maximum.reduce([extreme(v[::-1],k*h,True)[::-1] for h,v in a.items()])
    assert np.all(ell<=r)
    death=np.r_[x[:-1]-ell[1:],x[-1]]
    future=trailing(death[::-1],4*k)[::-1]
    candidate(lag(a[12],-4*k)+future)
    candidate(a[12]+lag(trailing(x-ell,4*k),8*k))
    out['inferred']=int(best.sum())
    return out

if __name__=='__main__':
    preflight()
    rows={(r['key'],r['minutes']):r for r in map(json.loads,open(sys.argv[1]+'/screen.jsonl'))}
    open_keys={key+'_'+str(m) for (key,m),row in rows.items()
               if 10*row['bounds']['lag3'][0]<=row['T']<10*row['bounds']['lag3'][1]}
    for key,m,(x,r,a) in histories(sys.argv[1],open_keys):
        row=rows[key,m]
        results=stronger(x,r,a,60//m)
        assert min(results.values())>=row['P']
        print(key,m,row['P'],row['T']//10,results)
    print(guard())
