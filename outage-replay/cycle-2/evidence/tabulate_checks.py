"""Report all requested cross-classifications, ties, shifts and exposure-weighted counts."""
import sys,csv
from collections import Counter
from itertools import product
from pathlib import Path
folder=Path(sys.argv[1])
dest=folder.parent
trans=Path(__file__).resolve().parents[2]/'revision/paired-repair/transfer'
def read(p):return list(csv.DictReader(p.open()))
def save(name,rows):
    with (dest/name).open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def tally(rows):
    freq=Counter(r['op'] for r in rows)
    return len(rows),len(freq),max(freq.values(),default=0),sum(int(r['T']) for r in rows)
def selected(r,m):
    if m in ['gain','demand']:return r[m]=='1'
    return r[m]!='?'
all24=read(folder/'original24.csv')
combined=read(folder/'matched25.csv')
raw=[r for r in combined if r['view']=='original'];unique=[r for r in combined if r['view']=='unique']
assert len(raw)==len(unique)==239 and sum(int(r['rows']) for r in unique)==741926
assert sum(int(r['rows']) for r in raw)==1486056 and sum(int(r['rows']) for r in all24)==689814
assert sum(int(r['demand']) for r in all24)==9
assert sum(int(r['near']) for r in all24)==29
assert sum(int(r['within1']) for r in all24)==13
out=[]
methods=['stock','flag','gain','demand','exact','six','both']
for name,rows in [('2024',all24),('2025',raw),('unique25',unique)]:
    for recur,margin,label in product(['all'] if name=='2024' else ['all','1','0'],['all','1','0'],['all','A','R']):
        cell=[r for r in rows if (r['recurrent']==recur or recur=='all') and (margin=='all' or r['near']==margin) and (r['truth']==label or label=='all')]
        o=dict(panel=name,recurring=recur,near=margin,label=label)
        for k in ['total']+methods:
            n,nop,largest,T=tally(cell if k=='total' else [r for r in cell if selected(r,k)])
            o.update({k:n,k+'_ops':nop,k+'_max':largest,k+'_T':T})
        out.append(o)
        if margin=='all' and label!='all':continue
        if margin=='0' or (recur!='all' and label!='all'):continue
        print(name,recur,margin,label,'N/op/max/stock/+flag/D/exact/6/12',*(o[k] for k in ['total','total_ops','total_max','stock','gain','demand','exact','six','both']),'Dops',o['demand_ops'],'Age max',o['six_max'],o['both_max'])
save('strata.csv',out)
print('2024 order split total widths',*(sum(int(a[f+'_U'])-int(a[f+'_L']) for a in all24) for f in ['exact','strat']))
print('first changed',next(r for r in all24 if r['strat']!=r['exact']))
print('still ambiguous',[r['key'] for r in all24 if r['strat']=='?'])
for a,b in zip(raw,unique):
    assert (a['key'],a['op'],a['recurrent'])==(b['key'],b['op'],b['recurrent'])
for m in ['truth','near']+methods:
    print('raw/unique',m,dict(Counter((a[m],b[m]) for a,b in zip(raw,unique))))
for n in ['half25-01','repeated25-02']:
    panel=[r for r in read(trans/n/'base.csv') if r['m']=='15']
    assert [r['key'] for r in panel]==[r['key'] for r in raw]
    for m in ['flag','exact','six','both']:
        print('raw/'+n,m,dict(Counter((a[m],b[m]) for a,b in zip(raw,panel))))
    if n=='half25-01':assert all(a[m]==b[m] for m in ['flag','exact','six','both'] for a,b in zip(raw,panel))
