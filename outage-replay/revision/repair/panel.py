"""Recheck frozen results. All additional comparisons are exploratory.
Run with Python 3.11+ from the extracted replication packet or source tree.
Only reads the existing anonymous study archive. No filesystem writes."""
from collections import Counter, defaultdict
from fractions import Fraction
import csv,gzip,hashlib,json,itertools,math,sys,time
from pathlib import Path
start=time.monotonic()
def pace():
    if time.process_time()>15 or time.monotonic()-start>60:
        raise RuntimeError("stop at lightweight analysis limit")
    time.sleep(max(0,time.process_time()/0.32-(time.monotonic()-start)))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
S=Path(__file__).resolve().parents[2]
R=S/'results'
def rows(name):
    with (R/'tables'/(name+'.csv')).open() as f: yield from csv.DictReader(f)
def read(name):return json.loads((R/'run'/(name+'.json')).read_text())
def label(L,U,T,p=10):
    assert 0<=L<=U<=T and T>0
    return 'accept' if 100*U<=p*T else 'reject' if 100*L>p*T else 'abstain'
print('Exploratory audit. Python',sys.version.split()[0])
manifest=json.loads((R/'archive.json').read_text())['files']
for f,r in manifest.items():
    assert sha(R/f)==r['sha256'],f
code=json.loads((S/'study/approved-code.json').read_text())
for f,h in code.items():assert sha(S/'study'/f)==h
env=read('environment')
assert all(v=='1' for v in env['threads'].values()) and env['arrow_cpu']==env['arrow_io']==1
assert env['source_sha256']==json.loads((S/'sources/manifest.json').read_text())['files'][-1]['sha256']
assert manifest['run/environment.json']['sha256']==sha(R/'run/environment.json')
print('Verified archive, code, source manifest and sanitized environment',len(manifest),len(code),env['source_sha256'])
n=0
for r in rows('matched-rates'):
    if r['method'].endswith('_block'):
        assert r['reference']=='stock_block'
        if r['method']=='stock_block':
            assert all(int(r[k])==0 for k in ('gained','lost','old_gained','old_lost'))
            n+=1
print('V01 matched block checks',n,'production',code['timing.py'],'V02 archive',code['archive.py'])
assert n
pace()
D=defaultdict(dict)
for r in rows('sampled-decisions'):
    if int(r['T'])>0:D[r['variant']][r['key']]=r
B=D['base']
assert len(B)==236
S0={}
with gzip.open(R/'run/records.jsonl.gz') as f:
    for s in f:
        if b'"variant":"base"' not in s and b'"variant": "base"' not in s:continue
        r=json.loads(s)
        if r['variant']=='base':S0[r['key']]=r
assert set(S0)==set(B)
T=sum(int(r['T']) for r in B.values())
assert T==580078387
def keys(m,tab=B):return {k for k,r in tab.items() if r[m]!='abstain'}
def total(kk,tab=B):return sum(int(tab[k]['T']) for k in kk)
def ops(kk,tab=B):return len({tab[k]['operator'] for k in kk})
for k,v in S0.items():
    b=B[k]
    assert v['T']==int(b['T']) and v['P']['8']==int(b['P'])
    assert v['J']==366*96 and v['P']['8']==v['age']['sums']['8']
    for field,bounds in v['bounds'].items():
        lo,hi,block=bounds['8']
        assert block<=lo<=v['P']['8']<=hi
        for name,floor in ((field,lo),(field+'_block',block)):
            assert label(floor,hi,v['T'])==b[name]
            assert b[name] in (b['paired'],'abstain')
    assert v['bounds']['stock']['8'][0]<=v['bounds']['flag']['8'][0]<=v['bounds']['exact']['8'][0]
print('Batches',sum(v['M'] for v in S0.values()),sum(v['q'] for v in S0.values()))
for f in ('stock','flag','small','balanced','reserved','sqrt','exact','age_convex','age_tight'):
    print(f,'settled, exposure, flag-only, other-only',len(keys(f)),total(keys(f)),len(keys('flag')-keys(f)),len(keys(f)-keys('flag')))
G=keys('flag')-keys('stock')
assert len(G)==90 and all(B[k]['paired']=='reject' for k in G)
near={k for k,v in S0.items() if 8*v['T']<=100*v['P']['8']<=12*v['T']}
print('Near, gained near, gained >20%',len(near),len(G&near),sum(S0[k]['P']['8']*5>S0[k]['T']for k in G))
print('Mask counts (demanding, complementary)',Counter((B[k]['demand_only']=='reject',B[k]['demand_removed']=='reject') for k in G))
H=G&keys('demand_only')
print('Demanding',len(H),total(H),ops(H),'flag block / exact only / neither',len(H&keys('flag_block')),len(H&(keys('exact_block')-keys('flag_block'))),len(H-keys('exact_block')-keys('flag_block')))
for z in ('total','positive','demand'):print('New rejection increases',z,sum(S0[k]['local']['lower'][z] for k in G))
print('Local width >=4 pp',sum(25*S0[k]['local']['lower']['width']>=S0[k]['T']for k in G))
A=set(B)-keys('exact')
severe={k for k,v in S0.items() if 100*v['bounds']['exact']['8'][0]<=8*v['T'] and 100*v['bounds']['exact']['8'][1]>12*v['T']}
assert len(A)==52 and len(severe)==20 and severe<=A
print('Ambiguity and severity',len(A),total(A),ops(A),len(severe),total(severe),ops(severe))
for ix in (0,1):
    print('Threshold distance pp across ambiguous',sum(abs(S0[k]['T']-10*S0[k]['bounds']['exact']['8'][ix])for k in A)*10/T)
X=sorted(A-severe,key=lambda k:Fraction(S0[k]['P']['8'],S0[k]['T']))
for field in ('flag','reserved','exact'):
    false=Counter();mae=0
    for k,v in S0.items():
        lo,hi,_=v['bounds'][field]['8']
        assert v['points']['8']['mid2'][field]==lo+hi
        pred='accept' if 5*(lo+hi)<=v['T'] else 'reject'
        mae+=abs(lo+hi-2*v['P']['8'])/(2*v['T'])
        if pred!=B[k]['paired']:
            false[pred]+=1
            if field=='flag':
                print('Flag false',pred,'panel b rank',X.index(k)+1,v['P']['8'],v['T'],'sampled and continuous percentages',100*v['P']['8']/v['T'],100*v['E']/v['C'])
    print(field,'false accepts and rejects, MAE in pp',false['accept'],false['reject'],100*mae/len(B))
print('Exploratory decision stakes. Exact receiver can also compute any coarsening.')
# No model fitting. With independent histories, each unsupported deterministic answer
# admits its opposite under the same reports. The worst-case error count at target N
# is max(0,N-number settled), attained by using all available certificates first.
for f in ('stock','flag','reserved','exact'):
    n=len(keys(f))
    print(f,'abstentions / minimax errors at 90% count / lower bound on misclassified time share in pp at 90% weighted',len(B)-n,max(0,math.ceil(len(B)*9/10)-n),max(0,90-100*total(keys(f))/T))
print('Equal per-error cost for breakeven vs each certificate using flag and reserved midpoint with 2 errors, unit cost of deferral',[(f,(len(B)-len(keys(f)))/2)for f in ('flag','exact','age_tight')])
print('Menu hours / p / exact counts and T% / flag gain / paired rejections')
for h,p in itertools.product(['2','4','8','12','24'],[5,10,20]):
    def decide(v,f):
        a,b,_=v['bounds'][f][h]
        return label(a,b,v['T'],p)
    hit=[k for k,v in S0.items()if decide(v,'exact')!='abstain']
    gain=sum(decide(v,'flag')!='abstain' and decide(v,'stock')=='abstain' for v in S0.values())
    print(h,p,len(hit),round(100*total(hit)/T,4),gain,sum(100*v['P'][h]>p*v['T'] for v in S0.values()))
print('Exploratory joint checks. Drop each operator in turn AFTER each specified deletion, restricting to its remaining keys.')
def residual(tab):
    q={k:r for k,r in tab.items() if r['unit']=='key'}
    g=keys('flag',q)-keys('stock',q)
    a=set(q)-keys('exact',q)
    s={r['key']for r in ep[variant] if r['severe_8_12']=='True'}&a
    t=total(q,q)
    return (len(q),ops(q,q),100*len(g)/len(q),100*len(a)/len(q),100*total(a,q)/t,100*len(s)/len(q),100*total(s,q)/t,ops(s,q),100*len(keys('demand_only',q)&g)/len(q))
ep=defaultdict(list)
for r in rows('sampled-endpoints'):ep[r['variant']].append(r)
for variant in ('base','peak_three','no3','clean_rows','clean_population','single_end'):
    q=D[variant]
    crit=next(r for r in rows('sampled-criteria') if r['variant']==variant)
    assert len(q)==int(crit['N']) and total(q,q)==int(crit['T'])
    assert all(math.isclose(u,float(crit[k]))for u,k in zip(residual(q),('N','operators','gain_pp','unresolved_pp','unresolved_weighted_pp','severe_pp','severe_weighted_pp','severe_ops','demand_pp')))
    vv=[residual({k:r for k,r in q.items() if r['operator']!=o}) for o in sorted({r['operator'] for r in q.values()})]
    print(variant,len(vv),'ranges N, operators, gain%, open %, open T%, severe %, severe T%, severe operators, demanding %',[(round(min(a),3),round(max(a),3))for a in zip(*vv)])
print('F12 same target, sum / pool / pool only',[(r['method'],r['sum_settled'],r['pooled_settled'],r['pooled_only'])for r in rows('sampled-operator-summary')if r['method']in ('stock','flag','exact')])
print('F13–16 sample controls')
d=read('inputs')
print('Population changes, row over, ticks over, excess',*[d['population'][k] for k in ('changing','row_exceeds','ticks_exceed','T_overage')])
print('Invalid, zero duration count and reported weight',d['invalid']['union']['rows'],d['invalid']['zero_duration']['rows'],d['invalid']['zero_duration']['usable_w'])
print('Same-order extras, multi-end clusters, code-3 share of T and excess',d['repeats']['same_order_extra']['rows'],d['orders']['vary_end']['clusters'],d['motive']['3']['T']/T,d['motive']['3']['P']/d['totals']['P'])
pace()
print('Complete')
