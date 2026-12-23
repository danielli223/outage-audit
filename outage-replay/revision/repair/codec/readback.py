"""Read-only post-run arithmetic checks, using anonymous summaries only."""
from collections import Counter,defaultdict
from math import comb
from pathlib import Path
import csv,gzip,json,sys
from time import monotonic,process_time,sleep

root=Path(__file__).resolve().parent
S=root.parents[2]
daydir=Path(sys.argv[1])
output=Path(sys.argv[2])
start,cpu=monotonic(),process_time()


def rows(path):
    with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open()) as f:
        yield from csv.DictReader(f)


def check_time():
    elapsed=monotonic()-start
    used=process_time()-cpu
    assert used<8 and elapsed<30
    sleep(max(0,used/.3-elapsed))


def cost(M,q,V):
    a=M.bit_length()+(comb(M,q)-1).bit_length()
    return (a+7)//8,(a+V+7)//8


assert __debug__
assert json.loads((daydir/'manifest.json').read_text())['source_sha256']==json.loads((S/'results/run/environment.json').read_text())['source_sha256']
agg=defaultdict(Counter)
for i,r in enumerate(rows(daydir/'daily.csv.gz')):
    if i%3000==0:
        check_time()
    k=r['key']
    M,q,V=(int(r[c]) for c in ('M','q','V'))
    fb,eb=cost(M,q,V)
    agg[k].update(M=M,q=q,V=V,flag=fb,exact=eb)
tagged={(r['key'],r['batch'],r['field']):int(r['enumerative_bytes']) for r in rows(output/'price-detail.csv')}
for k,c in agg.items():
    F,E=cost(c['M'],c['q'],c['V'])
    assert (F,E)==(tagged[k,'whole','flag'],tagged[k,'whole','exact'])
    assert (c['flag'],c['exact'])==(tagged[k,'daily','flag'],tagged[k,'daily','exact'])
assert len(agg)==236 and len(tagged)==236*2*8
summary=list(rows(output/'price-summary.csv'))
for r in summary:
    assert int(r['new_price'])==sum(tagged[k,r['batch'],r['field']] for k in agg)
    assert int(r['new_price'])<int(r['old_price'])
    assert int(r['old_dearer'])==0
    assert int(r['new_exact_dearer'])==0
for h in ('whole','daily'):
    diffs=[tagged[k,h,'exact']-tagged[k,h,'flag'] for k in agg]
    print(h,'matched exact minus flag',sum(diffs),'positive',sum(x>0 for x in diffs),'zero',diffs.count(0))

hist={r['key']:r for r in rows(output/'histograms.csv')}
keymeta={r['key']:r for r in rows(daydir/'key.csv')}
guards={(r['key'],r['field']):r for r in rows(output/'guard-detail.csv')}
pairs=Counter()
histprice=unit_safe=0
with gzip.open(S/'results/run/records.jsonl.gz','rt') as source:
    for i,line in enumerate(source):
        if i%200==0:check_time()
        z=json.loads(line)
        if z['variant']!='base':continue
        k=z['key']
        meta=keymeta[k]
        T,n,R=z['T'],z['n'],z['sampled_starts']
        q=[int(meta[s]) for s in ('lower','upper')]
        charged=T.bit_length()+sum(n.bit_length()+(comb(n,s)-1).bit_length()+(comb(R-1,s-1)-1).bit_length() for s in q)
        assert (charged+7)//8==int(hist[k]['compositions'])
        histprice+=(charged+7)//8
        labels=[]
        for f in ('flag','exact'):
            L,U,_=z['bounds'][f]['8']
            if f=='exact':
                unit_safe+=int((U+32)<=T//10 or L-32>T//10)
            live=guards[k,f]
            if z['bounds']['stock']['8'][1]<=T//10:
                v='accept'
            elif U<=T//10 and int(meta['rise_exact'])<=T//10-U:
                v='accept'
            elif int(meta['drop_'+f])<L-T//10:
                v='reject'
            else:
                v='abstain'
            assert v==live['guarded']
            labels.append(v)
            if v=='accept':assert z['P']['8']<=T//10
            if v=='reject':assert z['P']['8']>T//10
        assert labels[0]=='abstain' or labels[0]==labels[1]
        pairs[tuple(labels)]+=1
assert len(hist)==len(keymeta)==sum(pairs.values())==236 and len(guards)==472
print('Histogram pair with ranked cuts',histprice)
print('Guarded flag and exact outcomes',sorted(pairs.items()))
print('At most one unit of exact count error, using only the 32-tick perturbation bound:',unit_safe)
for r in rows(output/'guard-summary.csv'):
    f=r['field']
    kept=[a for a in guards.values() if f==a['field'] and a[r['mode']]!='abstain']
    mass=sum(int(a['T']) for a in kept)
    assert mass==int(r['settled_T']) and len(kept)==int(r['settled'])
    print(f,r['mode'],len(kept),mass,'%.4f%% of histories, %.4f%% of exposure'%(len(kept)*100/236,100*mass/580078387))
print('Readback passed')
