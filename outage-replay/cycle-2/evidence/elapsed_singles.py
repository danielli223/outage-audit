"""Counterexamples for each standard age alone, on the original near histories."""
from prior_scores import *
from elapsed_v2 import timing
ages=(1,3,6,12,24,48)
def check(out):
    result=[]
    for year,m,J in [(y,m,(365+(y==24))*1440//m) for y in (24,25) for m in (15,30)]:
        data=read(transfer/f'run{year}-01/base.csv')
        near={r['key'] for r in data if r['m']=='15' and 8*int(r['T'])<=100*int(r['P'])<=12*int(r['T'])}
        assert len(near)==(29 if year==24 else 50)
        counts=Counter()
        for row in data:
            if row['key'] not in near or int(row['m'])!=m:continue
            key=row['key']
            D,rem=divmod(int(row['C']),1000); assert rem==0
            a,b,w=load(year,key,m)
            runs=np.asarray((a,b,w))[:,b>a]
            n=max(J,int(b.max()));x=profile(runs,n)
            assert int(x.sum())==int(row['T'])
            assert int(profile(runs,n,480//m).sum())==int(row['P'])
            for age in ages:
                g=age*60//m;z=profile(runs,n,g)
                options={'original':runs}
                if age<8:
                    q=np.maximum(0,np.diff(z,prepend=0))
                    for long in (False,True):
                        alt,_=build(x,z,q,J,g,480//m-g,long)
                        options['end_young' if long else 'end_old']=alt
                else:
                    keep=(runs[1]-runs[0]>g)|(runs[1]>J)
                    spare=profile(runs[:,~keep],n)
                    i=np.flatnonzero(spare)
                    options['split']=np.column_stack((runs[:,keep],np.array([i,i+1,spare[i]])))
                candidates=[]
                for code,t in options.items():
                    assert np.array_equal(profile(t,n),x) and np.array_equal(profile(t,n,g),z)
                    for stretch in (False,True):
                        # Omit an endpoint construction if it exceeds the trusted total.
                        left,right,weight=t;u=m*60
                        grow=stretch & ((right-left)*u>=28800)
                        l=np.maximum(0,np.where(grow,(left-1)*u+1,left*u-1))
                        r=np.where(grow,right*u-1,(right-1)*u+1)
                        if int((r-l)@weight)>D:continue
                        ev,slack=timing(t,J,m,D,stretch)
                        candidates.append((ev,code,int(stretch),slack))
                lo=min(candidates);hi=max(candidates)
                if 10*lo[0]<=D<10*hi[0]:
                    counts[age]+=1
                    result.append(dict(year=year,minutes=m,key=key,age=age,D=D,low=lo[0],low_rule=lo[1],low_stretch=lo[2],low_fill=lo[3],high=hi[0],high_rule=hi[1],high_stretch=hi[2],high_fill=hi[3]))
                guard(20<<20)
        print(year,m,len(near),[counts[g] for g in ages],flush=True)
    save(out,'age-limits',result)
if __name__=='__main__':check(Path(sys.argv[1]))
