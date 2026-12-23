"""Stream a timestamp/weight projection and keep per-history censuses privately."""
import sys,os,hashlib,json,csv
from pathlib import Path
from datetime import date
from collections import defaultdict,Counter
here=Path(__file__).resolve().parent
S=here.parents[2]
sys.path.insert(0,str(S/'revision/repair/age'))
from limits import guard,preflight
import pyarrow as pa
pa.set_cpu_count(1)
pa.set_io_thread_count(1)
import pyarrow.parquet as pq
import pyarrow.compute as pc
import numpy as np
from panel import COLUMNS,DIGEST
from screen import indices
DAY=86400000

def anonymous_pairs(s,e,w,m,ref):
    step=m*60000
    x=indices(s,step,0)
    y=indices(e,step,0)
    sets=Counter()
    for i,j,t in zip(x.tolist(),y.tolist(),w.tolist()):
        if i<j:sets[i,j]+=t
    b=480//m
    T=sum((j-i)*v for (i,j),v in sets.items())
    P=sum(max(0,j-i-b)*v for (i,j),v in sets.items())
    assert (T,P)==(int(ref['T']),int(ref['P']))
    return [[i,j,w] for (i,j),w in sorted(sets.items())]

def extract(year,srcpath,dst,record):
    preflight()
    os.umask(0o077)
    day0=(date(year,1,1)-date(1970,1,1)).days*DAY
    span=(date(year+1,1,1)-date(year,1,1)).days*DAY
    expected=DIGEST.get((year,'study' if year==2024 else 'pilot'))
    if year==2025:expected=json.loads(record.read_text())['sha256']
    with srcpath.open('rb') as f:
        sha=hashlib.file_digest(f,'sha256').hexdigest()
    assert sha==expected
    dst.mkdir(mode=0o700,exist_ok=False)
    fields=['g','agent','s','e','w']+(['order'] if year==2024 else [])
    counts=Counter()
    samples=[]
    retained=0
    with pq.ParquetFile(srcpath,pre_buffer=False) as reader:
        assert pa.cpu_count()==pa.io_thread_count()==1
        meta=reader.metadata
        for key in fields:
            typ=reader.schema_arrow.field(COLUMNS[key]).type
            assert typ==(pa.timestamp('ms') if key in ('s','e') else pa.string() if key in ('agent','order') else pa.int64()),key
        names=[COLUMNS[t] for t in fields]
        for ri in range(meta.num_row_groups):
            for batch in reader.iter_batches(columns=names,row_groups=[ri],batch_size=32768,use_threads=False):
                guard(80<<20)
                assert len(batch)<=32768 and batch.nbytes<64*2**20
                counts['scanned']+=len(batch)
                g=batch.column(COLUMNS['g']).fill_null(0).to_numpy()
                keep=(g>0)&(g%13==7)&(g%101!=23)
                counts['selected']+=int(keep.sum())
                if not keep.any():continue
                cols={t:batch.column(COLUMNS[t]).filter(pa.array(keep)) for t in fields}
                cols['agent']=pc.utf8_trim_whitespace(cols['agent'].fill_null(''))
                if 'order' in fields:
                    cols['order']=pc.utf8_trim_whitespace(cols['order'].fill_null(''))
                for field in ('s','e'):
                    cols[field]=pc.subtract_checked(cols[field].cast(pa.int64()).fill_null(-1),day0)
                cols['w']=cols['w'].fill_null(0)
                cols['seen']=pa.array(np.full(len(cols['g']),year==2025 and ri in (3,10),dtype='?'))
                filtered=pa.record_batch(cols)
                missing=pc.equal(cols['agent'],'')
                counts['missing_agent']+=int(pc.sum(missing).as_py())
                q=filtered.filter(pc.invert(missing))
                samples.append(q)
                retained+=q.nbytes
                assert retained<100*2**20 and counts['selected']<=1500000
        assert counts['scanned']==meta.num_rows
    guard(2*retained+65*2**20)
    table=pa.Table.from_batches(samples).combine_chunks()
    del samples
    names=table['agent'].chunk(0).dictionary_encode()
    entities=names.dictionary.to_pylist()
    g=table['g'].to_numpy()
    assert max(g)<10**10 and len(entities)<1000
    tags=g*1000+names.indices.to_numpy().astype(np.int64)
    p=np.argsort(tags,kind='stable')
    codes,cuts=np.unique(tags[p],return_index=True)
    groups=sorted(zip(codes,np.split(p,cuts[1:])),key=lambda r:(r[0]//1000,entities[r[0]%1000]))
    assert len(groups)<1000
    table=table.drop_columns(['g','agent'])
    operators={v:i for i,v in enumerate(sorted(entities),1)}
    refs={(row['key'],int(row['m'])):row for row in csv.DictReader((S/'revision/repair-7/continuous.csv').open())
          if row['ages']=='both' and row['shift']=='?'}
    tp={(row['key'],int(row['minutes'])):row for row in csv.DictReader((S/'revision/repair/age/refined.csv').open())}
    assert len(refs)==18
    ledger={}
    triples={}
    months=Counter()
    for k,(id_,sel) in enumerate(groups,1):
        assert len(sel)<=100000
        guard(85*2**20)
        key='K%04d'%k
        sub=table.take(sel)
        operator=operators[entities[id_%1000]]
        s,e,w=[sub[z].to_numpy() for z in ('s','e','w')]
        counts['outside_or_missing_start']+=int(((s<0)|(s>=span)).sum())
        counts['missing_end']+=int((e<0).sum())
        counts['nonpositive_length']+=int((e<=s).sum())
        counts['nonpositive_weight']+=int((w<=0).sum())
        good=(s>=0)&(s<span)&(e>s)&(w>0)
        counts['valid']+=int(good.sum())
        counts['beyond']+=int(((e>span)&good).sum())
        seen=bool(sub['seen'].to_numpy(zero_copy_only=False).any())
        clean=bool(good.all())
        s,e,w=s[good],e[good],w[good]
        z=(s+day0).astype('datetime64[ms]').astype('datetime64[M]').astype(np.int64)%12
        months.update({str(i+1):int(n) for i,n in enumerate(np.bincount(z,minlength=12))})
        cols=dict(s=s,e=e,w=w)
        if year==2024:
            labels=sub['order'].chunk(0).dictionary_encode()
            order=labels.indices.to_numpy().astype(np.int64)+1
            null=pc.equal(sub['order'],'').to_numpy(zero_copy_only=False)
            order[null]=0
            cols['order']=order[good]
            for m in (15,30):
                if (key,m) in refs:
                    triples[key+'_'+str(m)]=anonymous_pairs(s,e,w,m,tp[key,m])
        np.savez(dst/(key+'.npz'),**cols)
        ledger[key]=dict(op=operator,seen=seen,clean=clean,valid=len(s))
    assert min(months.values())>0 and len(months)==12
    assert counts['outside_or_missing_start']==0
    if year==2024:
        assert len(triples)==18
        triples_file=dst/'pairs.json'
        with triples_file.open('x') as f:json.dump(triples,f,separators=(',',':'))
        counts['pair_triples']=sum(len(x) for x in triples.values())
    with (dst/'ledger.json').open('x') as f:json.dump(ledger,f)
    data=dict(year=year,source=sha,counts=dict(counts),months=months,keys=len(groups),operators=len(operators),
         touches_prior=sum(r['seen'] for r in ledger.values()),projected_bytes=retained,limits=guard())
    if triples:data['pair_sha256']=hashlib.sha256(triples_file.read_bytes()).hexdigest()
    print(json.dumps(data,indent=2))
if __name__=='__main__':
    extract(int(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),Path(sys.argv[4]) if len(sys.argv)>4 else None)
