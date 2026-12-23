"""Small exploratory check of the five sampled 2025 pair abstentions."""
from six_witness import *
import json,gzip
sys.path.insert(0,str(root/'revision/paired-repair/exact'))
from verify import check
def execute():
    mode=sys.argv[1];dest=Path(sys.argv[2]);count=0
    assert mode in ('solve','check','survey')
    if mode in ('solve','survey'):
        from joint import peel,intervals,build,solve,components,combine
    if mode=='solve':dest.mkdir(exist_ok=False)
    for row in csv.DictReader((root/'revision/paired-repair/transfer/run25-01/base.csv').open()):
        if row['both']!='?':continue
        count+=1
        guard(110<<20)
        key=row['key'];m=int(row['m']);k=m//15;g=360//m;d=120//m
        with np.load(here/f'ticks-01/25/{key}.npz',allow_pickle=False) as f:s,e,w,o,c=f['data'].astype('i8')
        J=365*1440//m
        e=(e+k-1)//k;s=(s+k-1)//k
        n=max(J,int(e.max()));raw=(s,e,w*c)
        x=profile(raw,n);z=profile(raw,n,g);b=profile(raw,n,2*g)
        t=int(x.sum());p=int(profile(raw,n,g+d).sum())
        assert (t,p)==(int(row['T']),int(row['P']))
        path=dest/(f'{key}-{m}.json.gz')
        if mode!='check':
            fixed,cap,mid=peel(x,{6:z,12:b},g,J)
            I,E=intervals(cap,mid,g,J)
            biggest=max(v-u for u,v in components(I,E,g))
            if mode=='survey':
                print(key,m,len(I),biggest);continue
            assert biggest<=18000
            record={}
            for endpoint,sign in [('L',1),('U',-1)]:
                parts=[]
                for a0,b0 in components(I,E,g):
                    guard(160<<20)
                    i,j=I[a0:b0],E[a0:b0]
                    mat=build(i,j,cap,mid,g,J)
                    parts.append(solve(i,j,cap,mid,g,J,mat,sign,d));del mat
                sol=combine(parts,cap,mid,g,J)
                assert 'opt' in sol,sol
                sol['total']=sol['opt']+sum((e-s-g-d)*c for s,e,c in fixed)
                record[endpoint]=sol
            with gzip.open(path,'xt') as f:json.dump(record,f,separators=(',',':'))
        with gzip.open(path,'rt') as f:record=json.load(f)
        for endpoint,sign in [('L',1),('U',-1)]:
            guard(80<<20)
            check(record[endpoint],x.tolist(),z.tolist(),b.tolist(),g,J,d,sign)
        L=record['L']['total'];U=record['U']['total']
        assert int(row['both_L'])<=L<=p<=U<=int(row['both_U'])
        print(key,m,t,p,row['both_L'],L,U,row['both_U'],'A' if 10*U<=t else 'R' if 10*L>t else '?',flush=True)
    assert count==5
    guard()
if __name__=='__main__':execute()
