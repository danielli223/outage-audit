"""Exploratory bounds. No paired outcomes enter solve(). Inputs are exact grid counts."""
import numpy as np
from windows import extreme, trailing, Grid

def lag(values, dt):
    if dt == 0:
        return values
    out = np.zeros_like(values)
    if dt > 0:
        out[dt:] = values[:-dt]
    else:
        out[:dt] = values[-dt:]
    return out

def cover(a,k,begin,end,cache,starts=None):
    """Upper bound on ages [begin,end) using partitions at integer hours.
    A cohort in [i,j) now was contained in [u,v) h hours before for
    max(0,j-v)<=h<=i-u. Minimize over all grid-aligned such lags, and
    allow splitting at every integer age. If given start maxima, cap each
    single-hour strip by the corresponding number of starts.
    """
    cuts = (0,1,3,6,12)
    best={begin:np.zeros_like(a[0])}
    for j in range(begin+1,end+1):
        opts=[]
        for i in range(begin,j):
            if (i,j) in cache:
                val=cache[i,j]
                if starts is not None:
                    val=np.minimum(val,lag(trailing(starts,(j-i)*k),i*k))
                opts.append(best[i]+val)
                continue
            caps=[]
            for u in cuts:
                if u>i:
                    break
                for v in cuts:
                    if v-u<j-i:
                        continue
                    first = max(0,j-v)
                    last = i-u
                    if last>=first:
                        key = u,v,last-first
                        if key not in cache:
                            cache[key]=extreme(a[u]-a[v],(last-first)*k+1)
                        caps.append(lag(cache[key],first*k))
                        # Larger v gives a weaker bound at shared lags, but
                        # can cover additional lags while v < j.
                        if v>=j:
                            break
            cache[i,j]=np.minimum.reduce(caps)
            if starts is not None:
                caps.append(lag(trailing(starts,(j-i)*k),i*k))
            opts.append(best[i]+np.minimum.reduce(caps))
        best[j]=np.minimum.reduce(opts)
    return best[end]

def solve(x,a,k,flag,exact,J):
    assert set(a)=={1,3,6,12,24,48}
    g=Grid(x)
    assert 0<g.T<=10**12 and int(x.max())<10**8 and k in (2,4)
    A={**a,0:x}
    floor=extreme(a[12][::-1],4*k+1,True)[::-1]
    ceil=extreme(a[6],2*k+1)
    laglo=np.maximum(floor, a[6]-lag(extreme(a[3]-a[6],k+1),2*k))
    laghi=np.minimum(ceil, a[12]+extreme(a[6]-a[12],2*k+1))
    # Apply cohort support on the year-end tail.
    laglo[J+8*k:]=x[J+8*k:]
    cache={}
    striplo=np.maximum(laglo,a[6]-cover(A,k,6,8,cache))
    striphi=np.minimum(laghi,a[12]+cover(A,k,8,12,cache))
    def block(z):
        return np.add.reduceat(z,g.cuts)
    totals={h:block(a[h]) for h in (3,6,12,24)}
    p3,p6,p12,p24=[totals[h] for h in (3,6,12,24)]
    cl=np.maximum.reduce([p12,(5*p6-2*p3+2)//3,(4*p12-p24+2)//3])
    cu=(2*p6+p12)//3
    result={}
    def save(name,l,u):
        assert np.all((0<=l)&(l<=u)&(u<=x)),name
        lb=np.maximum(block(l),cl)
        ub=np.minimum(block(u),cu)
        assert np.all(lb<=ub)
        result[name]=(int(lb.sum()),int(ub.sum()))
    save('block',floor,ceil)
    # Three timelines alone support laglo, laghi. No convex comparison here.
    result['lag3']=(int(laglo.sum()),int(laghi.sum()))
    save('lag4',laglo,laghi)
    save('strip5',striplo,striphi)
    for name,(lo,hi) in [('flag',flag),('exact',exact)]:
        l,u,_=g.endpoints(g.message(lo,hi),8*k)
        result[name]=(int(l.sum()),int(u.sum()))
        ages=result['strip5']
        result['inter_'+name]=(max(int(l.sum()),ages[0]),min(int(u.sum()),ages[1]))
        # Count paths reaching age 6 two hours ago, excluding all possible
        # deaths through t. Similarly account forward for those reaching 12.
        death=lag(x,1)-lo
        jointlo=np.maximum.reduce([striplo,l,lag(a[6],2*k)-trailing(death,2*k)])
        through=lag(trailing(death,4*k),-4*k)
        # Use virtual closure death at n, accounting for all terminal stock.
        through[-4*k:]=np.cumsum(np.r_[death[1:],x[-1]][::-1])[::-1][-4*k:]
        jointhi=np.minimum.reduce([striphi,u,lag(a[12],-4*k)+through])
        # Tighter start-count caps on any strip. With exact carries these
        # are counts of all starts in each time interval.
        starts=x-lo
        jointlo=np.maximum(jointlo,a[6]-cover(A,k,6,8,cache,starts))
        jointhi=np.minimum(jointhi,a[12]+cover(A,k,8,12,cache,starts))
        save('joint_'+name,jointlo,jointhi)
    return result
