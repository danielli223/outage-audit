"""Low-priority exploratory checks. No private or direct record identifiers in output."""
import os,resource,signal,sys,time,hashlib,urllib.request
from pathlib import Path
start=time.monotonic()
assert __debug__ and os.getpriority(os.PRIO_PROCESS,0)>=15
signal.alarm(297)
resource.setrlimit(resource.RLIMIT_CPU,(89,90))
for n in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[n]='1'
def guard(extra=0):
    peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
    assert peak+extra<640*2**20 and time.process_time()<88
    time.sleep(max(0,time.process_time()/.32-(time.monotonic()-start)))
    return dict(rss=peak,cpu=time.process_time(),wall=time.monotonic()-start)
def download(url,start,end,total):
    n=end-start+1
    assert 0<n<11*10**6
    guard(n*3)
    with urllib.request.urlopen(urllib.request.Request(url,headers={'Range':f'bytes={start}-{end}'}),timeout=30) as r:
        assert r.status==206 and r.headers['content-range']==f'bytes {start}-{end}/{total}'
        data=r.read(n+1)
        assert len(data)==n
        print('Range',url,r.headers['content-range'],r.headers['etag'],hashlib.sha256(data).hexdigest(),flush=True)
    return data
