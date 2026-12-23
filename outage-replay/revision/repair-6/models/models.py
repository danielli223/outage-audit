"""Exploratory alternatives on saved anonymous data. No fit or source-row access."""
import csv, gzip, hashlib, json, math, os, sys, time
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
S = HERE.parents[2]
AGE = S/'revision/repair/age'
sys.path.insert(0,str(AGE))
from limits import guard, preflight, threads
preflight()
from decode import histories
from windows import extreme, trailing
import numpy as np
import scipy

VARIANTS = ('base','m5','m30','m60','shift')
THRESHOLD = Fraction(1,10)


def sha(p):
    with p.open('rb') as fh:
        return hashlib.file_digest(fh,'sha256').hexdigest()


def checked_inputs():
    inv=json.loads((AGE/'run-01/manifest.json').read_text())
    assert inv['series_complete'] and inv['rows']==472
    assert inv['source_sha256']==json.loads((S/'results/run/environment.json').read_text())['source_sha256']
    arch=json.loads((S/'results/archive.json').read_text())['files']
    inputs={S/'results/run/records.jsonl.gz':arch['run/records.jsonl.gz']['sha256']}
    inputs.update({AGE/'run-01'/k:v for k,v in inv['files'].items() if k.startswith('series-')})
    assert len(inputs)==13
    for p,v in inputs.items():
        assert sha(p)==v
    for p in (S/'study/windows.py',AGE/'decode.py',AGE/'limits.py',HERE/'models.py'):
        inputs[p]=sha(p)
    return {str(p.relative_to(S)):v for p,v in inputs.items()}


def label(L,U,T):
    return 'R' if 10*L>T else 'A' if 10*U<=T else '?'


def expectation(x,carry,b):
    """Expected old mass. Supports fractional conditional mean retention."""
    n=len(x)
    assert b>0 and len(carry)==n and carry[0]==0
    if b>=n:return 0.
    # value at boundary j is carry[j]/x[j-1], with empty previous stock set to zero.
    p=np.divide(carry[1:],x[:-1],out=np.zeros(n-1),where=x[:-1]>0)
    assert np.all((0<=p)&(p<=1))
    # Balanced products avoid long cumulative products and division by zero.
    accum=x[:-b].astype(np.float64)
    size=1
    used=0
    while size<=b:
        if b&size:
            accum*=p[used:used+n-b]
            used+=size
        if 2*size<=b:
            p=p[size:]*p[:-size]
        size*=2
    assert used==b
    return float(np.sum(accum))


def age_policy(r,x,b,prefer_old):
    """Uniform within two strata, prioritizing last tick's survivors or new arrivals."""
    assert b>=2
    second=np.zeros_like(r)
    if prefer_old:
        second[1:]=np.minimum(r[1:],r[:-1])
    else:
        second[1:]=np.maximum(0,r[1:]-(x[:-1]-r[:-1]))
    return expectation(r,second,b-1)


def stock_rho(x,b):
    """Empirical globally centered lag-b autocorrelation, biased convention."""
    v=x-x.mean()
    denom=float((v*v).sum())
    if denom==0:return None
    return float((v[b:]*v[:-b]).sum())/denom


def alternatives(x,r,J,b):
    m=np.minimum(x,np.r_[np.int64(0),x[:-1]])
    assert np.all((0<=r)&(r<=m)) and np.array_equal(r[J+1:],x[J+1:])
    ell=m.copy()
    ell[:J+1]=0
    return {'stock':(ell,m),'flag':(np.where(r==m,m,0),m-(r<m)),'exact':(r,r)}


def envelopes(x,l,u,b):
    """Endpoint totals for b−1,b,b+1 as needed for continuous and sampled tests."""
    lower=lambda h:int(np.maximum(0,x-trailing(x-l,h)).sum())
    upper=lambda h:int(extreme(u,h).sum())
    L,U=lower(b),upper(b)
    Lp,Um=lower(b+1),upper(b-1)
    # Without D, each k-tick run has duration y between k-1 and k+1.
    # max[10(y-b)_+ - y] <= 8(k-b+1)_+ + 2(k-b)_+ - (k-1).
    # A second sufficient acceptance rule checks maximum possible individual length.
    max_contrast=8*Um+2*U-int(l.sum())
    per_run=upper((10*b)//9-1)==0
    return L,U,Lp,Um,max_contrast,per_run


def errors(estimate,R):
    return (int(not estimate and R),int(estimate and not R))


def add(points,v,k,r,method,field,estimate,certified=True):
    T,P=r['T'],r['P']['8']
    L,U,_=r['bounds'][field]['8']
    cls=label(L,U,T)
    if certified:
        assert L/T-1e-12<=estimate<=U/T+1e-12,(v,k,method,L/T,estimate,U/T)
    if not isinstance(estimate,Fraction):
        # If a floating-point threshold call is ill-conditioned, stop for exact review.
        assert abs(estimate-0.1)>1e-12,(v,k,method,estimate)
    reject=estimate>THRESHOLD
    if certified and cls!='?':
        assert reject==(cls=='R')
    sfa,sfr=errors(reject,10*P>T)
    cfa,cfr=errors(reject,10*r['E']>r['C'])
    points[v,method].append(dict(key=k,field=field,cert=cls,T=T,P=P,C=r['C'],E=r['E'],
        estimate=estimate,sfa=sfa,sfr=sfr,cfa=cfa,cfr=cfr,decision='R' if reject else 'A',
        severe=int(100*r['bounds']['exact']['8'][0]<=8*T and 100*r['bounds']['exact']['8'][1]>12*T)))


def archived(points):
    saved={}
    with gzip.open(S/'results/run/records.jsonl.gz') as f:
        for i,row in enumerate(map(json.loads,f)):
            if i%160==0: guard(96<<20)
            v,k=row['variant'],row['key']
            if v not in VARIANTS:continue
            assert row['T']>0 and row['C']>0
            for field in ('stock','flag','reserved','exact'):
                L,U,_=row['bounds'][field]['8']
                assert L+U==row['points']['8']['mid2'][field]
                add(points,v,k,row,'mid_'+field,field,Fraction(L+U,2*row['T']))
            if v in ('base','m30'):
                assert (k,row['minutes']) not in saved
                saved[k,row['minutes']]={a:row[a] for a in ('T','P','C','E','bounds','J','n','sampled_starts')}
    assert len(saved)==472 and len(points)==20
    return saved


def followups(points,saved):
    rows=[]
    seen=set()
    for k,minutes,(x,r,_) in histories(AGE/'run-01'):
        guard(96<<20)
        assert (k,minutes) not in seen
        seen.add((k,minutes))
        v={15:'base',30:'m30'}[minutes]
        b=480//minutes
        ms=minutes*60000
        z=saved[k,minutes]
        T,C,E,J=(z[i] for i in ('T','C','E','J'))
        assert len(x)==z['n']<=40000 and int(x.max())<10**8 and J==366*1440//minutes
        assert int(x.sum())==T and int((x-r).sum())==z['sampled_starts']
        assert 0<=E<=C
        pairs=alternatives(x,r,J,b)
        for f,(lo,hi) in pairs.items():
            L,U,Lp,Um,contrast,per_run=envelopes(x,lo,hi,b)
            assert [L,U]==z['bounds'][f]['8'][:2] and 0<=Lp<=L<=U<=Um<=T
            assert ms*Lp<=E<=ms*Um and 10*E-C<=ms*contrast
            d=label(ms*Lp,ms*Um,C)
            alone='A' if contrast<=0 or per_run else '?'
            joint=alone if d=='?' else d
            truth='R' if 10*E>C else 'A'
            assert d in (truth,'?') and alone in (truth,'?')
            rows.append(dict(key=k,minutes=minutes,field=f,T=T,C=C,E=E,step_ms=ms,
                             L_plus=Lp,U_minus=Um,contrast_bound=contrast,short_only=int(per_run),
                             sampled=label(L,U,T),continuous=truth,with_D=d,without_D=alone,combined=joint))
            # Independent uniform integer carries inside each advertised interval.
            implied=(lo+hi)*.5
            add(points,v,k,z,'uniform_'+f,f,expectation(x,implied,b)/T)
        low,high=pairs['stock']
        add(points,v,k,z,'net_uniform','stock',expectation(x,high,b)/T)
        for old in (False,True):
            add(points,v,k,z,'old_first' if old else 'new_first','exact',age_policy(r,x,b,old)/T)
        rho=stock_rho(x,b)
        assert rho is not None and -1.00000001<=rho<=1.00000001
        L,U,_=z['bounds']['stock']['8']
        add(points,v,k,z,'acf_raw','stock',rho,False)
        add(points,v,k,z,'acf_bounded','stock',max(L/T,min(U/T,rho)))
    assert seen==set(saved)
    return rows


def summaries(points):
    result=[]
    for (v,method),group in points.items():
        assert len(group)==len({r['key'] for r in group})==236
        def order(r):
            return (r['cert']=='?',-abs(r['estimate']-THRESHOLD),r['key'])
        group.sort(key=order)
        known=sum(r['cert']!='?' for r in group)
        assert known<=213
        raw=method=='acf_raw'
        if not raw:
            assert all(r['sfa']+r['sfr']==0 for r in group[:known])
        for rank,r in enumerate(group,1):
            r['rank']=rank
        for quota in ([236] if raw else [213,236]):
            cut=group[:quota]
            ties=0
            if quota<236:
                ties=int(order(group[quota-1])[:2]==order(group[quota])[:2])
                if method.startswith('mid_'):assert ties==0
            errs={name:sum(z[name] for z in cut) for name in ('sfa','sfr','cfa','cfr')}
            err=[abs(float(z['estimate'])-z['P']/z['T']) for z in cut]
            result.append(dict(variant=v,method=method,answers=quota,certain=known if not raw else '',
                 guesses=quota-known if not raw else '',ties=ties,**errs,
                 sampled_errors=errs['sfa']+errs['sfr'],continuous_errors=errs['cfa']+errs['cfr'],
                 severe_errors=sum((z['sfa']+z['sfr'])*z['severe'] for z in cut),
                 mae_pp=100*math.fsum(err)/quota,answered_T=sum(z['T'] for z in cut),
                 answered_C=sum(z['C'] for z in cut)))
    return result


def continuous_summary(rows):
    out=[]
    for m in (15,30):
        ref={r['key']:r for r in rows if r['minutes']==m and r['field']=='stock'}
        for name in ('without_D','with_D','combined'):
            for f in ('stock','flag','exact'):
                group=[r for r in rows if r['field']==f and r['minutes']==m]
                keep=[r for r in group if r[name]!='?']
                assert len(group)==236 and all(r[name]==r['continuous'] for r in keep)
                assert all(r[name]==ref[r['key']][name] or ref[r['key']][name]=='?' for r in group)
                a=sum(r[name]=='A' for r in keep)
                mass=sum(r['C'] for r in keep)
                out.append(dict(minutes=m,test=name,field=f,accept=a,reject=len(keep)-a,
                     open=236-len(keep),settled=len(keep),covered_C=mass,
                     exposure_pct=100*mass/sum(r['C'] for r in group),
                     sampled_open_recovered=sum(r['sampled']=='?' for r in keep),
                     sampled_settled_lost=sum(r['sampled']!='?' and r[name]=='?' for r in group),
                     sampled_opposite=sum(r['sampled'] not in ('?',r[name]) for r in keep)))
    return out


def save(path,rows):
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print('Saved',path.name,len(rows),sha(path))


if __name__=='__main__':
    out=Path(sys.argv[1])
    out.mkdir(exist_ok=False)
    print('Exploratory alternatives. Versions',sys.version.split()[0],np.__version__,scipy.__version__)
    print('Thread environment',{k:os.environ[k] for k in threads},'priority',os.getpriority(os.PRIO_PROCESS,0))
    inputs=checked_inputs()
    points=defaultdict(list)
    saved=archived(points)
    print('Aligned archived keys and grids',len(saved),guard(96<<20))
    cr=followups(points,saved)
    print('Evaluated arrays',len(cr),guard(96<<20))
    pr=summaries(points)
    cs=continuous_summary(cr)
    save(out/'point-summary.csv',pr)
    save(out/'continuous-summary.csv',cs)
    save(out/'continuous-detail.csv',cr)
    save(out/'point-detail.csv',[dict(variant=v,method=m,**r) for (v,m),g in points.items() for r in g])
    stats=guard(64<<20)
    with (out/'receipt.json').open('x') as f:
        json.dump(dict(stage='exploratory',inputs=inputs,stats=stats,outputs={p.name:sha(p) for p in out.glob('*.csv')}),f,indent=2)
    print('Complete',stats)
