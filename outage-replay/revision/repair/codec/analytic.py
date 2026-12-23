"""Exploratory checks using only the immutable anonymous summaries, no raw records."""
import csv, gzip, hashlib, json
from collections import Counter
from examples import S, bits, octets, width, pace


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def baseline():
    manifest = json.loads((S/'results/archive.json').read_text())['files']
    def checked(name):
        p = S/'results'/name
        assert sha(p) == manifest[name]['sha256']
        print('Verified',name,sha(p))
        return p
    out={}
    with gzip.open(checked('run/records.jsonl.gz')) as rows:
        for j,line in enumerate(rows):
            if j%200==0:
                pace()
            r=json.loads(line)
            if r['variant']!='base': continue
            k=r['key']
            assert k not in out and r['T']>0 and r['minutes']==15
            out[k] = {c:r[c] for c in ('M','q','bounds','costs','T','P','n','J','peak','sampled_starts','op')}
    assert len(out)==236 and sum(v['T'] for v in out.values())==580078387
    with checked('tables/cost-keys.csv').open() as f:
        for r in csv.DictReader(f):
            if r['variant']!='base' or r['field']=='stock':continue
            z=out[r['key']]
            assert all(v==int(r[a]) for a,v in z['costs'][r['field']][r['batch']].items())
            assert label(z,r['field'])==r['label']
    return out


def label(r,field):
    L,U,_ = r['bounds'][field]['8']
    assert 0<=L<=r['P']['8']<=U<=r['T']
    return classify(L,U,r['T'])


def classify(L,U,T):
    assert 0<=L<=U<=T and T>0
    return 'accept' if 10*U<=T else ('reject' if 10*L>T else 'abstain')


def interval(r):
    M,q=r['M'],r['q']
    A=width(M+1)+q*width(M) if M else 0
    B=bits(M,q,0)
    e=r['costs']['exact']['whole']
    assert octets(A)==r['costs']['flag']['whole']['index']
    # All old entries are padded. Intersect feasible unpadded value widths V.
    lower=max(0,8*e['index']-7-A)
    upper=8*e['index']-A
    plain=octets(B+lower),octets(B+upper)
    if M==0:return plain,(0,0),(0,0)
    lower=max(lower,8*e['bitmap']-7-M)
    upper=min(upper,8*e['bitmap']-M,q*width(r['peak']))
    candidates=[]
    for V in range(lower,upper+1):
        # For exact, dense reachable ranks cost the fixed width. Try every legal pad.
        if any(octets(2+min(fixed,M+V,A+V))==e['adaptive']
               for fixed in range(8*e['fixed']-7,8*e['fixed']+1)):
            candidates.append(V)
    assert candidates
    return plain,(octets(B+min(candidates)),octets(B+max(candidates))),(min(candidates),max(candidates))


def totals(recs):
    c=Counter()
    for r in recs.values():
        M,q=r['M'],r['q']
        c['M']+=M
        c['q']+=q
        c['flag']+=octets(bits(M,q,0))
        broad,tight,_=interval(r)
        for bound,values in [('index',broad),('tight',tight)]:
            c[bound+'_min']+=values[0]
            c[bound+'_max']+=values[1]
        c['dense_pair']+=octets(2*r['n']*width(r['T']+1))
        Ls,Us,_=r['bounds']['stock']['8']
        for field in ('flag','exact'):
            L,U,_=r['bounds'][field]['8']
            for model,down,up in [('one_unit',32,32),('arbitrary',32*r['peak'],32*(1 if field=='flag' else r['peak']))]:
                v=classify(max(Ls,L-down),min(Us,U+up),r['T'])
                c[field+'_'+model+'_'+v]+=1
                if v!='abstain':
                    assert v==label(r,field)
    print(json.dumps(c,sort_keys=True,indent=2))
    assert (c['M'],c['q'],c['flag'],c['index_min'],c['index_max'])==(4982357,80106,68768,127359,127566)
    return c


if __name__=='__main__':
    assert __debug__
    print('Exploratory summary-only check. One unit refers to a bound of one on endpoint changes at a single boundary.')
    totals(baseline())
    print('Checks passed')
