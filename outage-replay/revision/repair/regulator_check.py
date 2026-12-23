"""Exploratory Table 2 check. Usage: python3 -B regulator_check.py PATH_TO_VERIFIED_2024_PARQUET.
Only uses public group, start month and raw motive. No study memberships are emitted."""
import time,resource,signal,sys,os
start=time.monotonic()
assert __debug__ and os.getpriority(os.PRIO_PROCESS,0)>=15
def stop(*args):raise RuntimeError("Bounded check stopped at time cap")
signal.signal(signal.SIGALRM,stop)
signal.alarm(45)
signal.signal(signal.SIGXCPU,stop)
resource.setrlimit(resource.RLIMIT_CPU,(12,13))
def pace():
    if time.process_time()>=12 or time.monotonic()-start>=45 or rss()>=256*(1<<20):
        raise RuntimeError('Stop on resource cap')
    time.sleep(max(0,time.process_time()/0.32-(time.monotonic()-start)))
def rss():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[name]='1'
import hashlib,json,datetime as dt
from pathlib import Path
import pyarrow as pa,pyarrow.parquet as pq,pyarrow.compute as pc
pa.set_cpu_count(1);pa.set_io_thread_count(1)
pace()
d=Path(__file__).resolve().parent
ref=json.loads((d/'public-counts.json').read_text())['days']
p=Path(sys.argv[1])
with p.open('rb') as f:
    assert hashlib.file_digest(f,'sha256').hexdigest()=='efc99645fb2a7d55f5ce2f6f2b080c83282a95a412b1667a8b50d1ef32b09819'
print('Exploratory cross-check',pa.__version__,'threads',pa.cpu_count(),pa.io_thread_count())
pace()
s,e=dt.datetime(2024,9,1),dt.datetime(2024,10,1)
group=12541 # AGERGS Table 2, outside study slice
assert group%13!=7
observed=[[0]*10 for _ in range(30)]
cols=['IdeConjuntoUnidadeConsumidora','DatInicioInterrupcao','IdeMotivoInterrupcao']
f=pq.ParquetFile(p,pre_buffer=False)
ix=[f.schema_arrow.get_field_index(n) for n in cols]
assert min(ix)>=0
rgs=[]
for j in range(f.num_row_groups):
    a,b=[f.metadata.row_group(j).column(i).statistics for i in ix[:2]]
    if (not a or not a.has_min_max or a.min<=group<=a.max) and (not b or not b.has_min_max or b.min<e and b.max>=s):
        rgs.append(j)
sz=sum(f.metadata.row_group(j).column(i).total_compressed_size for j in rgs for i in ix)
print('Row groups, compressed bytes',len(rgs),sz,flush=True)
assert sz<=30_000_000
pace()
for r in f.iter_batches(batch_size=32768,row_groups=rgs,columns=cols,use_threads=False):
    g,t,m=(r.column(n) for n in cols)
    q=pc.and_(pc.equal(g,group),pc.and_(pc.greater_equal(t,s),pc.less(t,e)))
    for day,raw in zip(pc.filter(t,q).to_pylist(),pc.filter(m,q).to_pylist()):
        observed[day.day-1][raw if raw in range(9) else 9]+=1
    pace()
diff=[i+1 for i,(a,b) in enumerate(zip(ref,observed)) if a!=b]
print('Matching days',30-len(diff),'of 30. Mismatch day numbers',diff)
print('Monthly counts for codes 0 to 8 then other. Table',list(map(sum,zip(*ref))),'archive',list(map(sum,zip(*observed))))
print('Day 23 counts',observed[22])
print('Absolute count discrepancy over all cells',sum(abs(a-b)for x,y in zip(observed,ref)for a,b in zip(x,y)))
print('CPU / wall / RSS',time.process_time(),time.monotonic()-start,rss())
