"""Re-score the saved rows and compare all 20 midpoint/rate checks with original study tables."""
from collections import defaultdict
from pathlib import Path
from time import process_time,monotonic,sleep
from hashlib import file_digest
import csv,sys,json,os
assert __debug__ and os.getpriority(os.PRIO_PROCESS,0)>=15
run_dir=Path(sys.argv[1])
S=Path(__file__).resolve().parents[3]
cpu=process_time()
t=monotonic()
def pace():
    used=process_time()-cpu
    assert used<2
    sleep(max(0,used/.29-(monotonic()-t)))
def read(name):
    with (run_dir/(name+'.csv')).open() as f:yield from csv.DictReader(f)
meta=json.loads((run_dir/'receipt.json').read_text())
for root,hashes in ((S,meta['inputs']),(run_dir,meta['outputs'])):
    for p,d in hashes.items():
        with (root/p).open('rb') as f: assert file_digest(f,'sha256').hexdigest()==d
pace()
pts=defaultdict(list)
for r in read('point-detail'):
    pts[r['variant'],r['method']].append(r)
for rows in pts.values():
    assert len(rows)==len({r['key'] for r in rows})==236
    for i,r in enumerate(rows,1):
        assert i==int(r['rank'])
        predicted=r['decision']=='R'
        paired=10*int(r['P'])>int(r['T'])
        cont=10*int(r['E'])>int(r['C'])
        assert [int(r[k]) for k in ('sfa','sfr','cfa','cfr')]==[paired and not predicted, predicted and not paired,cont and not predicted,predicted and not cont]
    pace()
by={}
for z in read('point-summary'):
    k=(z['variant'],z['method'])
    q=int(z['answers'])
    chosen=pts[k][:q]
    by[k+(q,)]=z
    for key in ['sfa','sfr','cfa','cfr']:
        assert int(z[key])==sum(int(r[key]) for r in chosen)
    assert z['ties']=='0'
    if z['method']!='acf_raw':
        assert int(z['guesses'])==sum(r['cert']=='?' for r in chosen)
from fractions import Fraction
def table(name):
    rows={}
    with (S/'results/tables'/(name+'.csv')).open() as f:
        for r in csv.DictReader(f):
            if r['variant'] not in ('base','m5','m30','m60','shift'):continue
            if r.get('hours','8')=='8' and r.get('p','10')=='10':
                rows[r['variant'],r['key']]=r
    pace()
    return rows
pred=table('sampled-estimates')
dec=table('sampled-decisions')|table('sampled-other-grids')
cont=table('time-errors')
for v in ('base','m5','m30','m60','shift'):
    keys=[k for k in pred if k[0]==v]
    assert len(keys)==236
    for f in ('stock','flag','reserved','exact'):
        def value(k):
            return Fraction(int(pred[k]['mid_'+f+'_twice']),2*int(pred[k]['T']))
        def ordering(k):
            return dec[k][f]=='abstain',-abs(value(k)-Fraction(1,10)),k
        seq=sorted(keys,key=ordering)
        assert ordering(seq[212])[:2]!=ordering(seq[213])[:2]
        assert [k[1] for k in seq]==[r['key'] for r in pts[v,'mid_'+f]]
        for q in (213,236):
            z=by[v,'mid_'+f,q]
            for outcomes,name,column in [(dec,'paired','sampled_errors'),(cont,'continuous','continuous_errors')]:
                n=sum((value(k)>Fraction(1,10))!=(outcomes[k][name]=='reject') for k in seq[:q])
                assert int(z[column])==n
    pace()
print('All 20 midpoint checks reproduced from original tables, zero ties at quota.')
for v in ('base','m30'):
    for m in ('mid_stock','mid_flag','mid_reserved','mid_exact','net_uniform','uniform_exact','new_first','old_first'):
        rows=pts[v,m]
        wrong=[int(r['rank']) for r in rows if int(r['sfa']) or int(r['sfr'])]
        shared={r['key'] for r in rows[:213]} & {r['key'] for r in pts[v,'net_uniform'][:213]}
        print(v,m,'common answers with net_uniform',len(shared),'sampled error ranks',wrong)
pace()
cases=defaultdict(list)
for r in read('continuous-detail'):
    cases[r['minutes'],r['field']].append(r)
    L,U,D,E,h=[int(r[i]) for i in ['L_plus','U_minus','C','E','step_ms']]
    assert h*L<=E<=h*U
    assert r['with_D']==('A' if 10*h*U<=D else 'R' if 10*h*L>D else '?')
    assert 10*E-D<=h*int(r['contrast_bound'])
    for v in ['with_D','without_D','combined']:
        assert r[v] in ('?',r['continuous'])
assert len(cases)==6
for s in read('continuous-summary'):
    rows=cases[s['minutes'],s['field']]
    assert len(rows)==len({r['key'] for r in rows})==236
    for k,v in [('A','accept'),('R','reject'),('?','open')]:
        assert sum(r[s['test']]==k for r in rows)==int(s[v])
    assert int(s['covered_C'])==sum(int(r['C']) for r in rows if r[s['test']]!='?')
pace()
assert sum(map(len,pts.values()))==8496
print('All 8496 point estimates and 1416 continuous intervals reconciled.')
hour=Path(sys.argv[2])
for p,d in json.loads((hour/'receipt.json').read_text())['outputs'].items():
    with (hour/p).open('rb') as f:assert file_digest(f,'sha256').hexdigest()==d
with (hour/'point-detail.csv').open() as f:
    h=defaultdict(list)
    for r in csv.DictReader(f):
        v,m,k=r['variant'],r['method'],r['key']
        assert r['T']==pred[v,k]['T'] and r['P']==pred[v,k]['P']
        if v!='m60':
            prior=pts[v,m][int(r['rank'])-1]
            assert prior['key']==k and abs(float(prior['estimate'])-float(r['estimate']))<=1e-12
        if m=='net_uniform':
            h[v].append(int((dec[v,k]['paired']=='reject')!=(r['decision']=='R')))
for v in ('base','m30','m60'):
    assert len(h[v])==236
    print(v,'net uniform sampled errors at 213 and 236',sum(h[v][:213]),sum(h[v]))
pace()
print('Checks passed. CPU, wall',process_time()-cpu,monotonic()-t)
