"""Exploratory cross-file matched-clock restrictions on the two pre-existing segments."""
from paired_checks import *
import pyarrow.parquet as pq
import datetime as dt
from screen import _profile,_flow
cols=[
 ['NumCPFCNPJ','IdeConjUndConsumidoras','DthInicioOcorrenciaAberta','DthFimOcorrenciaAberta','DscNumInterrupcao','NumOcorrencia'],
 ['NumCPFCNPJ','IdeConjuntoUnidadeConsumidora','DatInicioInterrupcao','DatFimInterrupcao','NumOrdemInterrupcao','NumUnidadeConsumidora']]
def clean(x):return x.strip() if isinstance(x,str) else ''
def get(j,seg,mo,hi):
    pa.set_cpu_count(1);pa.set_io_thread_count(1)
    src=D/'occurrences/seg-01'/('source-'+str(j))
    if (D/'occurrences/seg-01'/('whole-'+str(j))).is_file():src=D/'occurrences/seg-01'/('whole-'+str(j))
    with pq.ParquetFile(src,pre_buffer=False) as p:
        for q in p.iter_batches(row_groups=[seg],columns=cols[j],batch_size=8192,use_threads=False):
            guard(75<<20)
            time=q.column(cols[j][2])
            valid=pc.and_(pc.greater_equal(time,dt.datetime(2025,mo,1)),pc.less(time,dt.datetime(2025,hi,1)))
            batch=q.filter(valid)
            vals=[batch.column(k).cast(pa.int64()).to_pylist() if i in (2,3) else batch.column(k).to_pylist() for i,k in enumerate(cols[j])]
            for op,g,s,e,k,v in zip(*vals):
                k=clean(k)
                if j==0:v=clean(v)
                if not g or g<1 or not k or k=='0' or s is None or e is None or e<=s or not v or (j and v<1):continue
                yield op,g,k,s-1735689600000,e-1735689600000,v
def report(first,end,weight,n):
    x=_profile(n,first,end,weight,0);r=x-_flow(n,first,weight)[:-1]
    return x,r
def bound(x,r):
    if not x.any():return 0,0
    g=Grid(x)
    return tuple(int(z.sum()) for z in g.endpoints(g.message(r,r),32)[:2])
def test(j,rows,out):
    fields=np.asarray(rows,dtype='i8')
    s,e,w,code=fields.T
    first=(s+899999)//900000;end=(e+899999)//900000
    v=first<end
    if not v.any():return 0
    f,stop,w,k=first[v],end[v],w[v],code[v];f=f-f.min();stop=stop-first[v].min()
    n=int(stop.max())
    x,r=report(f,stop,w,n);t=int(x.sum());p=int((np.maximum(0,stop-f-32)*w).sum())
    lower,upper=bound(x,r)
    l,u=splitting(f,stop,w,k)
    assert lower<=l<=p<=u<=upper<=t
    known=k>0
    assert l<=u
    mass=int(((stop-f)[known]*w[known]).sum())
    # Each matched order has a single corroborated interval in its group by construction.
    fixed=int((np.maximum(0,stop[known]-f[known]-32)*w[known]).sum())
    residual=bound(*report(f[~known],stop[~known],w[~known],n))
    assert (l,u)==tuple(z+fixed for z in residual)
    entry=dict(group=j,n=len(rows),matches=int((code>0).sum()),sampled=int(v.sum()),corroborated=int(known.sum()),orders=len(set(k[known])),T=t,P=p,matched_T=mass,L=lower,U=upper,base=decide(lower,upper,t),L_link=l,U_link=u,linked=decide(l,u,t))
    out.append(entry)
    return 1
def main():
    dest.mkdir(exist_ok=False)
    for i,(a,b,mo,hi) in enumerate([(2,3,7,10),(5,10,2,6)],1):
        opid=set();emergency=defaultdict(set);reverse=defaultdict(set)
        n=0
        for op,g,k,s,e,oid in get(0,a,mo,hi):
            opid.add(op);n+=1
            emergency[g,k].add((s,e,oid));reverse[g,oid].add(k)
        print('cohort',i,'emergency',n,'orders',len(emergency),'unique',sum(len(x)==1 for x in emergency.values()),guard(),flush=True)
        rows=defaultdict(list);codes={};total=0
        for op,g,k,s,e,w in get(1,b,mo,hi):
            opid.add(op);events=emergency.get((g,k),())
            hit=False
            if len(events)==1:
                t,z,oid=next(iter(events))
                hit=(t==s and z==e and len(reverse[g,oid])==1)
            tag=codes.setdefault((g,k),len(codes)+1) if hit else 0
            rows[g].append((s,e,w,tag));total+=1
        assert len(opid)==1
        print('cohort',i,'rows',total,'raw groups',len(rows),'exact matched orders',len(codes),guard(),flush=True)
        out=[]
        for j,(g,sub) in enumerate(sorted(rows.items()),1):
            if j%8==0:guard(65<<20)
            test(j,sub,out)
        assert len(out)>0
        save(out,f'cohort-{i}.csv')
        print(i,'positive groups',len(out),'joint decisions',Counter((v['base'],v['linked']) for v in out))
        for k in ['n','matches','T','matched_T','orders']:print(k,sum(v[k] for v in out))
        print('first change',next((v for v in out if v['linked']!=v['base']),None))
        print('summed widths',sum(v['U']-v['L'] for v in out),sum(v['U_link']-v['L_link'] for v in out),guard(),flush=True)
        del emergency,reverse,rows,codes
if __name__=='__main__':main()
