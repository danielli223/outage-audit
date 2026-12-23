"""Compare the frozen pilot to the improved implementation under its old support rule."""
import json,csv
import sys
from pathlib import Path
from collections import Counter

folder=Path(sys.argv[1])
root=Path(__file__).resolve().parents[2]
original=list(csv.DictReader((root/'pilot/results.csv').open()))
keys=sorted({(int(r['group']),r['operator']) for r in original})
pilot={('K%04d'%(keys.index((int(r['group']),r['operator']))+1),r['hours']):r for r in original}
check=Counter()
rows=[json.loads(line) for line in (folder/'records.jsonl').open()]
meta=json.loads((folder/'start.json').read_text())
assert __debug__ and meta['mode']=='pilot' and meta['year']==2023
for row in rows:
    if row['variant']!='relaxed': continue
    orig=pilot[row['key'],'8']
    assert row['T']==int(orig['unit_ticks']) and row['C']==int(orig['unit_ms'])
    assert row['P']['8']==int(orig['paired']) and row['E']==int(orig['paired_ms'])
    assert row['bounds']['exact']['8'][2]==int(orig['block_lower'])
    check['paired_and_block']+=1
    for field in ('stock','flag','uniform','reserved','dyadic','exact'):
        assert row['bounds'][field]['8'][:2]==[int(orig[field+'_lo']),int(orig[field+'_hi'])]
        check['relaxed_interval_pairs']+=1
    for k,j in [('net_oldest_ended','net_young'),('net_youngest_ended','net_old')]:
        assert row['points']['8'][j]==int(orig[k])
        check['forced_estimates']+=1
    assert row['local']['lower']['positive']==0
    check['lower_increment']+=row['local']['lower']['total']
    check['upper_increment']+=row['local']['upper']['total']
    check['T']+=row['T']
    check['M']+=row['M']
    check['q']+=row['q']
    for mode in ('index','fixed'):
        check[mode+'_flag']+=row['costs']['flag']['whole'][mode]
for row in rows:
    if row['variant']=='base':
        for h in ('2','4','8','12'):
            assert row['P'][h]==int(pilot[row['key'],h]['paired'])
            check['paired_horizons']+=1
if check['paired_and_block']==32:
    target=dict(T=81437727,M=694196,q=12357,lower_increment=8395858,upper_increment=40735,
                index_flag=23264,fixed_flag=86787)
    for k in target:assert check[k]==target[k],(k,check[k],target[k])
print('Reconciled against untouched pilot and published development diagnostics',dict(check))
