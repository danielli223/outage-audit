"""Exploratory test of indistinguishability using paired-run exchanges.
Usage: nice -n 15 python3 -B swap.py PATH_TO_PARQUET PATH_TO_PRIVATE_CODES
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
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here/'age'))
from decode import histories
data=here/'age/run-01'
rows={(d['key'],d['minutes']):d for d in map(json.loads,(data/'screen.jsonl').read_text().splitlines()) if 10*d['bounds']['lag3'][0]<=d['T']<10*d['bounds']['lag3'][1]}
assert len(rows)==3
def extract():
    codes=json.loads(Path(sys.argv[2]).read_text())['keys']
    names={tuple(codes[key]):key for key,m in rows}
    assert len(names)==2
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

def observed(runs,n,k):
    tails={}
    for h in (0,1,3,6,8,12,24,48):
        d=np.zeros(n+1,dtype=np.int64)
        for (s,e),w in runs.items():
            if s+h*k<e:
                d[s+h*k]+=w
                d[e]-=w
        tails[h]=np.cumsum(d)[:-1]
    starts=np.zeros(n,dtype=np.int64)
    for (s,e),w in runs.items():starts[s]+=w
    return tails,tails[0]-starts

def exchange(source,k,tol):
    # Ordered starts and ends. A swap extends the older episode through
    # the later end. If all ticks of the extension fall in the same
    # reported band for both episodes, no reported band count changes.
    runs=source.copy()
    need=tol
    choices=sorted(source)
    edits=[]
    for z,(s,e) in enumerate(choices):
        if z%500==0:guard()
        for ix in range(z+1,len(choices)):
            t,u=choices[ix]
            if t>=e or t>=s+6*k or not runs[s,e]:break
            if s>=t or u<=e or not runs[t,u]:continue
            # The region where positive 8h excess changes must be inside
            # a common [6,12) band. Therefore t+6h <= e and u <= s+12h.
            if e<t+6*k or u>s+12*k:continue
            gain=min(u,t+8*k)-max(e,s+8*k)
            if gain<=0:continue
            w=min(runs[s,e],runs[t,u],(need+gain-1)//gain)
            runs[s,e]-=w;runs[t,u]-=w
            runs[s,u]+=w;runs[t,e]+=w
            edits.append((e-s,u-t,u-s,e-t,w))
            need-=w*gain
            if need<=0:return runs,edits
    return runs,edits
if __name__=='__main__':
    ds=extract()
    print('Source finished',guard())
    for key,m,(x,r,archive) in histories(data,only={f'{k}_{m}'for k,m in rows}):
        v=rows[key,m]
        step=m*60000
        k=60//m
        runs=Counter()
        for s,e,w in ds[key]:
            s,e=(s+step-1)//step,(e+step-1)//step
            if e>s:runs[s,e]+=w
        old,c=observed(runs,len(x),k)
        assert np.array_equal(r,c) and np.array_equal(x,old[0])
        assert all(np.array_equal(old[h],a)for h,a in archive.items())
        assert int(old[8].sum())==v['P'] and int(x.sum())==v['T']
        alt,edits=exchange(runs,k,v['T']//10+1-v['P'])
        assert min(alt.values())>=0 and all(0<=s<e<=len(x)for s,e in alt)
        new,c2=observed(alt,len(x),k)
        assert np.array_equal(c,c2)
        assert all(np.array_equal(old[h],new[h]) for h in (0,1,3,6,12,24,48))
        change=sum(w*(max(0,c-8*k)+max(0,d-8*k)-max(0,a-8*k)-max(0,b-8*k))for a,b,c,d,w in edits)
        assert change==int(new[8].sum())-v['P']
        print('Minutes, exposure, before, after, gain, crossed, exchanges',m,v['T'],v['P'],int(new[8].sum()),change,10*int(new[8].sum())>v['T'],len(edits))
        if change>0:print('Only sampled lengths before and after, multiplicity',edits)
        guard()
    print('Complete. CPU, wall, RSS',guard())
