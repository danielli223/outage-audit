"""Bounded, single-threaded replay with anonymous per-key checkpoints.

Call with --mode pilot for implementation checks on entirely separate data.
For the 2024 study use the documented gate command in the run record. All
outputs are local. Source strings and identifiers stay in the private tree.
"""
import argparse
import collections
import datetime as dt
import gc
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import shutil
import sys
import time

THREADS = ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS',
           'MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS')
for var in THREADS:
    os.environ[var] = '1'
import numpy as np
import pyarrow as pa
pa.set_cpu_count(1)
pa.set_io_thread_count(1)
import pandas as pd
import scipy
from panel import load_panel
from treatments import prepare
from screen import analyze

HERE = Path(__file__).resolve().parent
HOME = Path.home() / 'Documents/Codex/syscon-2027-evidence-20261222'
DAY = 86_400_000
RATE = 0.32
# A reserve for other applications. This guard bounds the Python process,
# independently of Arrow, BLAS, and per-array arithmetic checks in the modules.
MAX_RSS = 1450 * 1024 ** 2
MAX_TICKS = 2_000_000
GRIDS = {'base':(15,0), 'm5':(5,0),'m30':(30,0),'m60':(60,0),
         'shift':(15,450000),'relaxed':(15,0),'pooled':(15,0)}


def rss():
    val = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return val if sys.platform == 'darwin' else val * 1024


def guard(ok, message):
    if not ok:
        raise RuntimeError(message)


def exact(obj):
    if isinstance(obj, (np.integer, np.bool_)):
        return obj.item()
    raise TypeError(type(obj))


def line(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(',',':'), default=exact)


def write(path, obj):
    with path.open('x') as f:
        f.write(line(obj)+'\n')


def sha(path):
    with path.open('rb') as fd:
        return hashlib.file_digest(fd, 'sha256').hexdigest()


class Limits:
    def __init__(self, wall):
        self.wall = wall
        self.start = time.monotonic()
        self.c0 = time.process_time()
        self.predicted_max = 0
        self.max_frame = 0
        self.tick_max = 0

    def status(self):
        return dict(cpu=round(time.process_time()-self.c0,4),
                    wall=round(time.monotonic()-self.start,4), peak_rss=rss(),
                    largest_group_frame=self.max_frame,
                    largest_projected_working_bytes=self.predicted_max,
                    max_ticks=self.tick_max)

    def pace(self):
        # Keep each process below a fraction of a core even on a fast host.
        now = time.monotonic()-self.start
        delay = max(0, (time.process_time()-self.c0)/RATE-now)
        guard(now+delay < self.wall, 'time limit: checkpoints preserved')
        guard(rss() < MAX_RSS, 'memory high water: checkpoints preserved')
        if delay > .01:
            time.sleep(delay)

    def before(self, frame, year, step, phase):
        ydays = (dt.date(year+1,1,1)-dt.date(year,1,1)).days
        end = max(ydays*DAY,int(frame.e.max()) if len(frame) else 0)
        nt = (end-phase+step*60000-1)//(step*60000)
        guard(0 < nt <= MAX_TICKS,'tick bound')
        size = int(frame.memory_usage(index=True,deep=False).sum())
        # Covers simultaneous numeric vectors plus data-dependent sort and
        # encoding temporaries. The private source string pool is already live.
        projected = nt*8*140 + 12*size
        guard(projected < 512*1024**2 and rss()+projected < MAX_RSS,
              'unsafe projected per-key allocation')
        self.tick_max=max(self.tick_max,nt)
        self.predicted_max=max(self.predicted_max,projected)
        self.max_frame=max(self.max_frame,size)
        self.pace()


def environment(year, mode, source):
    guard(pa.cpu_count()==1 and pa.io_thread_count()==1,'Arrow pool policy')
    guard(all(os.environ[k]=='1' for k in THREADS),'BLAS thread policy')
    guard(sys.flags.optimize==0,'invariant checking must be enabled')
    return dict(year=year, mode=mode, source=source.name, python=platform.python_version(),
                machine=platform.machine(), platform=platform.system(),numpy=np.__version__,
                pandas=pd.__version__,arrow=pa.__version__,scipy=scipy.__version__,
                threads={k:os.environ[k] for k in THREADS},arrow_cpu=pa.cpu_count(),
                arrow_io=pa.io_thread_count(), allowed_cpu_fraction=RATE,
                argv=[Path(sys.argv[0]).name,*sys.argv[1:]],
                code={f+'.py':sha(HERE/(f+'.py')) for f in ('batch','fields','packing','panel','treatments','screen','windows')},
                utc=dt.datetime.now(dt.timezone.utc).isoformat())


def anonymize(keys):
    ops = {op:f'O{i:03}' for i,op in enumerate(sorted({k[1] for k in keys}),1)}
    labels = {k:f'K{i:04}' for i,k in enumerate(sorted(keys),1)}
    return ops,labels


def one(frame,year,variant,limits):
    step,phase=GRIDS.get(variant,(15,0))
    limits.before(frame,year,step,phase)
    item=analyze(frame,year,step_minutes=step,phase_ms=phase,
                 full=variant=='base',relaxed=variant=='relaxed')
    guard(len(frame)==item['rows'], 'length disagreement')
    guard(0 <= item['P']['8'] <= item['T'] and 0 <= item['E'] <= item['C'],
          'exposure reconciliation')
    for field,hours in item['bounds'].items():
        for h,(lo,hi,block) in hours.items():
            guard(0<=block<=lo<=item['P'][h]<=hi<=item['T'], 'invalid bound')
    return item


def generate(panel, pre, year, limits, keys=None):
    """Reuse only physically identical subsets and previously observed functions."""
    ops,labels=anonymize(panel.groups)
    keys=sorted(panel.groups) if keys is None else sorted(keys)
    for i,k in enumerate(keys):
        frame=panel.groups[k]
        base=None
        seen={}
        for tag in ('base','m5','m30','m60','shift','relaxed',*pre.names):
            a=frame if tag in GRIDS else pre.apply(k,tag)
            # Every treatment only drops records, preserving the recorded order.
            # Reuse exact results for repeated subsets of this key only.
            reuse=None
            if tag not in GRIDS:
                seq=a.seq.to_numpy(dtype=np.int64,copy=False)
                if len(a)==len(frame):
                    guard(np.array_equal(seq,frame.seq.to_numpy()),'not the original cohort')
                    reuse='base'
                else:
                    ident=seq.tobytes()
                    reuse=seen.get(ident)
            if reuse=='base':
                out=base
            elif reuse is not None:
                out=cache[reuse]
            else:
                out=one(a,year,tag,limits)
                if tag=='base':
                    base=out
                    cache={}
                elif tag not in GRIDS:
                    seen[ident]=tag
                    cache[tag]=out
            step,phase=GRIDS.get(tag,(15,0))
            yield dict(out,key=labels[k],op=ops[k[1]],variant=tag,minutes=step,
                       phase_ms=phase,reused=reuse)
        del cache,base,seen
        if i%20==19:
            gc.collect()
    gc.collect()
    for op in sorted({k[1] for k in keys}):
        parts=[panel.groups[k] for k in keys if k[1]==op]
        # No duration clipping or linkage by order when pooling.
        size=sum(int(x.memory_usage(index=True,deep=False).sum()) for x in parts)
        guard(rss()+size*4<MAX_RSS,'operator pooling allocation')
        frame=pd.concat(parts,ignore_index=True,copy=False)
        value=one(frame,year,'pooled',limits)
        yield dict(value,key=ops[op],op=ops[op],variant='pooled',minutes=15,phase_ms=0,reused=None)
        del frame


def replay(panel,pre,year,dest,private,limits,keys=None):
    ops,labels=anonymize(panel.groups)
    write(private/'keymap.json',[[labels[k],ops[k[1]],int(k[0]),k[1]] for k in sorted(labels)])
    write(dest/'inputs.json',panel.audit)
    write(dest/'treatments.json',pre.audit)
    totals=collections.defaultdict(collections.Counter)
    n=0
    with (private/'progress.jsonl').open('x') as progress,(dest/'records.jsonl').open('x') as f:
        last_key=None
        for row in generate(panel,pre,year,limits,keys):
            if last_key!=row['key']:
                if last_key is not None:
                    f.flush()
                    progress.write(line(dict(completed=last_key,rows=n,**limits.status()))+'\n')
                    progress.flush()
                    if n//(6+len(pre.names))%25==0:
                        print('Completed',last_key,n,limits.status(),flush=True)
                last_key=row['key']
            tag=row['variant']
            ct=totals[tag]
            ct.update({k:int(row[k]) for k in ('rows','T','C','E','sampled_starts')})
            ct['P']+=int(row['P']['8'])
            ct['keys']+=1
            ct['eligible']+=int(row['T']>0)
            ct['evaluated']+=int(row['reused'] is None)
            n+=1
            f.write(line(row)+'\n')
        f.flush()
        progress.write(line(dict(completed=last_key,rows=n,**limits.status()))+'\n')
    check_panel(keys,panel,pre,totals,n)
    limits.pace()
    return dict(rows=n,aggregates=totals,performance=limits.status(),
                files={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in
                       (dest/'inputs.json',dest/'treatments.json',dest/'records.jsonl')})


def check_panel(keys,panel,pre,totals,n):
    all_keys=keys is None
    keys=list(panel.groups) if all_keys else keys
    nops=len({k[1] for k in keys})
    guard(n==len(keys)*(6+len(pre.names))+nops,'missing or extra rows')
    base=totals['base']
    for tag,ct in totals.items():
        guard(ct['keys']==(nops if tag=='pooled' else len(keys)),f'key count {tag}')
        if tag in GRIDS:
            same=['C','E','rows']
            if tag in ('relaxed','pooled'):
                same+=['T','P','sampled_starts']
            guard(all(ct[k]==base[k] for k in same),f'cohort mismatch {tag}')
    if all_keys:
        for key in ('rows','C','E','T','P'):
            guard(base[key]==panel.audit['totals'][key],f'primary vs source totals {key}')
            for tag in pre.names:
                guard(base[key]-totals[tag][key]==pre.audit['removed'][tag][key],
                      f'treatment reconciliation {tag} {key}')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',choices=['pilot','study'],required=True)
    parser.add_argument('--data',type=Path,default=HOME/'raw')
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--private',type=Path,required=True)
    parser.add_argument('--pilot-keys',type=int,default=0)
    parser.add_argument('--seconds',type=int,default=1800)
    opt=parser.parse_args()
    guard(opt.seconds>0 and opt.pilot_keys>=0,'invalid limit')
    guard(not opt.pilot_keys or opt.mode=='pilot','cannot truncate the study')
    year=2024 if opt.mode=='study' else 2023
    os.umask(0o077)
    if hasattr(os,'nice'):
        os.nice(15)
    guard(shutil.disk_usage(opt.data).free>12*1024**3, 'insufficient disk reserve')
    limits=Limits(opt.seconds)
    source=opt.data/f'interrupcoes-energia-eletrica-{year}.parquet'
    meta=environment(year,opt.mode,source)
    manifest=json.loads((HERE.parent/'sources/manifest.json').read_text())
    expected=next(it for it in manifest['files'] if it['filename']==source.name)
    guard(source.stat().st_size==expected['bytes'] and sha(source)==expected['sha256'],
          'unverified source')
    meta['source_sha256']=expected['sha256']
    dest,private=opt.out,opt.private
    dest.mkdir(parents=True,exist_ok=False)
    private.mkdir(parents=True,exist_ok=False)
    write(dest/'start.json',meta)
    print('Verified input',source.name,meta['source_sha256'],flush=True)
    panel=load_panel(source,year,opt.mode,private)
    print('Scanned',len(panel.groups),'keys',limits.status(),flush=True)
    limits.pace()
    pre=prepare(panel,year)
    print('Prepared',list(pre.names),limits.status(),flush=True)
    limits.pace()
    keys=sorted(panel.groups)[:opt.pilot_keys] if opt.pilot_keys else None
    summary=replay(panel,pre,year,dest,private,limits,keys)
    guard(meta['code']==environment(year,opt.mode,source)['code'],'code changed during run')
    write(dest/'complete.json',summary)
    print('Verified completion',summary['rows'],summary['performance'],flush=True)


if __name__=='__main__':
    main()
