"""Summarize exploratory checked results by cadence, preserving adverse cases."""
import csv,sys
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'repair/age'))
from limits import preflight,guard
preflight()
with open(sys.argv[1]) as f:sample=list(csv.DictReader(f))
with open(sys.argv[2]) as f:clock={r['key']:r for r in csv.DictReader(f)}
assert len(sample)==len(clock)==18 and {q['key'] for q in sample}==set(clock)
for m in ('15','30'):
    rows=[q for q in sample if q['key'].endswith('_'+m)]
    print('minutes',m,'cases',len(rows),'max variables',max(int(q['variables']) for q in rows))
    for t in ('before','after','shift_after'):
        print(t,dict(Counter(q[t] for q in rows)))
    for tail in ('','_shift'):
        gap=lambda q,f:int(q[f+tail+'_gap'])
        L=[gap(q,'L') for q in rows]
        U=[gap(q,'U') for q in rows]
        width=sum(int(q['U'+tail])-int(q['L'+tail]) for q in rows)
        exact=width-sum(L)-sum(U)
        print(tail or 'sampled','lo/hi/both tight',L.count(0),U.count(0),sum(l+u==0 for l,u in zip(L,U)))
        print('summed gaps lo/hi',sum(L),sum(U),'summed width from',width,'to',exact,'reduction %',round(100*(width-exact)/width,5))
        d=lambda q:int(q['D_ms'])/(60000*int(m)) if tail else int(q['T'])
        print('max gap pp lo/hi/width',*[round(100*max(v/d(q) for q,v in zip(rows,col)),6) for col in [L,U,[l+u for l,u in zip(L,U)]]])
    t=[clock[q['key']] for q in rows]
    print('original opposite',sum(int(q['original_opposite']) for q in t),
          'reassigned opposite',sum(int(q['reassigned_opposite']) for q in t),
          'final',dict(Counter(q['result'] for q in t)))
    for q in t:
        if q['original_opposite']=='0':print('changed or limited',q['key'],q['result'])
    guard()
