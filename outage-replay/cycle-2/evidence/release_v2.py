"""Reconcile the sampled rule, optimized age and withheld-cell comparisons."""
from six_witness import *
from collections import defaultdict
loc=Path(__file__).resolve().parent
def rows(p):return list(csv.DictReader(p.open()))
def save(where,name,data):
    with (where/(name+'.csv')).open('x') as f:
        w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n')
        w.writeheader();w.writerows(data)
def stratify(out):
    raw24=rows(here/'tables-01/original24.csv')
    raw25=rows(here/'tables-01/matched25.csv')
    arms={'2024':raw24,'original':[r for r in raw25 if r['view']=='original'],'unique':[r for r in raw25 if r['view']=='unique'],'half':rows(here/'half-01/half.csv')}
    increments={}
    for line in (loc/'six-exact-01.log').read_text().splitlines()[:-1]:
        y,m,k,*_,status=line.split()
        if m=='15':increments[y,'six',k]=status
    for line in (loc/'pair25-01.log').read_text().splitlines():
        k,m,*_,status=line.split()
        if m=='15':increments['25','both',k]=status
    table=[];repeat=[]
    baseline=rows(here/'strata.csv')
    for name,data in arms.items():
        y='24' if name=='2024' else '25'
        assert len(data)==(236 if y=='24' else 239)
        for r in data:
            T,P=int(r['T']),int(r['P'])
            assert ('A' if 10*P<=T else 'R')==r['truth']
            assert str(int(8*T<=100*P<=12*T))==r['near']
        for near in ('1','0'):
            for label in ('A','R'):
                subset=[r for r in data if (r['near'],r['truth'])==(near,label)]
                d=dict(panel=name,near=near,label=label,N=len(subset),operators=len(set(r['op'] for r in subset)),newflags=sum(int(r['gain']) for r in subset),demand=sum(int(r['demand']) for r in subset))
                for arm in ('six','both'):
                    for stage in ('simple','optimized'):
                        if stage=='optimized' and name in ('unique','half'):continue
                        issued=[]
                        for r in subset:
                            v=r[arm]
                            if stage=='optimized' and v=='?':
                                v=increments.get((y,arm,r['key']),v)
                            assert v in ('?',r['truth'])
                            if v!='?':issued.append(r['op'])
                        d[stage+'_'+arm]=len(issued)
                        d[stage+'_'+arm+'_ops']=len(set(issued))
                        d[stage+'_'+arm+'_max']=max(Counter(issued).values(),default=0)
                if name!='half':
                    num={'2024':'2024','original':'2025','unique':'unique25'}[name]
                    ref=next(r for r in baseline if (r['panel'],r['near'],r['label'],r['recurring'])==(num,near,label,'all'))
                    for arm in ('six','both'):
                        for field in ('','_max','_ops'):assert int(ref[arm+field])==d['simple_'+arm+field]
                table.append(d)
        if y=='25':
            for recurrent in ('1','0'):
                sub=[r for r in data if r['recurrent']==recurrent]
                assert len(sub)==(238 if recurrent=='1' else 1)
                ng=[r for r in sub if r['near']=='1']
                get=lambda g,c:sum(int(r[c]) for r in g)
                repeat.append(dict(panel=name,recurrent=recurrent,N=len(sub),ops=len(set(r['op'] for r in sub)),near=len(ng),flags=get(sub,'gain'),nearflags=get(ng,'gain'),demand=get(sub,'demand'),neardemand=get(ng,'demand'),newT=sub[0]['T'] if recurrent=='0' else '',newP=sub[0]['P'] if recurrent=='0' else ''))
    save(out,'margin',table);save(out,'recurrence',repeat)
def suppression(out):
    detail=[];summary=[]
    unique25=[v for v in rows(here/'tables-01/matched25.csv') if v['view']=='unique']
    for year in (24,25):
        for m in (15,30):
            base=[r for r in rows(root/f'revision/paired-repair/transfer/run{year}-01/base.csv') if int(r['m'])==m]
            for view in (['raw'] if year==24 else ['raw','unique']):
                tab=defaultdict(Counter)
                for i,r in enumerate(base):
                    if i%10==0:guard(32<<20)
                    with np.load(here/f'ticks-01/{year}/{r["key"]}.npz',allow_pickle=False) as f:s,e,w,o,c=f['data'].astype('i8')
                    k=m//15
                    raw=((s+k-1)//k,(e+k-1)//k,w*c if view=='raw' else w)
                    n=max((366 if year==24 else 365)*1440//m,int(raw[1].max()))
                    x=profile(raw,n);q=profile(raw,n,480//m);z=profile(raw,n,360//m);b=profile(raw,n,720//m)
                    assert ((z>=q)&(q>=b)).all()
                    T=int(x.sum());P=int(q.sum())
                    assert (q<=x).all() and T>0
                    if view=='raw':assert T==int(r['T']) and P==int(r['P'])
                    elif m==15:
                        chk=next(v for v in unique25 if v['key']==r['key'])
                        assert (T,P)==(int(chk['T']),int(chk['P']))
                    for limit in (1,5,10):
                        mask=(x>0)&(x<=limit)
                        lost=int(x[mask].sum());p=int(q[mask].sum())
                        L=P-p;U=L+lost
                        vote='A' if 10*U<=T else 'R' if 10*L>T else '?'
                        assert L<=P<=U
                        assert vote=='?' or vote==('A' if 10*P<=T else 'R')
                        d=dict(N=1,T=T,P=P,active=int((x>0).sum()),hidden=int(mask.sum()),hidden_active=int((mask&(q>0)).sum()),hidden_Z=int((mask&(z>0)).sum()),hidden_W=int((mask&(b>0)).sum()),hidden_T=lost,hidden_P=p,any=int(lost>0),A=int(vote=='A'),R=int(vote=='R'),open=int(vote=='?'),settled=int(vote!='?'),covered_T=T*int(vote!='?'))
                        tab[limit].update(d)
                        detail.append(dict(year=year,grid=m,view=view,key=r['key'],limit=limit,L=L,U=U,vote=vote,**d))
                for limit,sums in tab.items():summary.append(dict(year=year,grid=m,view=view,limit=limit,**sums))
    save(out,'suppression',summary);save(out,'suppression-detail',detail)
def run():
    path=Path(sys.argv[1]);path.mkdir(exist_ok=False)
    stratify(path);suppression(path)
    print('Checked both source panels, near and far labels, recurrence, optimized increments and suppression decisions.')
    guard()
if __name__=='__main__':run()
