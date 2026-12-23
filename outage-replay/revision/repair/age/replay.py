"""One exploratory, source-matched replay for both cadences. No private outputs."""
from limits import preflight, guard, here, study
from pathlib import Path
import sys,os,io,hashlib,json,gzip,csv,time,zipfile,struct
from collections import Counter
from datetime import date
import pyarrow as pa
pa.set_cpu_count(1)
pa.set_io_thread_count(1)
import pyarrow.parquet as pq
import pyarrow.compute as pc
import pandas as pd
import numpy as np
from panel import DIGEST, COLUMNS
from screen import _profile,indices,_flow,_age
from windows import Grid, witness
from equipment import equipment
from statistics_support import daily_fields,hist_fields,companion,price
from bounds import solve

COLUMNS={k:COLUMNS[k] for k in ('g','agent','s','e','w','order')}
COLUMNS.update(feeder='DscAlimentadorSubestacao',substation='DscSubestacaoDistribuicao')
DAY=86400000
def archive():
    records={}
    with gzip.open(study.parent/'results/run/records.jsonl.gz') as f:
        for line in f:
            if b'"variant":"base"' in line or b'"variant":"m30"' in line:
                row=json.loads(line)
                records[(row['key'],row['minutes'])]=row
    assert len(records)==472
    return records

def read(src):
    assert pa.cpu_count()==pa.io_thread_count()==1
    origin=(date(2024,1,1)-date(1970,1,1)).days*DAY
    with src.open('rb') as stream:
        digest=hashlib.file_digest(stream,'sha256').hexdigest()
        assert digest==DIGEST[2024,'study']
        print('verified',digest,guard(100<<20),flush=True)
        stream.seek(0)
        f=pq.ParquetFile(stream,pre_buffer=False)
        assert f.metadata.num_rows==9211251
        for k,s in COLUMNS.items():
            expect=pa.int64() if k in ('g','w') else pa.timestamp('ms') if k in ('s','e') else pa.string()
            assert f.schema_arrow.field(s).type==expect
        chunks=[]
        retained=selected=rows=valid=0
        for b in f.iter_batches(columns=list(COLUMNS.values()),batch_size=32768,use_threads=False):
            assert b.nbytes<(64<<20) and len(b)<=32768
            rows+=len(b)
            c={k:b.column(v) for k,v in COLUMNS.items()}
            g=c['g'].to_numpy()
            keep=(g>0)&(g%13==7)&(g%101!=23)
            selected+=int(keep.sum())
            c={k:v.filter(pa.array(keep)) for k,v in c.items()}
            c['agent']=pc.utf8_trim_whitespace(c['agent'])
            assert all(c[k].null_count==0 for k in ('g','agent','s','e','w','order'))
            assert not pc.any(pc.equal(c['agent'],'')).as_py()
            for k in ('s','e'):
                c[k]=pc.subtract_checked(c[k].cast(pa.int64()),origin)
            s,e,w=[c[k].to_numpy() for k in ('s','e','w')]
            assert np.all((s>=0)&(s<366*DAY)&(s<=e)&(w>=0))
            use=(e>s)&(w>0)
            part=pa.record_batch(c).filter(pa.array(use))
            valid+=len(part)
            retained+=part.nbytes
            assert retained<(100<<20) and valid<=1500000
            chunks.append(part)
            guard(96<<20)
    assert (rows,selected,valid)==(9211251,702957,689814)
    guard(2*retained+64*2**20)
    tab=pa.Table.from_batches(chunks).combine_chunks()
    del chunks
    code=tab['agent'].chunk(0).dictionary_encode()
    names=code.dictionary.to_pylist()
    ids=code.indices.to_numpy().astype(np.int64)
    group=tab['g'].to_numpy()
    assert max(group)<10**10 and len(names)==38
    joint=group*1000+ids
    p=np.argsort(joint,kind='stable')
    tags,idx=np.unique(joint[p],return_index=True)
    index=sorted(zip(tags,np.split(p,idx[1:])),key=lambda r:(r[0]//1000,names[r[0]%1000]))
    assert len(index)==236 and max(len(i) for _,i in index)<100000
    print('scan',rows,selected,valid,retained,guard(100<<20),flush=True)
    return tab.select(['s','e','w','order','feeder','substation']),[i for _,i in index]

def sample(df,k):
    # Keep anonymous endpoints, and make no use of source mortality labels.
    step=3600000//k
    s,e,w=[df[t].to_numpy() for t in ('s','e','w')]
    first=indices(s,step,0)
    stop=indices(e,step,0)
    visible=first<stop
    first,stop,w=first[visible],stop[visible],w[visible]
    J=366*24*k
    n=max(J,int(stop.max()))
    assert n<40000 and len(df)<100000 and int(w.max())*len(w)*n<2**62
    starts=_flow(n,first,w)
    ends=_flow(n,stop,w)
    x=(starts-ends).cumsum()
    assert x[-1]==0 and not starts[J+1:].any()
    x=x[:-1]
    r=x-starts[:-1]
    assert np.all(r[1:]==x[:-1]-ends[1:-1]) and r[0]==0
    a={h:_profile(n,first,stop,w,h*k) for h in (1,3,6,8,12,24,48)}
    return x,r,J,a

def evaluate(rec,x,r,J,a,k):
    g=Grid(x)
    m=g.m
    flag=(np.where(m==r,m,0),m-(m>r))
    P=int(a[8].sum())
    T=g.T
    assert (rec['n'],rec['J'],rec['T'],rec['P']['8'],rec['sampled_starts'])==(
        len(x),J,T,P,int((x-r).sum()))
    assert rec['M']==int((m[:J+1]>0).sum()) and rec['q']==int((m>r).sum())
    baseline,prices=_age(a,T,P,k,x,24*k)
    assert baseline==rec['age'] and prices==rec['age_costs']
    out=solve(x,{h:v for h,v in a.items() if h!=8},k,flag,(r,r),J)
    assert all(0<=lo<=P<=hi<=T for lo,hi in out.values())
    for field in ('flag','exact'):
        assert out[field]==tuple(rec['bounds'][field]['8'][:2])
    def inside(narrow,wide):
        l,u=narrow
        a,b=wide
        assert a<=l<=u<=b
    inside(out['block'],rec['age']['tight'])
    inside(out['lag4'],out['block'])
    inside(out['strip5'],out['lag4'])
    inside(out['joint_exact'],out['joint_flag'])
    for f in ('flag','exact'):
        inside(out['joint_'+f],out['inter_'+f])
    sizes=price(x,a,k)
    sizes['totals4']=(4*T.bit_length()+7)//8
    for name in ('daily','whole'):
        assert sizes[name+'_age6_dense']==prices['bands'][name]
        assert sizes[name+'_age8_dense']==prices['tail'][name]
    row=dict(key=rec['key'],minutes=60//k,T=T,P=P,continuous_reject=10*rec['E']>rec['C'],
             bounds=dict(tight=rec['age']['tight'],convex=rec['age']['convex'],**out),prices=sizes)
    return row,g,flag

def encode(x,r,a):
    # Header n, then six or more vectors, each sparse. No run identifiers.
    vec=[x-r,np.r_[np.int64(0),x[:-1]]-r]
    vec += [np.diff(v,prepend=0) for v in a]
    pieces=[struct.pack('<II',len(x),len(vec))]
    for v in vec:
        t=np.flatnonzero(v)
        assert len(x)<65536 and max(abs(v.min()),abs(v.max()))<2**30
        gaps=np.diff(t,prepend=0).astype('<u2')
        values=v[t].astype('<i4')
        pieces.append(struct.pack('<I',len(t)))
        for a in gaps,values:
            pieces.append(a.view('u1').reshape(-1,a.itemsize).T.tobytes())
    return b''.join(pieces)

def write_zip(path):
    return zipfile.ZipFile(path,mode='x',compression=zipfile.ZIP_DEFLATED,compresslevel=2)
def launch(src,dest):
    preflight()
    dest.mkdir(exist_ok=False)
    records=archive()
    tab,groups=read(src)
    totals=Counter()
    count=0
    # Each block is independently readable. Protect the core witness record.
    with (dest/'key.csv').open('x') as fk, gzip.open(dest/'daily.csv.gz','xt',compresslevel=2) as fd, \
        (dest/'screen.jsonl').open('x') as f, write_zip(dest/'witness.zip') as core:
        daily=csv.writer(fd)
        daily.writerow(daily_fields)
        hist=csv.writer(fk)
        hist.writerow(hist_fields)
        complete=True
        for left in range(0,236,20):
            with write_zip(dest/('series-%03d.zip'%(left+1))) as extra:
                for i,rows in enumerate(groups[left:left+20],left+1):
                    key='K%04d'%i
                    guard(130*2**20+512*len(rows))
                    frame=tab.take(rows).to_pandas(use_threads=False)
                    assert len(frame)==records[key,15]['rows']
                    totals.update(equipment(frame))
                    for k in (4,2):
                        rec=records[key,60//k]
                        x,r,J,a=sample(frame,k)
                        result,g,flag=evaluate(rec,x,r,J,a,k)
                        if k==4:
                            companion(key,g,r,J,flag,daily,hist)
                            L,U=result['bounds']['exact']
                            if 10*L<=g.T<10*U:
                                core.writestr(key,encode(x,r,[]))
                                count+=1
                        f.write(json.dumps(result,separators=(',',':'))+'\n')
                        if complete:
                            # Additional audit data only while this remains well within
                            # the output allowance. No exposed individual records.
                            extra.writestr(key+'_%d'%(60//k),encode(x,r,[a[h] for h in (1,3,6,12,24)]))
                        del x,r,a,g,flag
                        guard(120<<20)
                    del frame
                    if sum(p.stat().st_size for p in dest.iterdir())>16*2**20:
                        complete=False
                    assert extra.fp.tell()<7600000
            print('done',i,'bytes',sum(p.stat().st_size for p in dest.iterdir()),guard(),flush=True)
    assert count==52
    assert [totals[z] for z in ('keys','valid_rows','orders','repeat_extra','repeat_classes','multi_end')]==[236,689814,642502,1517,1484,17077]
    stats=dict(equipment=dict(totals),witness=count,series_complete=complete,rows=472,
               versions=dict(numpy=np.__version__,pyarrow=pa.__version__,pandas=pd.__version__),
               source_sha256=DIGEST[2024,'study'],projection=list(COLUMNS.values()),threads=1,
               batch=32768,pre_buffer=False,files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(dest.iterdir())})
    assert sum(p.stat().st_size for p in dest.iterdir())<20*2**20
    assert max(p.stat().st_size for p in dest.iterdir())<7900000
    stats.update(guard())
    with (dest/'manifest.json').open('x') as fh:
        json.dump(stats,fh,indent=2)
    print('complete',count,complete,guard(),flush=True)

if __name__=='__main__':
    launch(Path(sys.argv[1]),Path(sys.argv[2]))
