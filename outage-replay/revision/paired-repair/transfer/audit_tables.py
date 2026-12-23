"""Read-only check of all supplied aggregates, labels, parity and exposure scaling."""
from pathlib import Path
from collections import defaultdict, Counter
import hashlib, json, sys
from verify import rows
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'repair/age'))
from limits import preflight,guard

def read(name):return json.loads((here/name).read_text())
def label(a,t):return 'R' if 10*a>t else 'A'
def diff(a,b):return int(a)!=int(b)

def check(path,year):
    guard(32<<20)
    allrows=rows(path/'base.csv')
    if (path/'treatments.csv').exists():allrows+=rows(path/'treatments.csv')
    panels=defaultdict(list)
    expected=set()
    for x in allrows:
        m=x['m']
        assert m in ('15','30')
        T,P,C,E=(int(x[f]) for f in ('T','P','C','E'))
        assert T>0 and C>0 and 0<=P<=T and 0<=E<=C
        x['sample']=label(P,T)
        x['continuous']=label(E,C)
        methods=['sample']
        for f in x:
            if not f.endswith('_L'):continue
            field=f[:-2]
            methods.append(field)
            q,t=(E,C) if field.startswith('trusted_') else (P,T)
            lo,hi=int(x[f]),int(x[field+'_U'])
            assert 0<=lo<=q<=hi
            assert x[field]==('R' if 10*lo>t else 'A' if 10*hi<=t else '?')
        for tag in [x['treatment']]+(['exclude_prior'] if year==2025 and x['touch']=='0' else []):
            panels[tag,m].append(x)
            expected.update((tag,m,f) for f in methods)
    for s in rows(path/'coverage.csv'):
        t,m,f=(s[k] for k in ('treatment','m','method'))
        expected.remove((t,m,f))
        g=panels[t,m]
        assert int(s['n'])==len(g)==len(set(v['key'] for v in g))
        answered=[v for v in g if v[f]!='?']
        assert int(s['year'])==year and int(s['operators'])==len({v['op'] for v in g})
        for k in ('rows','C','T'):assert int(s[k])==sum(int(v[k]) for v in g)
        for k in ('C','T'):assert int(s[k+'settled'])==sum(int(v[k]) for v in answered)
        assert int(s['settled'])==len(answered)
        for k,c in (('accepted','A'),('rejected','R'),('open','?')):assert int(s[k])==sum(v[f]==c for v in g)
        for k,c in (('continuous_FA','A'),('continuous_FR','R')):
            assert int(s[k])==sum(v[f]==c!=v['continuous'] for v in g)
        assert int(s['gain_over_pair'])==sum(v['both']=='?' for v in answered)
        assert int(s['loss_vs_pair'])==sum(v[f]=='?' and v['both']!='?' for v in g)
        if s['change_vs_inclusive']:
            ref=f.split('_')[-1]
            assert int(s['change_vs_inclusive'])==sum(v[ref]!=v[f] for v in g)
    assert not expected
    if year==2024:
        details=rows(path/'stress.csv')
        assert len(details)==472
        for r in rows(path/'stress-summary.csv'):
            for k,n in r.items():
                if k=='m':continue
                assert int(n)==(max if k.endswith('_peak') else sum)(int(v[k]) for v in details if v['m']==r['m'])
        for p in rows(path/'probes.csv'):
            t=int(p['T'])
            assert (label(int(p['P']),t)!=label(int(p['alternate']),t))==bool(int(p['flips']))
    print(path.name,len(allrows),'history-grid rows',len(panels),'panels',len(rows(path/'coverage.csv')),'coverage rows checked')
    return {(v['key'],v['m']):v for v in allrows if v['treatment']=='base'}

def main():
    preflight()
    proof=read('freeze-proof.json')
    assert hashlib.sha256((here/'freeze-original.txt').read_bytes()).hexdigest()==proof['sha256']
    source=read('source-01.json')
    assert proof['at']<source['utc'] and source['bytes']==proof['expected_bytes'] and source['url']==proof['source']
    fields=read('fields-01.json')
    assert source['sha256']==fields['source']==read('extract25-01.json')['source']
    assert fields['retained']==sum(int(k)*n for k,n in fields['classes'].items())
    assert fields['distinct']==sum(fields['classes'].values()) and all(int(k)%2==0 for k in fields['classes'])
    base24=check(here/'run24-01',2024)
    base=check(here/'run25-01',2025)
    redact=check(here/'repeated25-02',2025)
    half=check(here/'half25-01',2025)
    assert len(base24)==472 and len(base)==478 and set(base)==set(redact)==set(half)
    assert read('repeated25-02/repeats.json')['classes']==read('half25-01/halving.json')['classes']
    for key,r in base.items():
        for k in ('rows','P','T','C','E'):assert int(r[k])==2*int(half[key][k])
        assert r['both']==redact[key]['both']==half[key]['both'] and r['sample']==redact[key]['sample']==half[key]['sample']
    for name,tbl in [('repeated25-02/repeats.json',redact),('half25-01/halving.json',half)]:
        result=read(name)
        assert sum(result['classes'].values())==723953 and sum(int(k)*v for k,v in result['classes'].items())==fields['retained']
        for m in ('15','30'):
            assert sum(int(r['rows']) for r in tbl.values() if r['m']==m)==result['stats']['kept']
            for k,v in result['stats'].items():
                if k.startswith(m+'_changes_'):
                    f=k.split('_changes_')[1]
                    if f=='reference':f='sample'
                    assert v==sum(r[f]!=tbl[id_][f] for id_,r in base.items() if id_[1]==m)
    print('Checked protocol digest, recorded chronology, multiplicities, reference totals, changes and boundary arithmetic',guard())
if __name__=='__main__':main()
