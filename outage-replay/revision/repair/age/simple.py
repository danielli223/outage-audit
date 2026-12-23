"""Check added simple joint upper bounds on all remaining lagged age cases."""
from limits import guard,preflight
from decode import histories
import json,sys,numpy as np
from windows import Grid,extreme,trailing
from bounds import lag

def variants(x,r,a,k):
    g=Grid(x)
    l=np.maximum(extreme(a[12][::-1],4*k+1,True)[::-1],a[6]-lag(extreme(a[3]-a[6],k+1),2*k))
    u=np.minimum(extreme(a[6],2*k+1),a[12]+extreme(a[6]-a[12],2*k+1))
    l[(366*24+8)*k:]=x[(366*24+8)*k:]
    ret={'lag3':(int(l.sum()),int(u.sum()))}
    for name,lo,hi in [('flag',np.where(r==g.m,g.m,0),g.m-(r<g.m)),('exact',r,r)]:
        L,U,_=g.endpoints(g.message(lo,hi),8*k)
        d=np.r_[x[:-1]-lo[1:],x[-1]]
        future=trailing(d[::-1],4*k)[::-1]
        # Surviving through 4 future hours implies age >=12 at that tick.
        next_age=lag(a[12],-4*k)+future
        starts=x-lo
        recent=a[12]+lag(trailing(starts,4*k),8*k)
        for v,z in {'adj':U,'ends':next_age,'starts':recent,'both':np.minimum(next_age,recent),
                    'all':np.minimum.reduce([next_age,recent,U])}.items():
            ret[name+'_'+v]=(int(l.sum()),int(np.minimum(u,z).sum()))
    return ret

if __name__=='__main__':
    preflight()
    rows={(r['key'],r['minutes']):r for r in map(json.loads,open(sys.argv[1]+'/screen.jsonl'))}
    for key,minutes,(x,r,a) in histories(sys.argv[1]):
        row=rows[key,minutes]
        variants_=variants(x,r,a,60//minutes)
        assert list(variants_['lag3'])==row['bounds']['lag3']
        assert all(l<=row['P']<=u for l,u in variants_.values())
        if 10*variants_['lag3'][0]<=row['T']<10*variants_['lag3'][1]:
            print(key,minutes,'accept if <=',row['T']//10,{tag:p[1] for tag,p in variants_.items()})
        guard()
    print('checked',len(rows),guard())
