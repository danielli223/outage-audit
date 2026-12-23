"""Check primary results and matched longitudinal tables from anonymized sampled records."""
from daily import *
here=Path(__file__).resolve().parent
def load(p):return list(csv.DictReader((here/p).open()))
def run_checks():
    original={(r['year'],r['key'],r['view']):r for p in ['tables-01/original24.csv','tables-01/matched25.csv'] for r in load(p)}
    prices={(r['key'],r['batch']):r for r in load('daily-01/charges.csv')}
    common={r['key']:r['recurrent'] for r in load('ticks-01/overlap.csv')}
    for year in (2024,2025):
        prior={r['key']:r for r in csv.DictReader((trans/f'run{year%100}-01/base.csv').open()) if r['m']=='15'}
        for p in sorted((here/f'ticks-01/{year%100}').glob('K*.npz')):
            guard(80<<20)
            with np.load(p,allow_pickle=False) as inp:
                s,e,w,order,c=inp['data'].astype('i8')
            key=p.stem
            s*=900000;e*=900000
            assert np.all((s<=e)&(s>=0)&(w>0)&(c>0))
            for name in (('original','unique') if year==2025 else ('original',)):
                v=original.pop((str(year),key,name))
                mult=c if name=='original' else np.ones_like(c)
                row=aggregate(s,e,w*mult,order,year,split=year==2024)
                row['rows']=int(mult.sum())
                assert set(v)==set(row)|{'year','key','view','op','recurrent'}
                assert v['op']==prior[key]['op'] and v['recurrent']==(common[key] if year==2025 else '-')
                for f in row:assert str(row[f])==v[f],(year,key,f,row[f],v[f])
                if name=='original':
                    for f in row.keys()&prior[key].keys():assert v[f]==prior[key][f]
            if year==2024:
                x,r,J,z,a,q,_=grid(s,e,w,year,15)
                price.r=r
                for mode in ('whole','day'):
                    actual=price(x,{6:z,8:q,12:a},mode=='day')
                    actual.update(T=int(x.sum()),P6=int(z.sum()),P8=int(q.sum()),P12=int(a.sum()))
                    target=prices.pop((key,mode))
                    assert set(target)==set(actual)|{'key','batch'}
                    assert all(int(target[k])==value for k,value in actual.items())
        print('Reproduced',year,len(prior),'histories including margin, flag, demanding windows, exact and age rules.',flush=True)
    assert not original and not prices
    print('All sampled endpoint, published order and price checks matched.',guard())
if __name__=='__main__':run_checks()
