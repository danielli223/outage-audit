"""Independent prior-bound readback plus consistency tests for the checked tables."""
from verify import histories,input_rows,guard,age,here,label
from collections import Counter
from itertools import accumulate
import csv,gzip,json

def old(x,z,w,g,J,d):
    # Independently evaluate the published sufficient inequalities with
    # inclusive windows. Pad both sides with zeros.
    n=len(x)
    zero=[0]*(2*g)
    pad=lambda a:zero+a+zero
    z=pad(z);w=pad(w);x=pad(x)
    small=[a-b for a,b in zip(x,z)]
    mid=[a-b for a,b in zip(z,w)]
    rises=[max(0,a-b) for a,b in zip(z,[0]+z)]
    room=[a-sum(rises[i+1:i+g+1]) for i,a in enumerate(small)]
    assert min(room)>=0
    excess=upper=gap=0
    y=[0]*len(z)
    for i in range(2*g,n+2*g):
        h=max(z[i]-min(room[i-g:i-d+1])-sum(rises[i-d+1:i+1]),max(w[i:i+g-d+1]))
        if i>=2*g+J+g+d:h=x[i]
        y[i]=z[i]-h
        gap+=max(0,y[i]+y[i-d]-small[i-2*d])
        excess+=h
        upper+=min(min(z[i-d:i+1]),w[i]+min(mid[i-d:i+1]),
                   min(x[i-d:i+1])-mid[i+g-d])
    return excess+(gap+1)//2,upper

def main():
    def rows(name):
        with (here/name).open() as f:
            return {t['key']:t for t in csv.DictReader(f)}
    samples=rows('exact.csv')
    clocks=rows('elapsed.csv')
    known=input_rows()
    base=rows('original.csv')
    assert samples.keys()==clocks.keys()==base.keys()==known.keys()
    counts=Counter()
    observed=set()
    for k,m,(x,r,a) in histories(age/'run-01',only=known):
        key=k+'_'+str(m)
        observed.add(key)
        row=samples[key]
        t=clocks[key]
        c=known[key]
        assert all(t[j]==v for j,v in base[key].items())
        with gzip.open(here/'fit-03'/(key+'.json.gz'),'rt') as f:solutions=json.load(f)
        g=360//m;J=366*1440//m;h=120//m
        args=x.tolist(),a[6].tolist(),a[12].tolist(),g,J
        for d,fields in [(h,('L','U')),(h+1,('L_shift',None)),(h-1,(None,'U_shift'))]:
            for actual,field in zip(old(*args,d),fields):
                if field is None:continue
                assert actual==int(c[field])==int(row[field])
                sol=solutions[field]
                assert sol['total']==int(row[field+'_exact'])
                counts['integer search components']+=sol['retry']
                counts['dual denominator '+str(sol['den'])]+=1
                counts['prior endpoints']+=1
        D=int(t['D'])
        assert D*1000==int(c['C_ms'])==int(row['D_ms'])
        assert int(c['E_ms'])==int(t['E_ms'])
        new=row['shift_after']
        assert new in ('A','R','?')
        assert new=='?' or new==c['truth']
        for origin,low,high in [('original','short','long'),('reassigned','reassigned_short','reassigned_long')]:
            a0,b0=int(t[low]),int(t[high])
            assert 0<=int(row['L_shift_exact'])*60*m<=a0<=b0<=int(row['U_shift_exact'])*60*m
            assert int(t[origin+'_opposite'])==(10*a0<=D<10*b0)
            assert new=='?' or new==label(a0,b0,D)
        assert (t['result']=='opposite')==(new=='?')
        assert t['result']!='opposite' or t['reassigned_opposite']=='1'
        counts['grid histories']+=1
        guard(64<<20)
    assert observed==set(known)
    for k,v in sorted(counts.items()):print(k,v)
if __name__=='__main__':main()
