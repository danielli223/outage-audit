"""Exact, bounded checks of the 84 single-age and 31 transfer pair elapsed abstentions."""
from six_witness import *
from shifted_six import problem,solve as fit_six
import gzip,json
sys.path.insert(0,str(root/'revision/paired-repair/exact'))
from verify import check
def timing(runs,J,m,D,long):
    # Integer seconds. Preserve [ceil(start),ceil(end)) exactly.
    a,b,w=runs
    u=m*60
    assert np.all((w>0)&(0<=a)&(a<=J)&(b>a))
    stretch=long & ((b-a)*u>=28800)
    s=np.maximum(0,np.where(stretch,(a-1)*u+1,a*u-1))
    e=np.where(stretch,b*u-1,(b-1)*u+1)
    assert np.all((s<J*u)&(e>s)&((s+u-1)//u==a)&((e+u-1)//u==b))
    ev=int(np.maximum(0,e-s-28800)@w)
    mass=int((e-s)@w);slack=D-mass
    assert slack>=0,(mass,D)
    # Realize all filler by copies of [1,u-1) plus at most one remainder.
    n,res=divmod(slack,u-2)
    assert 0<1+res<u and n>=0 and u<28800 and mass+n*(u-2)+res==D
    return ev,slack
def single(mode,dest,name,x,V,J,g,d,sign):
    q,R,U,due=problem(x,V,J,g,d)
    if sign==-1:
        return build(x,V,q,J,g,d,True)
    path=dest/(name+'.npz')
    if mode=='solve':
        a,y,z=fit_six(R,U,due,g,d)
        np.savez_compressed(path,a=a,y=y,z=z)
    with np.load(path,allow_pickle=False) as f:a,y,z=[f[v] for v in ('a','y','z')]
    assert all(arr.dtype==np.int64 and arr.shape==x.shape for arr in (a,y,z))
    assert (a>=0).all() and (a<=U).all() and (occupied(a,g)<=R).all()
    assert y.min()>=0 and y.max()<=1 and z.min()>=0 and z.max()<=d
    dual=sum(int(v)*int(t) for v,t in zip(y,due))-sum(int(v)*int(t) for v,t in zip(z,R))
    for j in np.flatnonzero(U):
        dual-=int(U[j])*max(0,sum(map(int,y[j:j+d]))-sum(map(int,z[j-g:j])))
    runs,L=build(x,V,q+a,J,g,d,False)
    assert L==dual==int(np.maximum(0,due-recent(a,d)).sum())
    return runs,L
def pair(mode,dest,name,x,V,W,J,g,d,sign):
    path=dest/(name+'.json.gz')
    if mode=='solve':
        import joint
        fixed,cap,mid=joint.peel(x,{6:V,12:W},g,J)
        I,E=joint.intervals(cap,mid,g,J)
        parts=[]
        for a,b in joint.components(I,E,g):
            assert b-a<=18000
            guard(135<<20)
            i,j=I[a:b],E[a:b]
            mat=joint.build(i,j,cap,mid,g,J)
            parts.append(joint.solve(i,j,cap,mid,g,J,mat,sign,d)); del mat
        sol=joint.combine(parts,cap,mid,g,J)
        assert 'opt' in sol,sol
        sol['total']=sol['opt']+sum((e-s-g-d)*c for s,e,c in fixed)
        with gzip.open(path,'xt') as f:json.dump(sol,f,separators=(',',':'))
    with gzip.open(path,'rt') as f:sol=json.load(f)
    runs,count=check(sol,x.tolist(),V.tolist(),W.tolist(),g,J,d,sign)
    return np.asarray(runs,dtype='i8').T,sol['total']
def main(mode,dest):
    assert mode in ('solve','check','survey')
    if mode=='solve':dest.mkdir(exist_ok=False)
    rows=[];counts=Counter();cases=Counter();base=Counter()
    for year in (24,25):
        for row in csv.DictReader((root/f'revision/paired-repair/transfer/run{year}-01/base.csv').open()):
            guard(70<<20)
            m=int(row['m']);key=row['key']
            assert int(row['C'])%1000==0
            D=int(row['C'])//1000;truth='A' if 10*int(row['E'])<=D*1000 else 'R'
            for arm in (['six','both'] if year==25 else ['six']):
                pred=row['trusted_'+arm]
                counts[year,m,arm,pred]+=1
                if pred!='?':
                    assert pred==truth
                    continue
                k=m//15;g=360//m;d=120//m;J=(366 if year==24 else 365)*1440//m
                with np.load(here/f'ticks-01/{year}/{key}.npz',allow_pickle=False) as f:s,e,w,_,c=f['data'].astype('i8')
                a=(s+k-1)//k;b=(e+k-1)//k
                runs=np.stack((a,b,w*c))[:,b>a]
                n=max(J,int(runs[1].max()))
                x=profile(runs,n);V=profile(runs,n,g);W=profile(runs,n,2*g)
                assert (int(x.sum()),int(profile(runs,n,g+d).sum()))==(int(row['T']),int(row['P']))
                low,lf=timing(runs,J,m,D,False);high,hf=timing(runs,J,m,D,True)
                assert low<=high
                name=f'{year}-{m}-{key}-{arm}'
                changed='none';opt='';bound='';status='opposite'
                if 10*low>D or 10*high<=D:
                    sign=1 if 10*low>D else -1
                    changed='min' if sign==1 else 'max'
                    if mode=='survey':
                        if arm=='six':
                            _,_,U,_=problem(x,V,J,g,d+sign)
                            j=np.flatnonzero(U)
                            print(name,changed,len(j),max(map(len,np.split(j,np.flatnonzero(np.diff(j)>=g)+1))))
                        else:
                            import joint
                            _,cap,mid=joint.peel(x,{6:V,12:W},g,J)
                            I,E=joint.intervals(cap,mid,g,J)
                            print(name,changed,len(I),max(b-a for a,b in joint.components(I,E,g)))
                        continue
                    new,opt=(single(mode,dest,name,x,V,J,g,d+sign,sign) if arm=='six' else pair(mode,dest,name,x,V,W,J,g,d+sign,sign))
                    assert np.array_equal(profile(new,n),x) and np.array_equal(profile(new,n,g),V)
                    if arm=='both':assert np.array_equal(profile(new,n,2*g),W)
                    assert int(profile(new,n,g+d+sign).sum())==opt
                    bound=int(opt)*m*60
                    v,fill=timing(new,J,m,D,sign==-1)
                    if sign==1:
                        assert bound<=v
                        if v<low:low,lf=v,fill
                        if 10*bound>D:status='R'
                    else:
                        assert v<=bound
                        if v>high:high,hf=v,fill
                        if 10*bound<=D:status='A'
                    if status=='opposite' and not (10*low<=D<10*high):status='unresolved'
                    print(name,changed,opt,bound,low,high,D,status,flush=True)
                else:base[year,m,arm]+=1
                assert status in ('opposite','unresolved',truth)
                assert status!='opposite' or 10*low<=D<10*high
                rows.append(dict(year=year,m=m,key=key,arm=arm,truth=truth,D_seconds=D,shift=changed,sampled_opt=opt,bound_seconds=bound,short=low,long=high,fill_short=lf,fill_long=hf,status=status))
                cases[year,m,arm,status]+=1
    if mode=='survey':return
    assert len(rows)==115
    target=dest/'elapsed.csv'
    if mode=='solve':
        with target.open('x') as f:
            writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
            writer.writeheader();writer.writerows(rows)
    assert list(csv.DictReader(target.open()))==[{k:str(v) for k,v in row.items()} for row in rows]
    for block in sorted(set(k[:3] for k in counts)):
        print(*block,'base',*[counts[block+(p,)] for p in ('A','R','?')],'same-pairing opposite',base[block],'added A,R,opposite,unresolved',*[cases[block+(p,)] for p in ('A','R','opposite','unresolved')])
    guard()
if __name__=='__main__':main(sys.argv[1],Path(sys.argv[2]))
