"""Reprice 2024 primary histories at equal payload, stock, latency and framing conventions."""
from paired_checks import *
from fields import bit_width
def price(x,series,pad=False):
    # With pad=True, use a common history-day boundary and a transmitted header.
    cuts=np.arange(0,len(x),96) if pad else np.array([0])
    def sums(z):return np.add.reduceat(z,cuts)
    M=sums(x>0);T=sums(x)
    tally=bit_width(M);cost=bit_width(np.maximum(x-1,0))
    data={};qbits={};reset={}
    for h,A in series.items():
        prev=np.r_[np.int64(0),A[:-1]]
        for restart in (False,True):
            if restart:prev[cuts]=0
            miss=(np.minimum(prev,x)!=A)
            q=sums(miss)
            values=sums(cost*miss)
            rank=np.array([(math.comb(m,k)-1).bit_length() for m,k in zip(M.tolist(),q.tolist())])
            (reset if restart else data)[h]=tally+rank+values
        qbits[h]=sums(A)
        assert (qbits[h]<=T).all()
    result=dict(days=int((T>0).sum()))
    def length(v):return int(((v+7)//8).sum())
    for name,cut in [('six',[6]),('eight',[8]),('twelve',[12]),('pair',[6,12]),('all3',[6,8,12])]:
        result[name]=length(sum(data[h] for h in cut))
        result[name+'_reset']=length(sum(reset[h] for h in cut))
        result[name+'_sums']=length(len(cut)*bit_width(T))
        result[name+'_bit']=length(len(cut)*(T>0))
    # Flag and exact carry reports use the same framing and the last pre-midnight stock.
    r=price.r
    m=np.minimum(x,np.r_[np.int64(0),x[:-1]])
    g=(m>0)&(np.arange(len(x))<=35136);change=g&(r<m)
    N=sums(g);q=sums(change)
    flags=bit_width(N)+np.array([(math.comb(m,k)-1).bit_length() for m,k in zip(N.tolist(),q.tolist())])
    result['flag']=length(flags)
    result['exact']=length(flags+sums(bit_width(np.maximum(m-1,0))*change))
    # Given a day of receipt, exact cumulative bits only answer on the received prefixes.
    for h in series:
        assert qbits[h].sum()==series[h].sum()
    return result
def run():
    dest.mkdir(exist_ok=False)
    records=[]
    earlier={r['key']:r for r in csv.DictReader((trans/'run24-01/base.csv').open()) if r['m']=='15'}
    for key,ref in earlier.items():
        guard(75<<20)
        with np.load(D/'transfer-r9-2024-01'/(key+'.npz')) as inp:
            x,r,J,z,w,q,v=grid(inp['s'],inp['e'],inp['w'],2024,15)
        price.r=r
        assert int(x.sum())==int(ref['T']) and int(q.sum())==int(ref['P'])
        for pad in (False,True):
            result=price(x,{6:z,8:q,12:w},pad)
            records.append(dict(key=key,batch='day' if pad else 'whole',T=int(x.sum()),P6=int(z.sum()),P8=int(q.sum()),P12=int(w.sum()),**result))
    save(records,'charges.csv')
    for level in ('whole','day'):
        group=[r for r in records if r['batch']==level]
        total={k:sum(r[k] for r in group) for k in result}
        print(level,total, 'header_16=',16*total['days'])
        if level=='whole':assert tuple(total[k] for k in ['flag','exact','six','pair','eight','eight_sums','eight_bit'])==(68768,127458,424237,702680,355011,711,236)
        else:assert tuple(total[k] for k in ['flag','exact'])==(143605,201483)
    print('T and sums',*(sum(r[k] for r in group) for k in ['T','P6','P8','P12']))
    print('truth 6,8,12 accepted',*(sum(10*r[f'P{h}']<=r['T'] for r in group) for h in [6,8,12]),guard())
if __name__=='__main__':run()
