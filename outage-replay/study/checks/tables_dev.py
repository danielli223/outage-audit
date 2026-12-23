"""Light developer checks of table arithmetic. Uses only synthetic records and saved 2023 development results."""
import csv
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS',
             'MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[name]='1'
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from report_core import Key, FIELDS, HOURS, verdict
from tables import emit


def rows(folder,table,**filters):
    prefix = folder/('sampled-'+table)
    files = sorted(prefix.glob('part-*.csv')) if prefix.is_dir() else [prefix.with_suffix('.csv')]
    for path in files:
        with path.open(encoding='utf-8',newline='') as f:
            for r in csv.DictReader(f):
                assert None not in r and None not in r.values()
                if all(r[k]==str(v) for k,v in filters.items()):
                    yield r


def only(folder,table,**filters):
    row, = rows(folder,table,**filters)
    return row


def fixture(T,P,stock,flag,exact,key,local_width=0):
    """Algebraic table tests only. These repeated horizons are deliberately artificial."""
    bounds = {f:{str(h):list(stock if f=='stock' else exact if f=='exact' else flag)
                 for h in HOURS} for f in FIELDS}
    point = {str(h):dict(net_young=stock[0],net_old=stock[1],exact_low=exact[0],
                         exact_high=exact[1],mid2={f:sum(bounds[f][str(h)][:2]) for f in FIELDS})
             for h in HOURS}
    def split(value,positive):
        width = local_width if value else 0
        return dict(total=value,positive=value if positive else 0,both=0,
                    demand=value if width else 0,slack=value if width else 0,width=width)
    local = dict(lower=split(flag[0]-stock[0],False),upper=split(stock[1]-flag[1],True))
    age = dict(basic=[0,T],convex=[0,T],tight=[P,P],sums={'8':P})
    witness = {name:dict(runs=1,excess={str(h):value for h in HOURS})
               for name,value in zip(('lower','upper'),exact)}
    return dict(T=T,key=key,op='O',P={str(h):P for h in HOURS},minutes=15,
                overlap_T=T,mixed_T=T,overlap_P=P,points=point,bounds=bounds,
                local=local,age=age,witness=witness)


def edges():
    q = (1<<54)+3
    assert verdict(q,q,q*10,10)=='accept' and verdict(q,q+1,q*10,10)=='abstain'
    assert verdict(q+1,q+1,q*10,10)=='reject'
    assert verdict(0,0,0,10) is None
    accept = fixture(360,36,[0,40,0],[0,36,0],[0,36,0],'A')
    reject = fixture(4001,800,[0,800,0],[792,800,769],[792,800,769],'R',8)
    unresolved = fixture(100,10,[0,14,0],[0,14,0],[8,12,0],'U')
    severe = fixture(100,10,[0,14,0],[0,14,0],[8,13,0],'S')
    zero = fixture(0,0,[0]*3,[0]*3,[0]*3,'Z')
    test = [accept,reject,unresolved,severe,zero]
    for q,band in ((9,'0_to_1'),(12,'over_1_to_2'),(20,'over_2_to_10'),(21,'over_10')):
        k = Key(fixture(100,q,[0,25,0],[0,25,0],[0,25,0],'B'),8,10,True,'base')
        assert k.bin==band
    broken = deepcopy(accept)
    broken['bounds']['flag']['8'][1] = 35
    try:
        Key(broken,8,10,True,'base')
    except ValueError:
        pass
    else:
        raise AssertionError('false acceptance was not rejected')
    with TemporaryDirectory() as td:
        out = Path(td)
        panel = dict(base=test,without_O=[],empty=[zero])
        original = deepcopy(panel)
        emit(panel,out)
        assert original==panel
        c = only(out,'criteria',variant='base')
        assert [int(c[k]) for k in ('N','gain','new_accept','new_reject','demand','unresolved','severe')]==[4,2,1,1,1,2,1]
        assert only(out,'criteria',variant='without_O')['gain_pp']==''
        assert only(out,'criteria',variant='empty')['ceiling']==''
        joint = list(rows(out,'joint',variant='base'))
        assert len(joint)==36 and sum(int(r['keys']) for r in joint)==2
        assert all(r['W']==r['local_W']=='' for r in joint if not int(r['keys']))
        assert sum(int(r['W_ge4']) for r in joint)==1
        r = only(out,'attribution',variant='base',key='R')
        assert r['demand_suffices']=='True' and r['flag_block']=='reject' and r['local_W']=='8'
        assert only(out,'attribution',variant='base',key='A')['positive_D']=='4'
        assert only(out,'decisions',variant='base',key='Z')['paired']==''
        assert only(out,'crossings',key='Z',p=10,field='flag')['first_feasible']=='undefined'
        assert only(out,'crossings',key='R',p=10,field='flag')['first_feasible']=='none'
        assert all(r['gain']=='0' and not r['full_fraction'] for r in rows(out,'gains',variant='empty'))
        assert all(r['within_gain']=='' for r in rows(out,'joint',variant='empty'))
    print('Synthetic table checks passed for empty cohorts, no gains, both gain directions, '
          'the joint counterexample, thresholds, false certificates and width cutoffs.')


def margins():
    # Artificial counts put every group, exposure and operator minimum on its
    # boundary. One extra exposure tick must make both weighted tests miss.
    base = []
    for i in range(100):
        if i<5:
            r = fixture(100,11,[0,15,0],[11,15,0],[11,15,0],str(i),4)
        elif i<10:
            r = fixture(100,10,[0,11,0],[0,10,0],[0,10,0],str(i))
        elif i<20:
            r = fixture(100,10,[0,14,0],[0,14,0],[8,13 if i<15 else 12,0],str(i))
        else:
            r = fixture(100,10,[0,10,0],[0,10,0],[0,10,0],str(i))
        r['op'] = 'O'+str(i%3 if i<20 else i%10)
        base.append(r)
    right = [*base[:-1],dict(fixture(101,10,[0,10,0],[0,10,0],[0,10,0],'99'),op='O9')]
    with TemporaryDirectory() as td:
        out = Path(td)
        emit(dict(base=base,changed=right,without_O0=[r for r in base if r['op']!='O0']),out)
        d = only(out,'criteria',variant='base')
        for name in ('gain_10pp','demand_margin','coverage_margin','severity_margin',
                     'positive_numeric','negative_numeric','consequential_numeric'):
            assert d[name]=='True'
        assert d['demand_ops']==d['severe_ops']==d['unresolved_ops']=='3'
        other = only(out,'criteria',variant='changed')
        assert other['ambiguity_T_10pp']==other['severe_T_5pp']=='False'
        assert other['ambiguity_10pp']==other['severe_5pp']=='True'
        assert only(out,'criteria',variant='without_O0')['breadth']=='False'
        assert only(out,'changes',variant='changed',family='criterion',measure='coverage_margin')['change']=='lost'
        assert only(out,'changes',variant='without_O0',family='criterion',measure='positive_numeric')['change']=='lost'
    print('Exact margins passed at equality and failed on the intended side of each boundary.')


def pilot():
    from summarize import read_panel
    root = Path(__file__).resolve().parents[1]/'dev32'
    assert json.loads((root/'start.json').read_text())['year']==2023
    panel = read_panel(root)
    assert len(panel['base'])==32
    with TemporaryDirectory() as td:
        out = Path(td)
        emit(panel,out)
        # Saved relaxed-support evidence in plan/round3 and plan/repair.
        d = only(out,'criteria',variant='relaxed')
        want = dict(T=81437727,N=32,operators=23,paired_accept=10,paired_reject=22,
                    gain=9,gain_ops=9,gain_T=23340153,new_accept=0,new_reject=9,
                    unresolved=8,unresolved_T=17085575,severe=4,severe_T=11973718,
                    lower_change=8395858,upper_change=40735,demand=3)
        assert all(int(d[k])==v for k,v in want.items())
        assert sorted(int(x['local_W']) for x in rows(out,'attribution',variant='relaxed',
                                                       demand_suffices=True))==[10520,68409,152982]
        joint = list(rows(out,'joint',variant='relaxed'))
        assert len(joint)==36
        observed = {(r['demand_suffices'],r['flag_block'],r['exact_block']):
                    (int(r['keys']),int(r['cell_T'])) for r in joint if int(r['keys'])}
        assert observed=={('True','abstain','reject'):(2,13722474),('True','reject','reject'):(1,1295339),
                          ('False','abstain','reject'):(1,1049608),('False','abstain','abstain'):(5,7272732)}
        assert only(out,'intersections',variant='relaxed',direction='all',
                    intersection='demand_beyond_exact_block')['keys']=='0'
        assert only(out,'subsets',variant='relaxed',subset='near_8_12')['gain']=='0'
        # Independently recompute the entire primary grid policy menu at all thresholds.
        for v in ('base','m30','relaxed'):
            for item in rows(out,'coverage',variant=v):
                h,p,m = item['hours'],int(item['p']),item['method']
                if m.startswith('demand_'):
                    continue
                observed = {x:[0,0] for x in ('accept','reject','abstain')}
                for r in panel[v]:
                    T = r['T']
                    if T==0:
                        continue
                    if m in ('paired','age_tail'):
                        a = b = r['P'][h]
                    elif m.startswith('age_'):
                        a,b = r['age'][m[4:]]
                    else:
                        L,b,B = r['bounds'][m.split('_')[0]][h]
                        a = B if m.endswith('_block') else L
                    label = 'reject' if a*100>p*T else 'abstain' if b*100>p*T else 'accept'
                    observed[label][0]+=1
                    observed[label][1]+=T
                assert all([int(item[k]),int(item[k+'_T'])]==count for k,count in observed.items())
        assert len(list(rows(out,'operator-cases')))==23*25
        assert len(list(rows(out,'pairs',variant='base',hours=8,p=10,subset='all')))==300
        assert all(int(r['false_accept'])==int(r['false_reject'])==0 for r in rows(out,'coverage'))
        assert len(list(rows(out,'operator-ranges',measure='gain_pp')))==1
    print('Saved 2023 development checks passed for the menu, age comparisons, all joint cells, '
          'local widths, sensitivity counts and operator targets.')


if __name__=='__main__':
    if hasattr(os,'nice'):
        os.nice(15)
    edges()
    margins()
    if sys.argv[1:]==['--dev32']:
        pilot()
