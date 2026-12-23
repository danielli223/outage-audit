"""Exploratory A6, A6/A12, common support, missing and correlated-error tests."""
from pathlib import Path
import csv,sys,math,json,hashlib
from collections import defaultdict,Counter
here=Path(__file__).resolve().parent
age=here.parent/'repair/age'
sys.path.insert(0,str(age))
from limits import preflight,guard
preflight()
from decode import histories
from check_final import independent_price
import numpy as np
from scipy.ndimage import minimum_filter1d,maximum_filter1d
def at(a,d):
    if d==0:return a
    v=np.zeros_like(a)
    if d>0:v[:-d]=a[d:]
    if d<0:v[-d:]=a[:d]
    return v
def span(a,l,r,op='min'):
    # s in [t+l,t+r]. Filter at the aligned centre with full zero padding.
    w=r-l+1
    left=max(0,-l);right=max(0,r)
    offset=left+l+w//2
    if op=='sum':
        y=np.r_[0,np.pad(a,(left,right)).cumsum()]
        return y[w+left+l:w+left+l+len(a)]-y[left+l:left+l+len(a)]
    f=minimum_filter1d if op=='min' else maximum_filter1d
    return f(np.pad(a,(left,right)),w,mode='constant',cval=0)[offset:offset+len(a)]
def profile(x,z,w,h,J,stress='',truth=None):
    # h ticks in 2 hours. Lower and upper boxes contain all possible counts.
    delta=((x>0)*1) if stress=='unit' else 0
    xl=x-delta;xu=x+delta
    def box(a):
        if stress=='missing':
            idx=(np.arange(len(x))%2)==1
            return np.where(idx,0,a),np.where(idx,x,a)
        return np.maximum(0,a-delta),np.minimum(xu,a+delta)
    zl,zu=box(z)
    spare=xu-zl
    rise=np.maximum(0,zl-at(zu,-1))
    # Subtract only mandatory entrants outside the contemporary [6,8) bin.
    room=spare-span(rise,1,3*h,'sum')
    assert room.min()>=0
    use=span(rise,1-h,0,'sum')
    raw=np.maximum(0,zl-span(spare,-3*h,-h))
    lo=np.maximum(0,zl-span(room,-3*h,-h)-use)
    hi=span(zu,-h,0)
    raw[J+4*h:]=xl[J+4*h:]
    lo[J+4*h:]=xl[J+4*h:]
    result={}
    for label in ('six','both'):
        if label=='both':
            wl,wu=box(w)
            old=span(wl,0,2*h,'max')
            separate=span(xu,-h,0)-at(np.maximum(0,zl-wu),2*h)
            hi=np.minimum.reduce([hi,separate,wu+span(zu-wl,-h,0)])
            if not stress:
                result['as_run']=(int(old.sum()),int(hi.sum()))
                old[J+4*h:]=xl[J+4*h:]
                result['same_support']=(int(old.sum()),int(hi.sum()))
            lo=np.maximum(lo,old);raw=np.maximum(raw,old)
        assert np.all((0<=raw)&(raw<=lo)&(lo<=hi)&(hi<=xu))
        if truth is not None:assert np.all((lo<=truth)&(truth<=hi))
        claim=zl-lo
        gap=np.maximum(0,claim+at(claim,-h)-at(spare,-2*h))
        if truth is not None:
            assert np.all(gap<=truth-lo+at(truth-lo,-h))
        base=int(lo.sum());upper=int(hi.sum())
        # Sum consecutive constraints in each parity independently, without overlap.
        # This also tests that the halved sum is conservative.
        mod=span_for_parity(gap,h)
        pair=base+(int(gap.sum())+1)//2
        assert pair<=base+mod
        if truth is not None:assert base+mod<=int(truth.sum())
        if not stress:
            result[label+'_lag']=(int(raw.sum()),upper)
            result[label+'_rise']=(base,upper)
            result[label+'_parity']=(base+mod,upper)
        result[label]=(pair,upper)
    return result,int(xl.sum()),int(xu.sum())
def span_for_parity(v,h):
    p=np.pad(v,(0,(-len(v))%(2*h))).reshape(-1,2,h)
    return int(p.sum(axis=0).max(axis=0).sum())
def synthetic():
    rng=np.random.default_rng(9911)
    for h in (1,2,4,8):
        for i in range(42):
            n=28*h;J=int(rng.integers(n))
            a=np.zeros((4,n),'i8')
            for _ in range(1+int(rng.integers(16))):
                s=int(rng.integers(J+1));e=int(rng.integers(s+1,n+1));w=int(rng.integers(1,80))
                for k,j in enumerate((0,3,4,6)):a[k,s+j*h:e]+=w
            for mode in ('','unit','missing'):profile(a[0],a[1],a[3],h,J,mode,a[2])
        print('synthetic pass',h,'42 histories and 3 error settings')
        guard()
    for k in (1,2,4,12):
        t=np.arange(20*k)
        x=((t<7*k)|(t>=10*k)).astype('i8')
        z=((t>=6*k)&(t<7*k)|(t>=16*k)).astype('i8')
        r,*_=profile(x,z,0*x,k*2,len(x))
        print('Hours 7,10 disjoint. Minutes, six only',60//k,r['six'])
        assert r['six']==(2*k,2*k)
    for edge in (0,1):
        x=np.ones(36,'i8');z=(np.arange(36)>=24+edge).astype('i8')
        r,*_=profile(x,z,x*0,8,36)
        print('Edge shift, paired bounds',edge,r['both'])
        assert r['both']==(4-edge,4-edge)
def main():
    synthetic()
    records=[]
    ref={(v['key'],int(v['minutes'])):v for v in csv.DictReader(open(age/'refined.csv'))}
    primary={(r['key'],r['minutes']):r for r in map(json.loads,(age/'run-01/screen.jsonl').open())}
    prices=Counter()
    for key,m,(x,r,a) in histories(age/'run-01'):
        k=60//m;v=ref[key,m];T=int(v['T']);P=int(v['P']);q=primary[key,m]
        assert T==int(x.sum()) and T==q['T'] and P==q['P']
        for S in [(6,),(6,12),(3,6,12)]:
            prices[m,S]+=independent_price(x,[a[j] for j in S])
        for mode in ('','unit','missing'):
            results,tlo,thi=profile(x,a[6],a[12],k*2,k*24*366,mode)
            if not mode:
                assert results['as_run']==(int(v['two_L']),int(v['two_U']))
                results['three']=(int(v['three_L']),int(v['three_U']))
                results['old_lag3']=q['bounds']['lag3']
            for name,(l,u) in results.items():
                assert l<=P<=u and tlo<=T<=thi
                cert='A' if tlo>0 and 10*u<=tlo else 'R' if 10*l>thi else '?'
                assert cert=='?' or (cert=='A')==(10*P<=T)
                records.append(dict(key=key,m=m,variant=name+'_'+mode if mode else name,
                    L=l,U=u,Tmin=tlo,Tmax=thi,T=T,P=P,label=cert,continuous=int(v['continuous_reject'])))
        guard()
    with open('age-results.csv','x') as f:
        w=csv.DictWriter(f,list(records[0]));w.writeheader();w.writerows(records)
    for m in (15,30):
        for v in sorted({z['variant'] for z in records}):
            rows=[z for z in records if z['m']==m and z['variant']==v]
            assert len(rows)==len(set(z['key'] for z in rows))==236
            print(m,v,dict(Counter(z['label'] for z in rows)),sum(z['T'] for z in rows if z['label']!='?'),
                'continuous FA FR',sum(z['label']=='A' and z['continuous'] for z in rows),sum(z['label']=='R' and not z['continuous'] for z in rows),
                'width',sum(z['U']-z['L'] for z in rows))
            if v in ('six','both','old_lag3'):
                print('open', [z['key'] for z in rows if z['label']=='?'],'false accept',[z['key'] for z in rows if z['label']=='A' and z['continuous']])
    print('Prices',prices)
    print('Complete',guard())
if __name__=='__main__':main()
