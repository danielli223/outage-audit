"""One paced local process, hard stops and no parallel numerical workers."""
import os
import sys
import resource
import shutil
import time
from pathlib import Path

begin = time.monotonic()
cpu0 = time.process_time()
threads = ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS',
           'MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS')
for name in threads:
    os.environ[name] = '1'
here = Path(__file__).resolve().parent
study = here.parents[2] / 'study'
sys.path[:0] = [str(study), str(here.parent)]
assert sys.flags.optimize == 0

def guard(extra=0):
    cpu = time.process_time() - cpu0
    wall = time.monotonic() - begin
    mem = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform != 'darwin':
        mem *= 1024
    delay = max(0.,cpu/.32 - wall)
    if mem + extra >= 640 * 2**20 or cpu >= 89 or wall + delay >= 299:
        raise RuntimeError("Resource guard. Preserve existing output.")
    time.sleep(delay)
    return dict(cpu=round(cpu,4),wall=round(time.monotonic()-begin,4),peak_rss=mem)

def preflight():
    assert shutil.disk_usage(here).free > 12 * 2**30
    assert all(os.environ[name]=='1' for name in threads)
    assert os.getpriority(os.PRIO_PROCESS, 0)>=15
    resource.setrlimit(resource.RLIMIT_CPU,(90,90))
