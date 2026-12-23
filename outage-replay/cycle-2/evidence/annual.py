"""Exploratory broader 2025 emergency linkage. One guarded process. No raw identifiers exported."""
from restricted import *
import tempfile,hashlib,contextlib
here=Path(__file__).resolve().parent
epoch=1735689600000
def sources(src):
    assert src.stat().st_size==398348769
    with src.open('rb') as f:
        for row in (rev/'repair-6/occurrences/link-01.txt').read_text().splitlines():
            if not row.startswith('Range ') or 'ocorrencias-emergenciais' not in row:continue
            _,url,_,span,etag,h=row.split()
            start,end=map(int,span.split('/')[0].split('-'))
            f.seek(start);assert hashlib.sha256(f.read(end-start+1)).hexdigest()==h
        f.seek(0);print('emergency SHA256',hashlib.file_digest(f,'sha256').hexdigest(),flush=True)
def partition(src,tmp):
    # Hash by group code so each join sees all eligible rows for that code.
    def split(tab,field,side,tag):
        g=tab[field].to_numpy()
        b=(g//13)%64
        order=b.argsort(kind='stable')
        ix,cut=np.unique(b[order],return_index=True)
        for k,j in zip(ix,np.split(order,cut[1:])):
            if not len(j):continue
            key=side,int(k)
            if key not in streams:
                x=stack.enter_context((tmp/(side+str(k))).open('xb'))
                streams[key]=stack.enter_context(ipc.new_stream(x,tab.schema))
            streams[key].write_table(tab.take(pa.array(j)))
    scanned=kept=0
    with contextlib.ExitStack() as stack:
        streams={}
        with pq.ParquetFile(src,pre_buffer=False) as p:
            assert p.num_row_groups==50
            for q in p.iter_batches(batch_size=16384,columns=cols[0],use_threads=False):
                guard(90<<20)
                scanned+=len(q)
                g=q.column(cols[0][1]).fill_null(0).to_numpy()
                mask=(g>0)&(g%13==7)&(g%101!=23)
                if not mask.any():continue
                t=pa.Table.from_batches([q.filter(pa.array(mask))]);kept+=len(t)
                split(t,cols[0][1],'e',0)
        print('raw, selected emergency rows',scanned,kept,guard(),flush=True)
        assert scanned==11580049
        keys=set()
        for part in range(64):
            guard(120<<20)
            with (D/'transfer-r9-full-audit-01'/('p%02d.ipc'%part)).open('rb') as f:
                t=ipc.open_stream(f).read_all()
            raw=t.group_by(t.column_names,use_threads=False).aggregate([([], 'count_all')])
            x=raw.select(cols[1]+[COLUMNS['agent'],'count_all'])
            keys.update(zip(x[COLUMNS['g']].to_pylist(),pc.utf8_trim_whitespace(x[COLUMNS['agent']]).to_pylist()))
            split(x,COLUMNS['g'],'i',1)
            del raw,t,x
    assert len(keys)==239
    return {k:j for j,k in enumerate(sorted(keys),1)}
def cross(rows):
    # Route A uses associated interruption number, B uses occurrence identifier.
    A={};B={};reverse=defaultdict(set)
    for op,g,key,s,e,oid in rows:
        for mapping,tag,other in [(A,key,oid),(B,oid,key)]:
            link=(op,g,tag);rec=(s,e,other)
            if mapping.setdefault(link,rec)!=rec:mapping[link]=None
        reverse[op,g,oid].add(key)
    return A,B,reverse
def tags(A,B,reverse,rows):
    positions=[{} for _ in range(3)];output=[[] for _ in positions]
    for op,g,key,s,e,w,c in rows:
        ia=A.get((op,g,key));ib=B.get((op,g,key))
        ma=ia is not None and ia[:2]==(s,e) and len(reverse[op,g,ia[2]])==1
        mb=ib is not None and ib[:2]==(s,e)
        ms=mb and A.get((op,g,ib[2]))==(s,e,key)
        for status,values,tbl in zip([ma,mb,ms],output,positions):
            values.append(tbl.setdefault((op,g,key),len(tbl)+1) if status else 0)
    return [np.asarray(v,dtype='i8') for v in output]
def arrays(tmp,k,side):
    p=tmp/(side+str(k))
    if not p.exists():return
    with p.open('rb') as f:
        for q in ipc.open_stream(f):
            if len(q)==0:continue
            vectors=[col.cast(pa.int64()).to_pylist() if i in (2,3) else col.to_pylist() for i,col in enumerate(q.columns)]
            for op,g,s,e,order,v,*rest in zip(*vectors):
                order=clean(order)
                if s is None or e is None or s>=e:
                    assert side=='e'
                    continue
                if side=='e':
                    oid=clean(v)
                    if not order or order=='0' or not oid or oid=='0':continue
                    yield op,g,order,s-epoch,e-epoch,oid
                else:
                    name,c=rest
                    yield op,g,order,s-epoch,e-epoch,v,c,clean(name)
def audit(records):
    for mode in ['number','occid','strict']:
        for view in ['original','unique']:
            points=[r for r in records if r['view']==view and r['panel']==mode]
            assert len(points)==239
            linked=[r for r in points if r['orders']]
            abstain=[r for r in points if r['base']=='?']
            print(mode,view,'matched orders, all histories, open histories',sum(r['orders'] for r in points),len(linked),sum(r['orders']>0 for r in abstain))
            print('patterns',Counter((r['base'],r['unit'],r['all']) for r in abstain))
            print('widths',*(sum(a[f+'U']-a[f+'L'] for a in points) for f in ('','unit_','all_')))
            print('first change',next((r for r in abstain if r['all']!='?'),None),flush=True)
def main():
    os.umask(0o077);dest.mkdir(exist_ok=False)
    src=Path(sys.argv[3]);sources(src)
    original={(r['key'],r['view']):r for r in csv.DictReader((here/'tables-01/matched25.csv').open())}
    records=[]
    with tempfile.TemporaryDirectory() as work:
        tmp=Path(work)
        keys=partition(src,tmp)
        for k in range(64):
            guard(130<<20)
            A,B,reverse=cross(arrays(tmp,k,'e'))
            groups=defaultdict(list)
            for op,g,key,s,e,w,c,name in arrays(tmp,k,'i'):
                groups[g,name].append((op,g,key,s,e,w,c))
            for desc,rows in groups.items():
                j=keys[desc]
                guard(65<<20)
                s,e,w,c=np.asarray([r[3:] for r in rows],dtype='i8').T
                for mode,tag in zip(['number','occid','strict'],tags(A,B,reverse,rows)):
                    for view,m in [('original',c),('unique',np.ones_like(c))]:
                        test_order(mode,j,s,e,w*m,tag,view,records)
                        v=original['K%04d'%j,view]
                        assert all(str(records[-1][a])==v[b] for a,b in [('T','T'),('P','P'),('L','exact_L'),('U','exact_U')])
            del A,B,reverse,groups
            if k%8==7:print('completed partitions',k+1,len(records),guard(),flush=True)
    records.sort(key=lambda v:(v['panel'],v['view'],v['group']))
    save(records,'annual.csv')
    audit(records);print(guard())
if __name__=='__main__':main()
