"""Independent integer check, no optimizer, raw source, or author verifier."""
import os,sys,time,resource,json,csv,gzip,struct,zipfile,hashlib
from pathlib import Path
from collections import Counter,deque
from itertools import accumulate
stamp=time.monotonic()
assert sys.flags.optimize==0 and os.getpriority(os.PRIO_PROCESS,0)>=15
assert all(os.environ[k]=='1' for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'])
def guard():
    elapsed=time.monotonic()-stamp
    assert time.process_time()<85 and elapsed<295
    assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)<575*1024**2
    time.sleep(max(0,time.process_time()/0.32-elapsed))
R=Path(__file__).resolve().parents[1]
E=R/'paired-repair'/'exact'
def rows(path):
    with open(path) as f:
        return list(csv.DictReader(f))
ref={t['key']+'_'+t['m']:t for t in rows(R/'repair-7/continuous.csv') if t['ages']=='both'}
stat={z['key']:z for z in rows(E/'exact.csv')}
time_out={z['key']:z for z in rows(E/'elapsed.csv')}
data=gzip.decompress((E/'pairs.json.gz').read_bytes())
print('pairs',hashlib.sha256(data).hexdigest())
pairs=json.loads(data)
assert len(ref)==472 and set(stat)==set(time_out)==set(pairs)=={k for k,v in ref.items() if v['shift']=='?'}
assert len(pairs)==18 and sum(map(len,pairs.values()))==42378
assert all((R.parent/p).is_file() for p in json.loads((E/'packet-files.json').read_text()))

sys.path.insert(0,str(R/'repair/age'))
from decode import histories
import numpy as np
from itertools import groupby
keys=set()
data={}
for k,m,(x,r,a) in histories(R/'repair/age/run-01'):
    assert m in (15,30)
    assert k not in keys
    if k in data:
        old,arr=data.pop(k)
        assert old!=m
        new=(x,a[6],a[12])
        fine,coarse=(new,arr) if m==15 else (arr,new)
        for f,c in zip(fine,coarse):
            b=f[::2]
            n=max(len(b),len(c))
            assert np.array_equal(np.pad(b,(0,n-len(b))),np.pad(c,(0,n-len(c))))
        assert ref[k+'_15']['C_ms']==ref[k+'_30']['C_ms']
        keys.add(k)
    else:
        data[k]=(m,(x,a[6],a[12]))
    assert len(data)<=10
    if len(keys)%5==0:guard()
assert not data and len(keys)==236
print('236 pairs of same-key grids agree for x, A6, A12 on every even fine tick with zero extension. D agrees too.')
opened=lambda m:{k for k in keys if time_out.get(k+'_'+m,{}).get('result')=='opposite'}
assert opened('15')<opened('30')
print('Ambiguities among the quarter-hour cases',len(opened('15')),'among half-hour cases',len(opened('30')))
print('Only ambiguous at 30 minutes',sorted(opened('30')-opened('15')))
guard()
