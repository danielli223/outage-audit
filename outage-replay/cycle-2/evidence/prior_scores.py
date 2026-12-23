"""Exploratory checks on archived forecasts, the cohort boundary and age messages."""
from fractions import Fraction as F
from six_witness import root,here,guard,profile,build
from pathlib import Path
import numpy as np
import csv,sys
from collections import Counter,defaultdict
where=Path(__file__).resolve().parent
transfer=root/'revision/paired-repair/transfer'
def read(path):
    with path.open() as stream:return list(csv.DictReader(stream))
def save(out,name,rows):
    with (out/(name+'.csv')).open('x') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def load(year,key,m):
    with np.load(here/f'ticks-01/{year}/{key}.npz',allow_pickle=False) as z:
        a,b,w,_,copies=z['data'].astype('i8')
    s=m//15
    assert (w>0).all() and (copies>0).all()
    return np.asarray(((a+s-1)//s,(b+s-1)//s,w*copies))
def calendar(out):
    # Work in original coordinates. A late-December onset can have first tick J.
    data=[]
    for m in (15,30):
        day=1440//m
        ends=(1,day//4,day,365*day)
        for year,N in [(24,236),(25,239)]:
            offset=366*day if year==24 else 0
            by_end=defaultdict(Counter)
            panel=[r for r in read(transfer/f'run{year}-01/base.csv') if int(r['m'])==m]
            assert len(panel)==N
            for row in panel:
                a,b,w=load(year,row['key'],m)
                assert int((b-a)@w)==int(row['T'])
                assert int(np.maximum(b-a-day//3,0)@w)==int(row['P'])
                s=a-offset;e=b-offset
                for limit in ends:
                    t=by_end[limit]
                    right=np.minimum(e,limit)
                    ticks=[int(np.maximum(0,right-np.maximum(0,s+h))@w) for h in (0,day//3)]
                    t['stock']+=ticks[0];t['excess']+=ticks[1]
                    t['histories']+=int(ticks[0]>0)
                    t['continued']+=int(w[(s<0)&(e>0)].sum())
                guard(8<<20)
            for limit in ends:
                t=by_end[limit]
                data.append(dict(minutes=m,stop=limit,cohort=year,**t))
        for k in range(4):
            d=data[-8+k];v=data[-4+k]
            total=d['stock']+v['stock'];excess=d['excess']+v['excess']
            print('boundary',m,d['stop'],d['histories'],d['continued'],d['stock'],d['excess'],v['stock'],v['excess'],total,excess,10*v['excess']<=v['stock'],10*excess<=total)
    save(out,'boundary',data)
def losses(out):
    archive=read(where/'correction-01/detail.csv')
    result=[]
    for m in ('15','30'):
        panel={r['key']:r for r in read(transfer/'run25-01/base.csv') if r['m']==m}
        groups=sorted({r['op'] for r in panel.values()})
        assert len(panel)==239 and len(groups)==38
        for name,channel in [('net_uniform','stock'),('mid_flag','flag'),('mid_exact','exact')]:
            offsets={}
            current={}
            for r in archive:
                if (r['grid'],r['method'],r['adjust'])!=(m,name,'1'):continue
                if r['year']=='24':
                    b=F(r['bias'])
                    assert offsets.setdefault(r['op'],b)==b
                else:current[r['key']]=r
            points={r['key']:F(r['score']) for r in read(transfer/'run25-01/predictions.csv') if r['m']==m and r['method']==name}
            assert len(offsets)==38 and panel.keys()==current.keys()==points.keys()
            q=F(1,10)
            for label in ['none','same']+sorted(offsets,key=int):
                scores=[]
                for key,r in panel.items():
                    T=int(r['T']);score=points[key]
                    if label!='none':
                        bias=F(current[key]['bias']) if label=='same' else offsets[label]
                        lower,upper=[F(int(r[channel+'_'+a]),T) for a in ('L','U')]
                        score=max(lower,min(upper,score-bias))
                    cert=r[channel]!='?'
                    vote=(r[channel]=='A') if cert else (score<=q)
                    err=vote!=(10*int(r['P'])<=T)
                    assert not (cert and err)
                    if label=='same':assert F(current[key]['score'])==score and int(current[key]['error'])==int(err)
                    scores.append((not cert,-abs(score-q),key,r['op'],vote,err))
                scores.sort()
                reserved=[];retained=[]
                for g in groups:
                    sub=[r for r in scores if r[3]==g]
                    quota=(9*len(sub)+9)//10
                    reserved+=sub[:quota]
                    retained+=sub[:max(quota,sum(not r[0] for r in sub))]
                assert len(reserved)==229 and len(retained)==(230 if channel=='exact' else 229)
                for take,selection in [(scores[:216],'pooled'),(scores[:229],'pooled'),(reserved,'operator'),(scores,'pooled')]+([(retained,'floor'),(scores[:230],'pooled')] if channel=='exact' else []):
                    omitted=sum(not r[0] for r in scores)-sum(not r[0] for r in take)
                    assert selection=='operator' or omitted==0
                    fa=sum(int(r[-2] and r[-1]) for r in take)
                    fr=sum(int(not r[-2] and r[-1]) for r in take)
                    abstain=239-len(take)
                    result.append(dict(minutes=m,method=name,offset=label,quota=len(take),selection=selection,omitted_certs=omitted,FA=fa,FR=fr,defer=abstain,loss10_1=10*fa+fr+abstain,loss1_10=fa+10*fr+abstain))
                guard(5<<20)
            for quota in ([216,229,230,239] if channel=='exact' else [216,229,239]):
                for sample in ({229:['pooled','operator'],230:['pooled','floor']}.get(quota,['pooled'])):
                    group=[r for r in result if (r['minutes'],r['method'],r['quota'],r['selection'])==(m,name,quota,sample)]
                    assert len(group)==40
                    pairs=[(r['FA'],r['FR']) for r in group]
                    print('scores',m,name,quota,sample,pairs[:2],sorted(Counter(pairs[2:]).items()))
    save(out,'scores',result)
if __name__=='__main__':
    dest=Path(sys.argv[1]);dest.mkdir()
    calendar(dest);losses(dest)
