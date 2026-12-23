"""Acquire only the official fixed 2025 file, with resumable capped ranges."""
import sys,os,hashlib,json,time
from pathlib import Path
from urllib.request import Request,urlopen
from datetime import datetime,timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'repair/age'))
from limits import guard,preflight
import pyarrow as pa
pa.set_cpu_count(1)
pa.set_io_thread_count(1)
import pyarrow.parquet as pq

url='https://dadosabertos.aneel.gov.br/dataset/ccb25653-f07b-4f28-84c2-62a89d1f5a56/resource/691de320-cb3d-471b-b9ec-8c1b86af8c83/download/interrupcoes-energia-eletrica-2025.parquet'
n=424438257
def main(raw):
    preflight()
    os.umask(0o077)
    old=raw/'catalog.json'
    if old.exists():
        links=json.loads(old.read_text())['result']['resources']
        assert sum(r['url']==url and int(r['size'])==n for r in links)==1
    file=raw/url.split('/')[-1]
    part=raw/'transfer-2025.part'
    meta=raw/'transfer-2025.metadata.json'
    offset=part.stat().st_size if part.exists() else 0
    tag=json.loads(meta.read_text()) if meta.exists() else {}
    if not file.exists():
        while offset<n:
            stop=min(offset+8*1024**2,n)
            query=Request(url,headers={'Range':f'bytes={offset}-{stop-1}','Accept-Encoding':'identity'})
            if tag:query.add_header('If-Match',tag['etag'])
            with urlopen(query,timeout=35) as res:
                assert res.geturl()==url and res.status==206 and res.headers['Content-Range']==f'bytes {offset}-{stop-1}/{n}'
                got={'etag':res.headers['etag'],'modified':res.headers['last-modified']}
                assert got['etag'] and (not tag or got==tag)
                if not tag:
                    tag=got
                    with meta.open('x') as f:json.dump(tag,f)
                b=res.read(stop-offset+1)
                assert len(b)==stop-offset
            with part.open('ab') as f:
                assert f.tell()==offset
                f.write(b)
            offset=stop
            guard(48<<20)
        file.hardlink_to(part)
    with file.open('rb') as f:
        assert file.stat().st_size==n
        fp=hashlib.file_digest(f,'sha256').hexdigest()
    with pq.ParquetFile(file,pre_buffer=False) as q:
        m=q.metadata
        t=q.schema_arrow.get_field_index('DatInicioInterrupcao')
        assert t>=0
        stats=[m.row_group(i).column(t).statistics for i in range(m.num_row_groups)]
        dt_min=min(s.min for s in stats)
        dt_max=max(s.max for s in stats)
        rec=dict(url=url,bytes=n,sha256=fp,utc=datetime.now(timezone.utc).isoformat(),
             rows=m.num_rows,row_groups=m.num_row_groups,min_start=dt_min.isoformat(),max_start=dt_max.isoformat(),
             null_starts=sum(s.null_count for s in stats),**tag)
    print(json.dumps(rec,indent=2),flush=True)
    assert dt_min.year==dt_max.year==2025 and dt_min.month==1 and dt_max.month==12
    print(guard(),file=sys.stderr)
if __name__=='__main__':main(Path(sys.argv[1]))
