"""Extract six anonymous sampled histories for the exploratory witness checks.
Usage: nice -n 15 python3 -B project.py PATH_TO_PARQUET PATH_TO_PRIVATE_CODES
Private codes are produced by the original replay. No raw identifiers in output."""
import os,sys,resource,time,signal
start=time.monotonic()
assert __debug__ and os.getpriority(os.PRIO_PROCESS,0)>=15
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
def halt(*args):raise RuntimeError('Resource guard')
signal.signal(signal.SIGALRM,halt)
signal.alarm(150)
signal.signal(signal.SIGXCPU,halt)
resource.setrlimit(resource.RLIMIT_CPU,(40,41))
def guard():
    mem=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
    delay=max(0,time.process_time()/0.32-(time.monotonic()-start))
    if mem>=380*(1<<20) or time.process_time()>=40 or time.monotonic()-start+delay>=150:halt()
    time.sleep(delay)
    return time.process_time(),time.monotonic()-start,mem
import hashlib,datetime,json
from pathlib import Path
from collections import Counter,defaultdict
import pyarrow as pa,pyarrow.compute as pc,pyarrow.parquet as pq
pa.set_cpu_count(1);pa.set_io_thread_count(1)
import numpy as np
here=Path(__file__).resolve().parent.parent/'repair'
sys.path.insert(0,str(here/'age'))
from decode import histories
data=here/'age/run-01'
rows={('K0103',15),('K0048',15),('K0153',15)}
assert len(rows)==3
def extract():
    codes=json.loads(Path(sys.argv[2]).read_text())['keys']
    names={tuple(codes[key]):key for key,m in rows}
    assert len(names)==3
    src=Path(sys.argv[1])
    with src.open('rb')as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()=='efc99645fb2a7d55f5ce2f6f2b080c83282a95a412b1667a8b50d1ef32b09819'
    file=pq.ParquetFile(src,pre_buffer=False)
    cols=['IdeConjuntoUnidadeConsumidora','SigAgente','DatInicioInterrupcao','DatFimInterrupcao','NumUnidadeConsumidora']
    ix=[file.schema_arrow.get_field_index(f)for f in cols]
    assert min(ix)>=0
    rgs=[]
    for i in range(file.num_row_groups):
        stats=file.metadata.row_group(i).column(ix[0]).statistics
        if not stats or not stats.has_min_max or any(stats.min<=g<=stats.max for g,o in names):
            rgs.append(i)
    print('Projected row groups, bytes',len(rgs),sum(file.metadata.row_group(j).column(i).total_compressed_size for j in rgs for i in ix),flush=True)
    guard()
    origin=(datetime.date(2024,1,1)-datetime.date(1970,1,1)).days*86400000
    ds=defaultdict(list)
    for batch in file.iter_batches(batch_size=32768,row_groups=rgs,columns=cols,use_threads=False):
        g,o,s,e,w=[batch.column(f) for f in cols]
        keep=pc.is_in(g,value_set=pa.array(list({j for j,n in names})))
        if pc.any(keep).as_py():
            selected=[pc.filter(a,keep)for a in (g,o,s.cast(pa.int64()),e.cast(pa.int64()),w)]
            for g,o,s,e,w in zip(*(a.to_pylist()for a in selected)):
                if (g,o.strip()) in names and e>s and w>0:
                    ds[names[g,o.strip()]].append((s-origin,e-origin,w))
        assert sum(map(len,ds.values()))<50000
        guard()
    return ds

# Adapted from the archived exploratory source reader. No raw records,
# labels, source identifiers or actual timestamps in the saved evidence.
if __name__=='__main__':
    import csv,gzip
    ds=extract()
    ref={(v['key'],int(v['minutes'])):v for v in csv.DictReader(open(here/'age/refined.csv'))}
    only={k+'_'+str(m) for k in ds for m in (15,30)}
    assert len(only)==6
    records=[]
    for name,m,(x,r,a) in histories(data,only=only):
        step=m*60000
        v=ref[name,m]
        sample=Counter()
        for s,e,w in ds[name]:
            u,j=(s+step-1)//step,(e+step-1)//step
            if u<j:sample[u,j]+=w
        total=sum(w*(e-s) for (s,e),w in sample.items())
        P=sum(w*max(0,e-s-480//m) for (s,e),w in sample.items())
        assert total==int(v['T'])==int(x.sum()) and P==int(v['P'])
        print(name,m,'weighted sampled lengths',len(sample),'T, P',total,P)
        records.extend((name,m,s,e-s,w) for (s,e),w in sorted(sample.items()))
    with gzip.open('cases.csv.gz','xt') as f:
        w=csv.writer(f);w.writerow(['key','minutes','tick','length','weight']);w.writerows(records)
    print('Complete. CPU, wall, RSS',guard())
