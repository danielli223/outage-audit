"""Exploratory decisions on daily and last-six-hour windows. Only observations through date end."""
from paired_checks import *
from age_check import at,span
here=Path(__file__).resolve().parents[2]/'cycle-2/evidence'
allow=[24,32,48]
def day(x):return x.reshape(-1,96).sum(axis=1)
def queries(key,x,ages,J):
    # Stock-only bounds, exact for nonnegative clock weights.
    g=Grid(x)
    l=np.where(np.arange(len(x))>J,g.m,0)
    st={b:g.endpoints(g.message(l,g.m),b)[:2] for b in allow}
    totals=day(x);sums={b:day(ages[b]) for b in allow}
    # For earlier target ages, look ahead only within the report day.
    col=np.arange(len(x))%96
    rows=[]
    base={}
    for b in allow:
        for a in allow:
            v=ages[a]
            if b==a:lo=hi=v
            elif b>a:
                d=b-a
                rise=np.maximum(0,v-at(v,-1))
                # Every current unit entering A in the past d ticks occupied x-A at t-a.
                # Earlier mandatory entries through t-d consume some of the same stock.
                lo=v-at(x-v,-a)+span(rise,1-a,-d,'sum') if d<a else v-at(x-v,-a)
                hi=span(v,-d,0)
            else:
                d=a-b
                lo=v.copy()
                for k in range(1,d+1):np.maximum(lo,at(v,k),out=lo,where=(col+k<96))
                hi=x
            assert (lo<=ages[b]).all() and (hi>=ages[b]).all()
            base[a,b]=lo,hi
    for name,values in [('stock',[]),('six',[24]),('eight',[32]),('twelve',[48]),('pair',[24,48]),('all3',[24,32,48])]:
        for b in allow:
            low,hi=[v.copy() for v in st[b]]
            for a in values:
                np.maximum(low,base[a,b][0],out=low)
                np.minimum(hi,base[a,b][1],out=hi)
            if name=='pair' and b==32:
                z,w=ages[24],ages[48];c=z-w
                hi=np.minimum(hi,w+span(c,-8,0))
                np.minimum(hi,span(x,-8,0)-at(c,16),out=hi,where=col<80)
            assert (low<=ages[b]).all() and (hi>=ages[b]).all()
            for width in [96,24]:
                part=lambda v:v.reshape(-1,96)[:,-width:].sum(axis=1)
                rows.append((name,b,width,part(low),part(hi),part(x),part(ages[b])))
    cumulative=sums[32].cumsum()
    cap=totals.cumsum()//10
    mincum=np.where(cumulative>cap,cap+1,0)
    maxcum=np.where(cumulative<=cap,cap,totals.cumsum())
    daymin=np.maximum(0,mincum-np.r_[0,maxcum[:-1]])
    daymax=np.minimum(totals,maxcum-np.r_[0,mincum[:-1]])
    for name,available in [('prefix8',[32]),('sum6',[24]),('sum8',[32]),('sum_pair',[24,48]),('sum_all3',allow)]:
        for b in allow:
            low,hi=st[b]
            L,U=day(low),day(hi)
            for a in available:
                if a>=b:L=np.maximum(L,daymin if name=='prefix8' else sums[a])
                if a<=b:U=np.minimum(U,daymax if name=='prefix8' else sums[a])
            for width in [96,24]:
                part=lambda v:v.reshape(-1,96)[:,-width:].sum(axis=1)
                l=np.maximum(part(low),L-(day(hi)-part(hi)))
                u=np.minimum(part(hi),U-(day(low)-part(low)))
                rows.append((name,b,width,l,u,part(x),part(ages[b])))
    data=defaultdict(dict)
    records=[]
    for name,b,width,L,U,T,P in rows:
        assert np.all((L<=P)&(P<=U))
        mask=T>0
        accept=mask&(10*U<=T);reject=mask&(10*L>T)
        assert not np.any(accept&(10*P>T)) and not np.any(reject&(10*P<=T))
        data[name,width][b]=(accept|reject)
        records.append(dict(key=key,report=name,hours=width//4,target=b//4,n=int(mask.sum()),A=int(accept.sum()),R=int(reject.sum()),settled=int((accept|reject).sum()),T=int(T.sum()),covered_T=int(T[accept|reject].sum())))
    for row in records:
        row['all_three_days']=int(np.logical_and.reduce(list(data[row['report'],row['hours']*4].values())).sum())
    return records
def main():
    dest.mkdir(exist_ok=False)
    rows=[]
    for f in sorted((here/'ticks-01/24').glob('K*.npz')):
        guard(85<<20)
        with np.load(f,allow_pickle=False) as rec:s,e,w,o,c=rec['data'].astype('i8')
        x,r,J,z,a,q,_=grid(s*900000,e*900000,w*c,2024,15)
        ext=lambda v:np.pad(v,(0,-len(v)%96))
        rows+=queries(f.stem,ext(x),{24:ext(z),32:ext(q),48:ext(a)},J)
    save(rows,'dated.csv')
    summary=[]
    for h in [24,6]:
        for name in sorted({r['report'] for r in rows}):
            group=[r for r in rows if (r['report'],r['hours'])==(name,h)]
            output=dict(period=h,report=name)
            for t in [6,8,12]:
                a=[r for r in group if r['target']==t]
                assert len(a)==236
                output['n']=sum(r['n'] for r in a)
                output['decide_'+str(t)]=sum(r['settled'] for r in a)
            output['decisions']=sum(r['settled'] for r in group)
            output['all_three']=sum(r['all_three_days'] for r in a)
            output['coverage']=round(output['decisions']/(3*output['n']),6)
            output['weighted']=round(sum(r['covered_T'] for r in group)/sum(r['T'] for r in group),6)
            print(*output.values(),flush=True)
            summary.append(output)
    save(summary,'summary.csv')
    print('completed',len(rows),guard(),flush=True)
if __name__=='__main__':main()
