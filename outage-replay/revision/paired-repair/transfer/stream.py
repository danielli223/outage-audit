"""Annual transfer extraction. Hash before one pass in bounded batches.
Keep all keys and stream each selected time/weight triple to a private bucket.
"""
from extract import *
def annual(src,dst,record):
    preflight()
    os.umask(0o077)
    with src.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    receipt=json.loads(record.read_text())
    assert digest==receipt['sha256'] and digest=='9dac58b9b3c1f5eb5633dd853dc0f203bd9a703bedd1f41c968889a1a7e6eea5'
    dst.mkdir(mode=0o700,exist_ok=False)
    day0=(date(2025,1,1)-date(1970,1,1)).days*DAY
    cap=365*DAY
    keys={}
    touched=set()
    tally=Counter()
    monthcounts=Counter()
    counts=Counter()
    max_batch=0
    rawcols={k:COLUMNS[k] for k in ('g','agent','s','e','w')}
    with pq.ParquetFile(src,pre_buffer=False) as reader:
        assert pa.cpu_count()==pa.io_thread_count()==1
        assert reader.metadata.num_rows==receipt['rows'] and reader.metadata.num_row_groups==receipt['row_groups']
        for k,col in rawcols.items():
            dtype=reader.schema_arrow.field(col).type
            assert dtype==(pa.timestamp('ms') if k in ('s','e') else pa.string() if k=='agent' else pa.int64()), k
        for rg in range(reader.metadata.num_row_groups):
            for batch in reader.iter_batches(row_groups=[rg],columns=list(rawcols.values()),batch_size=32768,use_threads=False):
                guard(128<<20)
                max_batch=max(max_batch,batch.nbytes)
                assert len(batch)<=32768 and max_batch<64*2**20
                counts['scanned']+=len(batch)
                rawg=batch.column(rawcols['g']).fill_null(0).to_numpy()
                mask=(rawg>0)&(rawg%13==7)&(rawg%101!=23)
                counts['selected']+=int(mask.sum())
                if not mask.any():continue
                unit={k:batch.column(col).filter(pa.array(mask)) for k,col in rawcols.items()}
                agent=pc.utf8_trim_whitespace(unit['agent'].fill_null('')).dictionary_encode()
                names=agent.dictionary.to_pylist()
                g=unit['g'].to_numpy()
                assert int(g.max())<2**40 and len(names)<=32768
                tags=g*65536+agent.indices.to_numpy().astype('i8')
                order=np.argsort(tags,kind='stable')
                tags_,ix=np.unique(tags[order],return_index=True)
                s,e=[pc.subtract_checked(unit[k].cast(pa.int64()).fill_null(-1),day0).to_numpy() for k in ('s','e')]
                w=unit['w'].fill_null(0).to_numpy()
                times=np.column_stack([s,e,w]).astype('<i8',copy=False)
                for tag,idx in zip(tags_,np.split(order,ix[1:])):
                    name=names[tag%65536]
                    if not name:
                        counts['missing_agent']+=len(idx)
                        continue
                    local=keys.setdefault((int(tag//65536),name),len(keys))
                    tally[local]+=len(idx)
                    assert len(keys)<=1000 and tally[local]<=100000
                    if rg in (3,10):touched.add(local)
                    with (dst/('bucket-%04d'%local)).open('ab') as f:f.write(times[idx].tobytes())
    assert receipt['rows']==counts['scanned']
    assert counts['selected']==sum(tally.values())+counts['missing_agent']
    ops=sorted({v for k,v in keys})
    ledger={}
    for index,key in enumerate(sorted(keys),1):
        guard(100<<20)
        local=keys[key]
        private=dst/('bucket-%04d'%local)
        assert private.stat().st_size==24*tally[local]
        s,e,w=np.fromfile(private,dtype='<i8').reshape(-1,3).T
        counts['outside_or_missing_start']+=int(((s<0)|(s>=cap)).sum())
        counts['missing_end']+=int((e<0).sum())
        counts['nonpositive_length']+=int((s>=e).sum())
        counts['nonpositive_weight']+=int((w<=0).sum())
        good=(s>=0)&(s<cap)&(e>s)&(w>0)
        counts['valid']+=int(good.sum())
        counts['beyond']+=int((good&(e>cap)).sum())
        z=(s[good]+day0).astype('datetime64[ms]').astype('datetime64[M]').astype(np.int64)%12
        monthcounts.update({str(i+1):int(n) for i,n in enumerate(np.bincount(z,minlength=12))})
        label=f'K{index:04d}'
        np.savez(dst/(label+'.npz'),s=s[good],e=e[good],w=w[good])
        ledger[label]=dict(op=ops.index(key[1])+1,seen=local in touched,clean=bool(good.all()),valid=int(good.sum()))
    assert min(monthcounts.values())>0 and len(monthcounts)==12
    assert counts['outside_or_missing_start']==0
    with (dst/'ledger.json').open('x') as f:json.dump(ledger,f)
    print(json.dumps(dict(year=2025,source=digest,counts=counts,months=monthcounts,keys=len(keys),operators=len(ops),
                          touches_prior=len(touched),max_batch_bytes=max_batch,max_history=max(tally.values()),limits=guard()),indent=2))
if __name__=='__main__':annual(*(Path(x) for x in sys.argv[1:]))
