"""Aggregate anonymous follow-up intervals and compare like decisions."""
import collections
import json,sys
from pathlib import Path
root=Path(sys.argv[1])
allrows=[json.loads(s) for s in (root/'screen.jsonl').open()]
assert len(allrows)==472
def decision(pair,T):
    L,U=pair
    return 'A' if 10*U<=T else 'R' if 10*L>T else '?'
def compare(rows):
    p=collections.Counter()
    for row in rows:
        p.update(row['prices'])
    total=sum(r['T'] for r in rows)
    answer={}
    for r in rows:
        r['d']={f:decision(pair,r['T']) for f,pair in r['bounds'].items()}
        r['d']['original_union']=r['d']['tight'] if r['d']['tight']!='?' else r['d']['exact']
        r['d']['union']=r['d']['strip5'] if r['d']['strip5']!='?' else r['d']['exact']
        r['d']['union_flag']=r['d']['strip5'] if r['d']['strip5']!='?' else r['d']['flag']
        l,u=r['bounds']['exact']
        r['severe']=100*l<=8*r['T'] and 100*u>12*r['T']
    for f in rows[0]['d']:
        settled=[r for r in rows if r['d'][f]!='?']
        assert all((10*r['P']<=r['T'])==(r['d'][f]=='A') for r in settled)
        a=sum(r['d'][f]=='A' for r in settled)
        exposure=sum(r['T'] for r in settled)
        answer[f]=dict(settled=len(settled),accept=a,reject=len(settled)-a,
            T_settled=exposure,pct_T=round(100*exposure/total,5),
            severe_resolved=sum(r['severe'] for r in settled),
            width=sum(r['bounds'][f][1]-r['bounds'][f][0] for r in rows) if f in rows[0]['bounds'] else None,
            continuous_FA=sum(r['d'][f]=='A' and r['continuous_reject'] for r in settled),
            continuous_FR=sum(r['d'][f]=='R' and not r['continuous_reject'] for r in settled))
        for ref in ('tight','strip5','flag','exact','original_union','union','union_flag'):
            answer[f][ref]=[sum(r['d'][ref]=='?' for r in settled),
                sum(r['d'][f]=='?' and r['d'][ref]!='?' for r in rows)]
    return dict(T=total,decisions=answer,prices=dict(sorted(p.items())))
out={str(m):compare([r for r in allrows if r['minutes']==m]) for m in (15,30)}
print(json.dumps(out,indent=2))
