"""Summarize verified raw replay rows. A failed or partial run cannot enter."""
from pathlib import Path
import json,os,time
from collections import defaultdict
import argparse
import hashlib

for var in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS',
            'BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[var]='1'
from timing import compare
from cost_tables import cost_tables


def hash_file(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def read_panel(folder):
    metrics=json.loads((folder/'complete.json').read_text())
    for name,file in metrics['files'].items():
        if hash_file(folder/name)!=file['sha256']:raise ValueError('changed input '+name)
    index=defaultdict(list)
    with (folder/'records.jsonl').open() as raw:
        for line in raw:
            row=json.loads(line)
            index[row['variant']].append(row)
    assert sum(map(len,index.values()))==metrics['rows']
    assert set(index)==set(metrics['aggregates'])
    for tag,rows in index.items():
        ag=metrics['aggregates'][tag]
        assert len(rows)==len({r['key'] for r in rows})==ag['keys']
        assert all(ag[k]==sum(r[k] for r in rows) for k in ('rows','T','C','E'))
        assert ag['P']==sum(r['P']['8'] for r in rows)
    baseline=index['base']
    for op in sorted({r['op'] for r in baseline}):
        index['without_'+op]=[r for r in baseline if r['op']!=op]
    return dict(index)


def summarize(folder,out,partial=False):
    assert __debug__
    if hasattr(os,'nice'):os.nice(15)
    start=time.process_time()
    panel=read_panel(folder)
    out.mkdir(parents=True,exist_ok=False)
    compare(panel,out)
    cost_tables(panel,out)
    if not partial:
        from tables import emit
        emit(panel,out)
    source=Path(__file__).resolve().parent
    manifest=dict(partial_summaries=partial,source_run=hash_file(folder/'complete.json'),
                  files={p.relative_to(out).as_posix():hash_file(p) for p in sorted(out.rglob('*')) if p.is_file()},
                  code={p.name:hash_file(p) for p in sorted(source.glob('*.py'))},
                  cpu_seconds=round(time.process_time()-start,4))
    with (out/'checksums.json').open('x') as f:
        json.dump(manifest,f,ensure_ascii=False,indent=2)
    print('Summarized',len(panel['base']),'keys,',len(panel),'variants,',len(manifest['files']),
          'outputs. CPU seconds',manifest['cpu_seconds'],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--timing-cost-only',action='store_true')
    opt=parser.parse_args()
    summarize(opt.folder,opt.out,opt.timing_cost_only)
