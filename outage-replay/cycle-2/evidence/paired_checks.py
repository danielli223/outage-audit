"""Exploratory exact-order and cross-year checks. Run on protected study projections only."""
import sys,os,json,csv,math
from pathlib import Path
from collections import defaultdict,Counter,deque
root=Path(__file__).resolve().parents[2]
rev=root/'revision'
trans=rev/'paired-repair/transfer'
sys.path[:0]=[str(rev/'repair/age'),str(trans)]
from limits import guard,preflight
preflight()
import pyarrow as pa,pyarrow.compute as pc,pyarrow.ipc as ipc
pa.set_cpu_count(1);pa.set_io_thread_count(1)
import numpy as np
from receiver import grid,shifted
from windows import Grid,mixed_ticks,contributions
from panel import COLUMNS
D=Path(sys.argv[1])
dest=Path(sys.argv[2])
def read(path):return json.loads(path.read_text())
def save(rows,p):
    with (dest/p).open('x',newline='') as f:
        c=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        c.writeheader();c.writerows(rows)
def decide(l,u,t):
    return 'A' if 10*u<=t else 'R' if 10*l>t else '?'
def splitting(first,end,w,order,b=32):
    # Free assignment only within a reported stratum. Singleton rows give fixed contributions.
    a=order.argsort(kind='stable')
    q=order[a]
    repeat=np.r_[False,q[1:]==q[:-1]]|np.r_[q[1:]==q[:-1],False]
    fixed=a[~repeat]
    const=int((np.maximum(0,end[fixed]-first[fixed]-b)*w[fixed]).sum())
    events=defaultdict(list)
    for i in a[repeat]:
        k=int(order[i]);v=int(w[i])
        events[k]+=[(int(first[i]),v),(int(end[i]),-v)]
    low,high=const,const
    for ev in events.values():
        Q=[deque(),deque()]
        tot=[0,0]
        for t,d in sorted(ev):
            for j,p in enumerate(Q):
                if d>0:p.append((t,d));continue
                left=-d
                while left:
                    s,c=p.popleft() if j==0 else p.pop()
                    take=min(left,c)
                    tot[j]+=take*max(0,t-s-b)
                    left-=take
                    if c>take:(p.appendleft if j==0 else p.append)((s,c-take))
        assert not any(Q) and tot[0]<=tot[1]
        low+=tot[0];high+=tot[1]
    return low,high
def aggregate(s,e,w,order,year,split=False):
    x,r,J,z,a,q,vis=grid(s,e,w,year,15)
    _,first,end,weight=vis
    order=order[((s+899999)//900000)<((e+899999)//900000)]
    g=Grid(x);m=g.m
    t=int(x.sum());p=int(q.sum())
    assert t>0 and p==int((np.maximum(0,end-first-32)*weight).sum())
    force=np.arange(len(x))>J
    seq=[(np.where(force,m,0),m),(np.where(r==m,m,0),m-(m>r)),(r,r)]
    endpts=[g.endpoints(g.message(l,u),32) for l,u in seq]
    mixed=mixed_ticks(first,end,weight,order,x)
    parts=contributions(x,m,m-r,mixed,32,*endpts)
    b={name:tuple(int(v.sum()) for v in rec[:2]) for name,rec in zip(['stock','flag','exact'],endpts)}
    b.update(six=shifted(x,z,None,8,J,8),both=shifted(x,z,a,8,J,8))
    margin=abs(100*p-10*t)
    row=dict(rows=len(s),T=t,P=p,truth=decide(p,p,t),near=int(margin<=2*t),within1=int(margin<=t))
    if split:
        b['strat']=splitting(first,end,weight,order)
        assert b['exact'][0]<=b['strat'][0]<=p<=b['strat'][1]<=b['exact'][1]
    for k,(l,u) in b.items():
        assert 0<=l<=p<=u<=t
        row[k]=decide(l,u,t);row[k+'_L']=l;row[k+'_U']=u
    gain=int(row['flag']!='?' and row['stock']=='?')
    lower=parts['lower']['demand'];upper=parts['upper']['demand']
    demand=int(gain and decide(b['stock'][0]+lower,b['stock'][1]-upper,t)!='?')
    row.update(gain=gain,demand=demand,dLower=lower,dUpper=upper)
    return row
def annual25():
    # Reuse the documented exact 18-column comparison on each stored hash partition.
    epoch=1735689600000
    clean=defaultdict(list)
    totals=Counter()
    for part in range(64):
        guard(125<<20)
        with (D/'transfer-r9-full-audit-01'/('p%02d.ipc'%part)).open('rb') as f:
            table=ipc.open_stream(f).read_all()
        assert len(table)<32768 and len(table.column_names)==18
        full=table.group_by(table.column_names,use_threads=False).aggregate([([], 'count_all')])
        totals.update(full['count_all'].to_pylist())
        cats=[]
        for name in ['agent','order']:
            cats.append(pc.utf8_trim_whitespace(full[COLUMNS[name]].fill_null('')).combine_chunks())
        agent,order=cats
        a=agent.dictionary_encode()
        names=a.dictionary.to_pylist()
        g=full[COLUMNS['g']].to_numpy()
        vals=g*1000+a.indices.to_numpy().astype('i8')
        s,e=[full[COLUMNS[k]].cast(pa.int64()).to_numpy()-epoch for k in ['s','e']]
        w=full[COLUMNS['w']].to_numpy()
        c=full['count_all'].to_numpy()
        assert np.all((s>=0)&(e>s)&(w>0)&(s<365*86400000))
        assert np.all((g//13+(s+epoch)//86400000)%64==part)
        perm=vals.argsort(kind='stable')
        tags,pos=np.unique(vals[perm],return_index=True)
        for tag,j in zip(tags,np.split(perm,pos[1:])):
            # Bytes encode each order within its year and reporting group. No raw labels written.
            clean[(int(tag//1000),names[tag%1000])].append((np.stack([s[j],e[j],w[j],c[j]],axis=1),order.take(pa.array(j))))
        del table,full,order
    assert totals=={2:740836,4:1078,6:12}
    print('Exact row multiplicities',totals,'histories',len(clean),guard(),flush=True)
    return clean
def run():
    dest.mkdir(exist_ok=False)
    mapping=read(D/'study/private-01/keymap.json')
    operators=set(v[3] for v in mapping)
    assert len(operators)==38
    prior={y:{r['key']:r for r in csv.DictReader((trans/f'run{y}-01/base.csv').open()) if r['m']=='15'} for y in [24,25]}
    counts=[]
    for key,op,code,name in mapping:
        guard(80<<20)
        with np.load(D/'transfer-r9-2024-01'/(key+'.npz')) as v:
            row=aggregate(v['s'],v['e'],v['w'],v['order'],2024,split=True)
        ref=prior[24][key]
        for field in row.keys()&ref.keys():assert str(row[field])==ref[field],(key,field,row[field],ref[field])
        counts.append(dict(year=2024,view='original',key=key,op=ref['op'],recurrent='-',**row))
    assert len(counts)==236 and sum(r['demand'] for r in counts)==9
    save(counts,'original24.csv')
    print('order comparison',Counter((a['exact'],a['strat']) for a in counts),guard(),flush=True)
    full=annual25()
    names=sorted(set(k[1] for k in full))
    assert len(names)==38
    print('operators shared, 24 only, 25 only',len(operators.intersection(names)),len(operators-set(names)),len(set(names)-operators),flush=True)
    years=[]
    for i,((code,name),chunks) in enumerate(sorted(full.items()),1):
        guard(80<<20)
        key='K%04d'%i
        s,e,w,c=np.concatenate([m for m,a in chunks]).T
        order=pa.concat_arrays([a for m,a in chunks])
        ids=order.dictionary_encode().indices.to_numpy().astype('i8')+1
        ids[pc.equal(order,'').to_numpy(zero_copy_only=False)]=0
        ref=prior[25][key]
        assert int(ref['op'])==names.index(name)+1
        for v,m in [('original',c),('unique',np.ones_like(c))]:
            row=aggregate(s,e,w*m,ids,2025)
            row['rows']=int(m.sum())
            if v=='original':
                for field in row.keys()&ref.keys():assert str(row[field])==ref[field],(key,field,row[field],ref[field])
            years.append(dict(year=2025,view=v,key=key,op=ref['op'],recurrent=int(name in operators),**row))
    save(years,'matched25.csv')
    print('finished',len(years),guard(),flush=True)
if __name__=='__main__':run()
