"""Count identical decoded rows among the selected records. No identifiers in output."""
from stream import *
import pyarrow.ipc as ipc
from contextlib import ExitStack

def run(src,dst,record):
    preflight()
    os.umask(0o077)
    with src.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    meta=json.loads(record.read_text())
    assert digest==meta['sha256']=='9dac58b9b3c1f5eb5633dd853dc0f203bd9a703bedd1f41c968889a1a7e6eea5'
    day0=(date(2025,1,1)-date(1970,1,1)).days*DAY
    dst.mkdir(mode=0o700,exist_ok=False)
    n=0
    keys=Counter()
    retained=selected=maxbatch=0
    partitions=64
    def pathname(i):return dst/f'p{i:02d}.ipc'
    with pq.ParquetFile(src,pre_buffer=False) as reader, ExitStack() as pool:
        schema=reader.schema_arrow
        assert len(schema)==len(set(schema.names)) and pa.cpu_count()==pa.io_thread_count()==1
        handles={}
        for b in reader.iter_batches(batch_size=16384,use_threads=False):
            guard(180<<20)
            assert b.nbytes<64*2**20
            maxbatch=max(maxbatch,b.nbytes)
            n+=len(b)
            g=b.column(COLUMNS['g']).fill_null(0).to_numpy()
            take=(g>0)&(g%13==7)&(g%101!=23)
            selected+=int(take.sum())
            if not take.any():continue
            a=b.filter(pa.array(take))
            s,e=[a.column(COLUMNS[k]).cast(pa.int64()).fill_null(-1).to_numpy() for k in ('s','e')]
            w=a.column(COLUMNS['w']).fill_null(0).to_numpy()
            known=pc.not_equal(pc.utf8_trim_whitespace(a.column(COLUMNS['agent']).fill_null('')),'').to_numpy(zero_copy_only=False)
            keep=known&(s>=day0)&(s<day0+365*DAY)&(e>s)&(w>0)
            if not keep.any():continue
            raw=a.filter(pa.array(keep))
            retained+=len(raw)
            # Equal rows have equal group and start, hence equal partitions.
            parts=(raw.column(COLUMNS['g']).to_numpy()//13+(s[keep]//DAY))%partitions
            indices=np.argsort(parts,kind='stable')
            buckets,loc=np.unique(parts[indices],return_index=True)
            for i,batchpos in zip(buckets,np.split(indices,loc[1:])):
                if i not in handles:
                    out=pool.enter_context(pathname(i).open('xb'))
                    handles[i]=pool.enter_context(ipc.new_stream(out,schema))
                keys[i]+=len(batchpos)
                handles[i].write_batch(raw.take(pa.array(batchpos)))
        assert (n,selected,retained)==(19424656,1518672,1486056)
    classes=Counter()
    maxpart=0
    for i in keys:
        guard(160<<20)
        assert pathname(i).stat().st_size<32*2**20 and keys[i]<100000
        with pathname(i).open('rb') as f:
            table=ipc.open_stream(f).read_all()
            assert table.num_rows==keys[i] and table.schema==schema
            maxpart=max(maxpart,table.nbytes)
            agg=table.group_by(schema.names,use_threads=False).aggregate([([], 'count_all')])
            counts=agg.column(len(schema)).to_pylist()
            assert sum(counts)==len(table)
            classes.update(counts)
            del table,agg
    assert sum(k*v for k,v in classes.items())==retained
    print(json.dumps(dict(source=digest,fields=len(schema),columns=schema.names,scanned=n,selected=selected,retained=retained,
                          distinct=sum(classes.values()),once=classes[1],twice=classes[2],
                          odd=sum(v for k,v in classes.items() if k%2),classes=dict(sorted(classes.items())),
                          maxbatch=maxbatch,maxpart=maxpart,limits=guard()),indent=2))
if __name__=='__main__':run(*(Path(x) for x in sys.argv[1:]))
