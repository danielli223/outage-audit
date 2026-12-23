"""Exploratory retrospective leave-one-operator-out median error correction, not independent transfer."""
from fractions import Fraction
from statistics import median
from pathlib import Path
import csv,sys
from collections import Counter
root=Path(__file__).resolve().parents[2]
def read(table):return list(csv.DictReader(table.open()))
cut=Fraction(1,10)
out=[];sums=[]
for year in (24,25):
    here=root/f'revision/paired-repair/transfer/run{year}-01'
    for grid in ('15','30'):
        panel={v['key']:v for v in read(here/'base.csv') if v['m']==grid}
        assert len(panel)==(236 if year==24 else 239)
        operators={r['op'] for r in panel.values()};assert len(operators)==38
        for method in ['net_uniform','mid_flag','mid_exact']:
            pred=[v for v in read(here/'predictions.csv') if v['m']==grid and v['method']==method]
            field=pred[0]['field']
            score={v['key']:Fraction(v['score']) for v in pred}
            assert score.keys()==panel.keys()
            target={k:Fraction(int(r['P']),int(r['T'])) for k,r in panel.items()}
            err={k:score[k]-target[k] for k in panel}
            correction={op:median([err[k] for k,r in panel.items() if r['op']!=op]) for op in operators}
            for adjust in (False,True):
                records=[]
                for k,r in panel.items():
                    T=int(r['T']);op=r['op']
                    L,U=[Fraction(int(r[field+'_'+i]),T) for i in ('L','U')]
                    bias=correction[op] if adjust else 0
                    point=min(U,max(L,score[k]-bias)) if adjust else score[k]
                    certain=r[field]!='?'
                    vote=r[field] if certain else 'A' if point<=cut else 'R'
                    wrong=(vote=='A')!=(target[k]<=cut)
                    assert not (wrong and certain)
                    records.append(dict(year=year,grid=grid,method=method,adjust=int(adjust),key=k,op=op,bias=str(bias),score=str(point),certain=int(certain),vote=vote,error=int(wrong),T=T))
                records.sort(key=lambda r:(-r['certain'],-abs(Fraction(r['score'])-cut),r['key']))
                for j,r in enumerate(records,1):r['rank']=j
                out+=records
                for quota in [(9*len(records)+9)//10,len(records)]:
                    take=records[:quota]
                    tally=Counter(r['vote'] for r in take if r['error'])
                    support=sum(r['T'] for r in take)
                    if not adjust:
                        ref=next(v for v in read(here/'selective.csv') if v['m']==grid and v['method']==method and int(v['answered'])==quota and v['treatment']=='base')
                        assert (tally['A'],tally['R'],support)==tuple(map(int,(ref['sample_FA'],ref['sample_FR'],ref['answered_T'])))
                    rec=dict(year=year,grid=grid,method=method,adjusted=int(adjust),quota=quota,FA=tally['A'],FR=tally['R'],errors=sum(tally.values()),exposure=support)
                    print(*rec.values());sums.append(rec)
p=Path(sys.argv[1]);p.mkdir(exist_ok=False)
for name,rows in [('detail',out),('summary',sums)]:
    with (p/(name+'.csv')).open('x') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
