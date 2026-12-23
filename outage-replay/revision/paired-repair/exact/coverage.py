"""Check original sampled pairings against all archived series and extend the panel table."""
from verify import here,root,age,histories,guard,input_rows,label
from clock import unpack
from collections import Counter
from itertools import accumulate
import csv
pairs=unpack(here/'pairs.json.gz')
observed=set()
for k,m,(x,r,a) in histories(age/'run-01',only=pairs):
    key=k+'_'+str(m)
    for offset,arr in [(0,x),(1,r)]+[(h*60//m,t) for h,t in a.items()]:
        field=[0]*(len(x)+1)
        for s,e,c in pairs[key]:
            if s+offset<e:
                field[s+offset]+=c
                field[e]-=c
        assert list(accumulate(field))==arr.tolist()+[0]
    observed.add(key)
    guard(32<<20)
assert observed==set(pairs)
print('Original cases matching stock, entry carry, 1/3/6/12/24-hour ages',len(observed))
with (here/'elapsed.csv').open() as f:
    end={r['key']:r for r in csv.DictReader(f)}
with (root/'repair-7/continuous.csv').open() as f:
    panel=[r for r in csv.DictReader(f) if r['ages']=='both']
assert set(end)==set(pairs)
for m in [15,30]:
    rows=[r for r in panel if r['m']==str(m)]
    assert len(rows)==len(set(r['key'] for r in rows))==236
    before=Counter()
    after=Counter()
    exposure=Counter()
    for r in rows:
        key=r['key']+'_'+str(m)
        C=int(r['C_ms'])
        truth=label(int(r['E_ms']),int(r['E_ms']),C)
        assert truth==r['truth']
        d=m*60000
        y=label(int(r['L_shift'])*d,int(r['U_shift'])*d,C)
        assert y==r['shift']
        before[y]+=1
        if y=='?':
            t=end[key]
            assert C==1000*int(t['D'])
            y='?' if t['result']=='opposite' else t['result']
        assert y=='?' or y==truth
        after[y]+=1
        exposure[y]+=C
    D=sum(exposure.values())
    assert D==522985076729000
    print(m,'prior',dict(before),'final',dict(after),'unit-ms',dict(exposure),
          'covered %',round(100*(D-exposure['?'])/D,6))
guard()
