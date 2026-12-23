"""Stronger/weaker linked restrictions, individual matched-order checks and annual corroboration."""
from linked import *
from windows import trailing
from scipy.ndimage import minimum_filter1d
def test_order(v,j,a,b,w,codes,view,out):
    a=(a+899999)//900000;b=(b+899999)//900000
    live=a<b
    a,b,w,codes=[z[live] for z in (a,b,w,codes)]
    zero=a.min();a=a-zero;b=b-zero
    n=int(b.max())
    x,r=report(a,b,w,n)
    t=int(x.sum())
    p=int((np.maximum(0,b-a-32)*w).sum())
    L,U=bound(x,r)
    basic=decide(L,U,t)
    fixed=defaultdict(int)
    for s,e,z,k in zip(a.tolist(),b.tolist(),w.tolist(),codes.tolist()):
        if k:fixed[s,e,k]+=z
    assert len({k for _,_,k in fixed})==len(fixed)
    case=dict(panel=v,group=j,view=view,n=len(a),T=t,P=p,orders=len(fixed),L=L,U=U,base=basic)
    triples=sorted(fixed.items())
    if triples:
        start,end,weights=np.asarray([(s,e,z) for (s,e,k),z in triples],dtype='i8').T
        for name,W in [('unit',np.ones_like(weights)),('all',weights)]:
            y,k=report(start,end,W,n)
            cert=int((np.maximum(0,end-start-32)*W).sum())
            l,u=bound(x-y,r-k)
            case[name+'_L']=l+cert;case[name+'_U']=u+cert;case[name]=decide(l+cert,u+cert,t)
            assert L<=l+cert<=p<=u+cert<=U
        assert case['unit_L']<=case['all_L'] and case['unit_U']>=case['all_U']
    else:
        for name in ('unit','all'):
            case[name+'_L']=L;case[name+'_U']=U;case[name]=basic
    case.update(attempts=0,single='-',weight='',length='',single_L='',single_U='')
    if basic=='?' and case['all']!='?':
        case['single']='?'
        # Try the chronologically first individual matched assignment that suffices.
        # Only endpoints with crossing windows need recomputation.
        lower=x-trailing(x-r,32)
        old=minimum_filter1d(r,32,mode='constant',cval=0,origin=15)
        for (s,e,k),z in triples:
            case['attempts']+=1
            fixed_e=z*max(0,e-s-32)
            l=L+fixed_e+int((np.maximum(0,lower[s+32:e]-z)-np.maximum(0,lower[s+32:e])).sum())
            # Removing the matched run reduces stock on [s,e) and recent starts on [s,s+32).
            # When shorter than 32, a subsequent interval can gain lower mass.
            if e<s+32:l+=int((np.maximum(0,lower[e:s+32]+z)-np.maximum(0,lower[e:s+32])).sum())
            cut=max(0,s-31)
            stop=min(n,e+32)
            rr=r[cut:stop].copy();rr[s+1-cut:e-cut]-=z
            new=minimum_filter1d(rr,32,mode='constant',cval=0,origin=15)
            u=U+fixed_e+int((new[s+1-cut:]-old[s+1:stop]).sum())
            assert L<=l<=p<=u<=U
            if decide(l,u,t)!='?':
                xx=x.copy();xx[s:e]-=z
                rr=r.copy();rr[s+1:e]-=z
                assert (l,u)==tuple(q+fixed_e for q in bound(xx,rr))
                case.update(single=decide(l,u,t),weight=z,length=e-s,single_L=l,single_U=u)
                break
    out.append(case)
def process():
    dest.mkdir(exist_ok=False)
    filtered={}
    for i,(a,b,mo,hi) in enumerate([(2,3,7,10),(5,10,2,6)],1):
        emergency=defaultdict(set);reverse=defaultdict(set)
        for op,g,k,s,e,oid in get(0,a,mo,hi):
            emergency[op,g,k].add((s,e,oid));reverse[op,g,oid].add(k)
        matches={}
        for (op,g,k),items in emergency.items():
            if len(items)!=1:continue
            s,e,oid=next(iter(items))
            if len(reverse[op,g,oid])!=1:continue
            matches[op,g,k,s,e]=len(matches)+1
            if g%13==7 and g%101!=23:filtered[op,g,k,s,e]=len(filtered)+1
        del emergency,reverse
        rows=defaultdict(list)
        for op,g,k,s,e,w in get(1,b,mo,hi):
            rows[g].append((s,e,w,matches.get((op,g,k,s,e),0)))
        out=[]
        for j,(g,sub) in enumerate(sorted(rows.items()),1):
            if j%10==0:guard(65<<20)
            test_order(i,j,*np.array(sub,dtype='i8').T,'raw',out)
        prev=list(csv.DictReader((Path(__file__).parent/f'linked-01/cohort-{i}.csv').open()))
        assert len(prev)==len(out)
        for old,r in zip(prev,out):
            for rec,orig in [('T','T'),('P','P'),('all_L','L_link'),('all_U','U_link')]:assert str(r[rec])==old[orig]
        save(out,f'cohort-{i}.csv')
        summary(i,out)
        del matches,rows
    # Group only candidate panel codes, preserving annual key mapping.
    wanted={k[1] for k in filtered}
    print('annual possible group codes',len(wanted),guard())
    keys=set();groups=defaultdict(list)
    for part in range(64):
        guard(120<<20)
        with (D/'transfer-r9-full-audit-01'/('p%02d.ipc'%part)).open('rb') as f:
            t=ipc.open_stream(f).read_all()
        g=t[COLUMNS['g']];ab=pc.utf8_trim_whitespace(t[COLUMNS['agent']])
        keys.update(zip(g.to_pylist(),ab.to_pylist()))
        raw=t.filter(pc.is_in(g,value_set=pa.array(sorted(wanted))))
        if not len(raw):continue
        x=raw.group_by(raw.column_names,use_threads=False).aggregate([([], 'count_all')])
        cols=[x['NumCPFCNPJ'],x[COLUMNS['g']],pc.utf8_trim_whitespace(x[COLUMNS['agent']]),pc.utf8_trim_whitespace(x[COLUMNS['order']].fill_null('')),x[COLUMNS['s']].cast(pa.int64()),x[COLUMNS['e']].cast(pa.int64()),x[COLUMNS['w']],x['count_all']]
        for op,g,abbr,k,s,e,w,c in zip(*[q.to_pylist() for q in cols]):
            s-=1735689600000;e-=1735689600000
            groups[g,abbr].append((s,e,w,c,filtered.get((op,g,k,s,e),0)))
        del t,raw,x
    assert len(keys)==239
    ref={(r['key'],r['view']):r for r in csv.DictReader((Path(__file__).parent/'tables-01/matched25.csv').open())}
    out=[]
    for j,key in enumerate(sorted(keys),1):
        if key not in groups:continue
        s,e,w,c,tag=np.array(groups[key],dtype='i8').T
        for name,m in [('original',c),('unique',np.ones_like(c))]:
            guard(65<<20)
            test_order(2025,j,s,e,w*m,tag,name,out)
            v=ref['K%04d'%j,name]
            assert all(str(out[-1][k])==v[f] for k,f in [('T','T'),('P','P'),('L','exact_L'),('U','exact_U')])
    save(out,'annual-links.csv')
    for name in ('original','unique'):summary(name,[r for r in out if r['view']==name])
def summary(descr,out):
    print('panel',descr,'reporting groups',len(out),'visible matches',sum(a['orders'] for a in out),'linked groups',sum(a['orders']>0 for a in out))
    print('base/unit/all/single',Counter((a['base'],a['unit'],a['all'],a['single']) for a in out))
    print('first unit',next((r for r in out if r['unit']!=r['base']),None))
    print('first single',next((r for r in out if r['single'] in ('A','R')),None))
    print('widths',*(sum(a[f+'U']-a[f+'L'] for a in out) for f in ('','unit_','all_')),guard(),flush=True)
if __name__=='__main__':process()
