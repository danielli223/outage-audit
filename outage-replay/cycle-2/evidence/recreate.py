"""Optional raw-data replay in a fresh private working directory. No network requests."""
from pathlib import Path
import os,sys,csv,hashlib,json
from paired_checks import *
import pyarrow.parquet as pq
# usage: recreate.py input-directory new-private-directory
# Keep annual file labels 2024.parquet and 2025.parquet. Keep optional emergency file as emergency.parquet.
def execute():
    os.umask(0o077)
    dest.mkdir(mode=0o700,exist_ok=False)
    if (D/'emergency.parquet').exists():
        d=dest/'occurrences/seg-01';d.mkdir(parents=True)
        records=(rev/'repair-6/occurrences/link-01.txt').read_text().splitlines()
        for i,f in enumerate([D/'emergency.parquet',D/'2025.parquet']):
            for line in records:
                if not line.startswith('Range ') or ('ocorrencias-emergenciais' in line)!=(i==0):continue
                _,url,_,piece,etag,h=line.split()
                span,bytes_=piece.split('/');a,b=map(int,span.split('-'))
                assert f.stat().st_size==int(bytes_)
                with f.open('rb') as file:
                    file.seek(a)
                    assert hashlib.sha256(file.read(b-a+1)).hexdigest()==h
            os.symlink(f.resolve(),d/('whole-'+str(i)))
    # The source scripts verify each annual digest and restrict memory and execution.
    from extract import extract
    from all_fields import run
    extract(2024,D/'2024.parquet',dest/'transfer-r9-2024-01',None)
    run(D/'2025.parquet',dest/'transfer-r9-full-audit-01',trans/'source-01.json')
    # Recover the year-specific sorted keys for the recurrent-operator denominator.
    kept=set()
    with pq.ParquetFile(D/'2024.parquet',pre_buffer=False) as reader:
        for batch in reader.iter_batches(columns=[COLUMNS['g'],COLUMNS['agent']],batch_size=16384,use_threads=False):
            guard(85<<20)
            g=batch.column(COLUMNS['g']).fill_null(0).to_numpy()
            keep=(g>0)&(g%13==7)&(g%101!=23)
            names=pc.utf8_trim_whitespace(batch.column(COLUMNS['agent']).fill_null('').filter(pa.array(keep))).to_pylist()
            kept.update((i,n) for i,n in zip(g[keep].tolist(),names) if n)
    assert len(kept)==236
    agents=sorted(set(n for _,n in kept))
    keymap=[['K%04d'%j,'O%03d'%(agents.index(n)+1),i,n] for j,(i,n) in enumerate(sorted(kept),1)]
    d=dest/'study/private-01';d.mkdir(parents=True)
    (d/'keymap.json').write_text(json.dumps(keymap))
    print('Rebuilt protected projections.',guard())
if __name__=='__main__':execute()
