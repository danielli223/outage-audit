"""Exploratory ANEEL historical occurrence archive footer check, no row disclosure."""
import hashlib,json,os,resource,signal,struct,sys,time,urllib.request
from pathlib import Path
assert __debug__ and os.getpriority(os.PRIO_PROCESS,0)>=15
start=time.monotonic()
signal.alarm(285)
resource.setrlimit(resource.RLIMIT_CPU,(15,16))
for n in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[n]='1'
import pyarrow as pa,pyarrow.parquet as pq
pa.set_cpu_count(1);pa.set_io_thread_count(1)
assert pa.cpu_count()==pa.io_thread_count()==1
def guard():
    peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
    assert peak<256*2**20 and time.process_time()<14
    time.sleep(max(0,time.process_time()/.32-(time.monotonic()-start)))
    return dict(rss=peak,cpu=time.process_time(),wall=time.monotonic()-start)
def collect(url,size=None):
    guard()
    headers={} if not size else {'Range':f'bytes={size-131072}-{size-1}'}
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=13) as res:
        raw=res.read(512001 if not size else 131073)
        assert len(raw)<=512000
        if size:
            assert len(raw)==131072 and res.status==206
            assert res.headers['content-range']==f'bytes {size-131072}-{size-1}/{size}'
        return raw,res.headers.get("etag")
url='https://dadosabertos.aneel.gov.br/api/3/action/package_show?id=ocorrencias-emergenciais-nas-redes-de-distribuicao'
cat=collect(url)[0]
print(json.dumps(dict(scope='Exploratory',catalogue=url,version=pa.__version__,sha256=hashlib.sha256(cat).hexdigest())),flush=True)
for r in sorted(json.loads(cat)['result']['resources'],key=lambda r:'2024' not in r['name']):
    if not r['url'].endswith('.parquet'):continue
    guard()
    try:
        raw,etag=collect(r['url'],r['size'])
        n=struct.unpack('<I',raw[-8:-4])[0]+8
        assert n<len(raw) and raw[-4:]==b'PAR1'
        foot=raw[-n:]
        meta=pq.read_metadata(pa.BufferReader(b'PAR1'+foot))
        out=dict(url=r['url'],bytes=r['size'],modified=r['last_modified'],etag=etag,footer_sha256=hashlib.sha256(foot).hexdigest(),footer_bytes=n,rows=meta.num_rows,groups=meta.num_row_groups,fields={})
        for i in range(meta.num_columns):
            field=meta.row_group(0).column(i).path_in_schema
            if not field.startswith(('Dat','Dth','Ano')):continue
            v=[meta.row_group(j).column(i).statistics for j in range(meta.num_row_groups)]
            if not all(x and x.has_min_max and x.has_null_count for x in v):continue
            assert sum(x.num_values+x.null_count for x in v)==meta.num_rows
            out['fields'][field]=dict(non_null=sum(x.num_values for x in v),null=sum(x.null_count for x in v),minimum=str(min(x.min for x in v)),maximum=str(max(x.max for x in v)))
        print(json.dumps(out),flush=True)
    except Exception as e:print(json.dumps(dict(url=r['url'],error=type(e).__name__,reason=str(e)[:100])),flush=True)
print(json.dumps(guard()),flush=True)
