"""Exploratory stock-only extension. No conditioning on finer carries or labels."""
from models import *
import limits

def paced():
    d=guard(64<<20)
    use=time.process_time()-limits.cpu0
    delay=use/.29-(time.monotonic()-limits.begin)
    if delay>0:time.sleep(delay)
    return d


def score(x,b):
    # Separate sequential multiplication check instead of the balanced product tree.
    f=np.minimum(x[:-1],x[1:])
    ratio=np.divide(f,x[:-1],out=np.zeros(len(f)),where=x[:-1]>0)
    mass=x[:-b].astype(np.float64)
    for offset in range(b):
        mass*=ratio[offset:offset+len(mass)]
    return float(mass.sum())/int(x.sum())


out=Path(sys.argv[1])
out.mkdir(exist_ok=False)
sources=checked_inputs()
sources[str((HERE/'hourly.py').relative_to(S))]=sha(HERE/'hourly.py')
prev=HERE/'run-01/point-detail.csv'
sources[str(prev.relative_to(S))]=sha(prev)
assert sha(prev)==json.loads((HERE/'run-01/receipt.json').read_text())['outputs'][prev.name]
with prev.open() as f:
    estimates={(r['variant'],r['method'],r['key']):float(r['estimate']) for r in csv.DictReader(f)
               if r['method'] in ('net_uniform','acf_raw','acf_bounded','uniform_stock')}
records={}
with gzip.open(S/'results/run/records.jsonl.gz') as f:
    for i,row in enumerate(map(json.loads,f)):
        if i%160==0:paced()
        if row['variant'] not in ('base','m30','m60'):continue
        records[row['key'],row['minutes']]={k:row[k] for k in ('T','P','C','E','bounds','J','n')}
assert len(records)==708
points=defaultdict(list)
phases={}
highest_diff=0.
for key,m,(x,_,__) in histories(AGE/'run-01'):
    paced()
    if m==30:
        assert phases.pop(key)==hashlib.sha256(x.tobytes()).digest()
        continue
    assert m==15 and key not in phases
    phases[key]=hashlib.sha256(x[::2].tobytes()).digest()
    for grid,v in ((15,'base'),(30,'m30'),(60,'m60')):
        y=x[::(grid//15)]
        z=records[key,grid]
        b=480//grid
        T=z['T']
        J=z['J']
        assert len(y)==z['n'] and int(y.sum())==T and J==366*1440//grid
        hi=np.minimum(y,np.r_[np.int64(0),y[:-1]])
        lo=hi.copy()
        lo[:J+1]=0
        L=int(np.maximum(0,y-trailing(y-lo,b)).sum())
        U=int(extreme(hi,b).sum())
        assert [L,U]==z['bounds']['stock']['8'][:2]
        raw=stock_rho(y,b)
        scores=dict(net_uniform=score(y,b),acf_raw=raw,
                    acf_bounded=max(L/T,min(U/T,raw)),uniform_stock=expectation(y,(lo+hi)*.5,b)/T)
        for method,value in scores.items():
            if v!='m60':
                diff=abs(value-estimates[v,method,key])
                assert diff<1e-12
                highest_diff=max(diff,highest_diff)
            add(points,v,key,z,method,'stock',value,method!='acf_raw')
assert not phases
pr=summaries(points)
save(out/'point-summary.csv',pr)
save(out/'point-detail.csv',[dict(variant=v,method=m,**r) for (v,m),g in points.items() for r in g])
for row in pr:
    if row['method']=='net_uniform' or row['variant']=='m60':print(row)
print('Maximum numerical difference from first pass',highest_diff)
print('All 236 aligned 30-minute stocks agree exactly, all 708 original stock bounds reproduced.')
stats=paced()
with (out/'receipt.json').open('x') as f:
    json.dump(dict(stage='exploratory',inputs=sources,stats=stats,outputs={p.name:sha(p) for p in out.glob('*.csv')}),f,indent=2)
print('Complete',stats)
