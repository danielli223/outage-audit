"""Non-numerical handoff audit and small comparisons on saved CSV files."""
from pathlib import Path
import csv,hashlib,json
from collections import Counter
here=Path(__file__).resolve().parent
S=here.parents[1]
tables=S/'results/tables'
def rows(path):
    with path.open() as f: yield from csv.DictReader(f)
age=here.parent/'repair/age'
manifest=json.loads((age/'run-01/manifest.json').read_text())
for f,v in manifest['files'].items():assert hashlib.sha256((age/'run-01'/f).read_bytes()).hexdigest()==v
ref={(v['key'],v['minutes']):v for v in rows(age/'refined.csv')}
check={}
for row in rows(here/'age-results.csv'):
    key,m,name=row['key'],row['m'],row['variant']
    q=ref[key,m]
    assert (key,m,name) not in check
    assert int(row['P'])==int(q['P']) and int(row['T'])==int(q['T'])
    assert int(row['L'])<=int(row['P'])<=int(row['U'])
    label='R' if 10*int(row['L'])>int(row['Tmax']) else 'A' if 10*int(row['U'])<=int(row['Tmin']) and int(row['Tmin'])>0 else '?'
    assert row['label']==label
    check[key,m,name]=row
assert len(ref)==472 and len(check)==472*16
for key,m in ref:
    A=lambda name:check[key,m,name]
    for a,b in [('six_lag','six_rise'),('six_rise','six'),('six','both'),('both_lag','both_rise'),('both_rise','both'),('both','three'),('three','both'),('as_run','same_support'),('both_missing','both'),('both_unit','both')]:
        assert A(a)['label']=='?' or A(a)['label']==A(b)['label']
    assert A('as_run')['label']==A('same_support')['label']
    if A('old_lag3')['label']!=A('three')['label']: print('Changed by future constraint',key,m,A('old_lag3')['label'],A('three')['label'],A('three')['continuous'])
for m in ['15','30']:
    for name in ['six','both']:
        a=[r for (k,grid,n),r in check.items() if grid==m and name==n]
        assert len(a)==236
        print(m,name,'covered',sum(int(r['T']) for r in a if r['label']!='?')/sum(int(r['T']) for r in a),'errors',sum(r['label']=='A' and r['continuous']=='1' or r['label']=='R' and r['continuous']=='0' for r in a))
q=check['K0178','30','both']
print('K0178 rise, paired, allowed',check['K0178','30','both_rise']['L'],q['L'],int(q['T'])//10)
z=[r for r in rows(tables/'sampled-decisions.csv') if r['variant']=='clean_rows' and int(r['T'])>0]
assert len(z)==136
ratios=[]
for operator in sorted(set(r['operator'] for r in z)):
    rem=[r for r in z if r['operator']!=operator]
    n=sum(r['demand_only']=='reject' and r['stock']=='abstain' and r['flag']=='reject' for r in rem)
    ratios.append(100*n/len(rem))
print('Complete-case deletion checks, below 5%, minimum, maximum',len(ratios),sum(r<5 for r in ratios),min(ratios),max(ratios))
assert len(ratios)==22 and sum(r<5 for r in ratios)==4
for k in (2,4):
    b=8*k
    L=sum(max(0,h*k-b-1) for h in (7,10))
    U=sum(max(0,h*k-b+1) for h in (7,10))
    print('D=17, disjoint example, minutes, lower/upper %, verdict',60//k,100*L/(17*k),100*U/(17*k),'R' if 10*L>17*k else '?')
assert 10*4>36 and 10*4<=36+10*0.5
print('Dilution 4/36 to 4/41. All checks passed.')
