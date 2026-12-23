"""Anonymous counts only, for companion coding and sensitivity calculations."""
import csv
import math
import numpy as np
from windows import Grid, witness, trailing
from fields import symbol, rank_info, bit_width

other=('small','balanced','uniform','reserved','dyadic','sqrt')
daily_fields=['key','day','M','q','V']+[v+'_'+f for f in other for v in ('q','V')]
hist_fields=['key','lower','upper','max_m','max_m0','max_d','drop_flag','drop_exact','rise_exact']
def changes(m,r,eligible,b):
    # Increase one exact upper carry to capacity. Only unique window minima
    # can move. Sum all effects by the unique minimizing boundary.
    z=np.lib.stride_tricks.sliding_window_view(np.pad(r,(b-1,0)),b)
    minima=np.partition(z,1)[:,:2]
    j=np.arange(len(r))-b+1+z.argmin(axis=1)
    keep=(j>=0)&(minima[:,1]>minima[:,0])
    t=j[keep]
    diff=np.minimum(minima[keep,1],m[t])-minima[keep,0]
    out=np.zeros_like(m)
    np.add.at(out,t,diff)
    return int(out[eligible].max(initial=0))

def companion(key,g,r,J,flag,daily,hist):
    x,m=g.x,g.m
    allpos=np.arange(len(x))
    eligible=(m>0)&(allpos<=J)
    t=allpos[eligible]
    a=m[t]
    d=a-r[t]
    days=t//96
    groups,cuts,counts=np.unique(days,return_index=True,return_counts=True)
    def sums(v):
        return np.add.reduceat(v,cuts)
    q=d>0
    cols=[groups,counts,sums(q),sums(bit_width(a-1)*q)]
    for f in other:
        ranks,K=rank_info(f,a,symbol(f,a,d))
        positive=ranks>0
        cols.extend([sums(positive),sums(bit_width(np.maximum(0,K-2))*positive)])
    for row in zip(*(v.tolist() for v in cols)):
        daily.writerow([key,*row])
    nlen=[]
    for youngest in (True,False):
        s,e,w=witness(x,r,youngest).T
        nlen.append(len(np.unique(e-s)))
    drops=[]
    for lo,hi in (flag,(r,r)):
        L,U,_=g.endpoints(g.message(lo,hi),32)
        decrement=trailing(L[::-1],32)[::-1]
        drops.append(int(decrement[eligible&(lo>0)].max(initial=0)))
    stockU=g.endpoints(g.message(m,m),32)[1]
    rise=''
    if 10*int(U.sum())<=g.T<10*int(stockU.sum()):
        rise=changes(m,r,eligible,32)
    hist.writerow([key,*nlen,int(a.max(initial=0)),int(a[~q].max(initial=0)),
                   int(d.max(initial=0)),*drops,rise])

def price(x,series,k):
    # A changed count is encoded relative to the previous count clipped to
    # current stock (reset predictor at each daily boundary for daily batches).
    # Nondefaults have x possible symbols. Price the full report, including
    # the requested subset of age series, not the common stock.
    prices={}
    active=x>0
    widths=bit_width(x)
    others=bit_width(np.maximum(0,x-1))
    choices={'age8':(8,),'age2':(6,12),'age3':(3,6,12),
             'age4':(3,6,12,24),'age5':(1,3,6,12,24),'age6':(1,3,6,12,24,48)}
    for name,cuts in [('whole',np.array([0])),('daily',np.arange(0,len(x),24*k))]:
        def sums(v):
            return np.add.reduceat(v,cuts)
        M=sums(active)
        w=bit_width(np.maximum(0,M-1))
        count=bit_width(M)
        dense=sums(widths)
        index={}
        enum={}
        for h,a in series.items():
            pred=np.r_[np.int64(0),a[:-1]]
            pred[cuts]=0
            mark=a!=np.minimum(pred,x)
            q=sums(mark)
            v=sums(others*mark)
            index[h]=count+q*w+v
            def rank_bits(m,p):
                return (math.comb(m,p)-1).bit_length()
            bits=np.fromiter((rank_bits(m,p) for m,p in zip(M.tolist(),q.tolist())),np.int64)
            enum[h]=count+bits+v
        for label,fields in choices.items():
            for layout,bits in [('dense',len(fields)*dense),('index',sum(index[h] for h in fields)),
                                ('enum',sum(enum[h] for h in fields))]:
                prices[name+'_'+label+'_'+layout]=int(((bits+7)//8).sum())
    return prices
