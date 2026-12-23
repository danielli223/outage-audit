"""Exploratory 2025 segment diagnostic, outside the 2024 cohort. Argument: fresh private directory."""
from tools_light import *
import collections,datetime as dt,struct,shutil
import pyarrow as pa,pyarrow.parquet as pq,pyarrow.compute as pc
pa.set_cpu_count(1);pa.set_io_thread_count(1)
assert pa.cpu_count()==pa.io_thread_count()==1
os.umask(0o077)
out=Path(sys.argv[1])
if __name__=="__main__":out.mkdir(mode=0o700,exist_ok=False)
assert shutil.disk_usage(out).free>12*2**30
print('Exploratory 2025, segment comparison only',sys.version.split()[0],pa.__version__,flush=True)
raw=[
 ('https://dadosabertos.aneel.gov.br/dataset/ced06b4c-45a5-4cae-8a7e-f576ffc3b412/resource/6adda6b2-2e24-4637-8689-f48787847e8b/download/ocorrencias-emergenciais-rede-distribuicao-2025.parquet',398348769),
 ('https://dadosabertos.aneel.gov.br/dataset/ccb25653-f07b-4f28-84c2-62a89d1f5a56/resource/691de320-cb3d-471b-b9ec-8c1b86af8c83/download/interrupcoes-energia-eletrica-2025.parquet',424438257)]
cols=[
 ['NumCPFCNPJ','IdeConjUndConsumidoras','DthInicioOcorrenciaAberta','DthFimOcorrenciaAberta','DscNumInterrupcao','NumOcorrencia','CodIBGE'],
 ['NumCPFCNPJ','IdeConjuntoUnidadeConsumidora','DatInicioInterrupcao','DatFimInterrupcao','NumOrdemInterrupcao','NumUnidadeConsumidora','DscTipoInterrupcao']]
pairs=[(2,3,7,10),(5,10,2,6)]
spent=0
def fetch(src,lo,hi):
    global spent
    url,n=raw[src]
    spent+=hi-lo+1
    assert spent<30_000_000
    return download(url,lo,hi,n)
def build(src):
    # Sparse private file. Only the selected complete row groups are readable.
    guard(90<<20)
    url,n=raw[src]
    tail=fetch(src,n-262144,n-1)
    size=struct.unpack('<I',tail[-8:-4])[0]+8
    assert size<len(tail) and tail[-4:]==b'PAR1'
    p=out/('source-'+str(src))
    with p.open('xb') as f:
        f.write(b'PAR1');f.seek(n-size);f.write(tail[-size:])
    m=pq.read_metadata(p)
    for z in pairs:
        rg=m.row_group(z[src]);assert rg.num_rows<275000
        cc=[rg.column(i) for i in range(m.num_columns)]
        begin=[min(x for x in (v.dictionary_page_offset,v.data_page_offset) if x is not None) for v in cc]
        lo=min(begin);hi=max(s+v.total_compressed_size-1 for s,v in zip(begin,cc))
        assert hi-lo<10_000_000
        data=fetch(src,lo,hi)
        with p.open('r+b') as f:f.seek(lo);f.write(data)
        print('Segment',src,z[src],rg.num_rows,flush=True)
    return pq.ParquetFile(p,pre_buffer=False)
def clean(x):return x.strip() if isinstance(x,str) else ''
def summarize(files,z):
    a,b,first,last=z
    lo,hi=dt.datetime(2025,first,1),dt.datetime(2025,last,1)
    c=collections.Counter()
    bags=[collections.defaultdict(list),collections.defaultdict(list)]
    ids=set()
    for j,p in enumerate(files):
        guard(200<<20)
        st=p.metadata.row_group(z[j]).column(p.schema_arrow.get_field_index(cols[j][0])).statistics
        assert st.min==st.max and st.null_count==0
        ids.add(st.min)
        for batch in p.iter_batches(batch_size=16384,row_groups=[z[j]],columns=cols[j],use_threads=False):
            guard(70<<20)
            t=batch.column(cols[j][2]);mask=pc.and_(pc.greater_equal(t,lo),pc.less(t,hi))
            q=batch.filter(mask)
            for op,g,s,e,k,t1,t2 in zip(*(q.column(k).to_pylist() for k in cols[j])):
                assert op==st.min
                f=('occ_' if j==0 else 'int_')
                c[f+'rows']+=1
                k=clean(k)
                c[f+'missing_number']+=int(not k)
                if j==0:
                    t1=clean(t1);c['occ_missing_id']+=int(not t1)
                    c['occ_missing_geo']+=int(not t2 or t2<0)
                    c['occ_number_zero']+=int(k=='0')
                else:
                    c['int_nonpositive_weight']+=int(not t1 or t1<1)
                    c['int_number_zero']+=int(k=='0')
                if not g or g<1 or not k or k=='0' or not s or not e or e<=s or not t1 or (j==1 and t1<1):continue
                c[f+'usable']+=1
                bags[j][g].append((k,s,e,t1,t2))
    assert len(ids)==1
    c['occ_groups']=len(bags[0]);c['int_groups']=len(bags[1])
    c['shared_groups']=len(bags[0].keys()&bags[1].keys())
    for g in bags[0].keys()|bags[1].keys():
        guard(80<<20)
        occ,inter,reverse,byid=[collections.defaultdict(list) for i in range(4)]
        for k,s,e,x,m in bags[0].get(g,[]):
            occ[k].append((s,e,x,m));reverse[x].append(k);byid[x].append((s,e,k,m))
        for k,s,e,w,t in bags[1].get(g,[]):inter[k].append((s,e,w,t))
        c['distinct_occ_numbers']+=len(occ);c['orders']+=len(inter)
        c['distinct_occ_ids']+=len(reverse)
        c['occ_ids_multi_number']+=sum(len(set(x))>1 for x in reverse.values())
        c['occ_ids_multiple_rows']+=sum(len(x)>1 for x in reverse.values())
        c['occ_ids_multi_matched_order']+=sum(len(set(x)&inter.keys())>1 for x in reverse.values())
        for k,rows in inter.items():
            multi=len({r[1] for r in rows})>1
            c['multi_end_orders']+=multi
            c['multi_end_rows']+=multi*len(rows)
            q=occ.get(k,[])
            c['number_matched_orders']+=bool(q)
            c['matched_multi_end_orders']+=bool(q) and multi
            c['orders_several_occ_ids']+=len({r[2] for r in q})>1
            c['multi_end_several_occ_ids']+=multi and len({r[2] for r in q})>1
            alltimes=True
            for s,e,w,t in rows:
                c['number_matched_rows']+=bool(q)
                seen=[r for r in q if s<r[1] and e>r[0]]
                c['overlap_rows']+=bool(seen)
                c['overlap_multiple_occ_ids']+=len({r[2] for r in seen})>1
                c['overlap_open_before']+=any(r[0]<s for r in seen)
                c['overlap_open_after']+=any(r[0]>s for r in seen)
                c['equal_start_rows']+=any(r[0]==s for r in seen)
                c['equal_both_rows']+=any(r[0]==s and r[1]==e for r in seen)
                c['overlap_multiple_geo']+=len({r[3] for r in seen if r[3] and r[3]>0})>1
                alltimes &= bool(seen)
            c['multi_end_all_rows_overlap']+=multi and alltimes
    print('Exploratory paired segments',z,'months',first,'to',last-1,dict(c),guard(),flush=True)
    return ids.pop()
if __name__=='__main__':
    files=[build(i) for i in range(2)]
    print('Total network bytes',spent,flush=True)
    assert len({summarize(files,z) for z in pairs})==2
    print('Complete',guard())
