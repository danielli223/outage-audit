"""Cross-check exposed references and independent ranking and summary arithmetic."""
from pathlib import Path
import sys,csv
from collections import Counter
from fractions import Fraction
S=Path(__file__).resolve().parents[3]
def rows(p):
    with p.open() as f:return list(csv.DictReader(f))
def verify(root,year):
    base={(r['key'],r['m']):r for r in rows(root/'base.csv')}
    assert all(len(k)==5 and k.startswith('K') and k[1:].isdigit() for k,m in base)
    forecasts={(r['key'],r['m'],r['method']):r for r in rows(root/'predictions.csv')}
    assert len(forecasts)==7*len(base)
    tests=rows(root/'selective.csv')
    for t in tests:
        rate=t['m']
        typ=t['method']
        members=[]
        for (id_,m),r in base.items():
            if m!=rate or t['treatment']=='exclude_prior' and r['touch']=='1':continue
            v=forecasts[id_,m,typ]
            f=v['field']
            l,u,den=map(int,(r[f+'_L'],r[f+'_U'],r['T']))
            if typ.startswith('mid_'):
                estimate=Fraction(l+u,2*den)
                assert estimate==Fraction(v['score'])
            else:estimate=Fraction(float(v['score']))
            pred=10*estimate>1
            cert=10*l>den or 10*u<=den
            if cert:assert pred==(10*l>den)
            members.append((not cert,-abs(10*estimate-1),id_,pred,r))
        q=int(t['answered'])
        assert len(members)==int(t['n']) and q in (len(members),(len(members)*9+9)//10)
        answers=sorted(members)[:q]
        assert sum(a[0] for a in answers)==int(t['guesses'])
        assert sum(int(a[-1]['T']) for a in answers)==int(t['answered_T'])
        for p,n,prefix in [('P','T','sample'),('E','C','continuous')]:
            assert sum(not y and int(r[p])*10>int(r[n]) for _,_,_,y,r in answers)==int(t[prefix+'_FA'])
            assert sum(y and int(r[p])*10<=int(r[n]) for _,_,_,y,r in answers)==int(t[prefix+'_FR'])
    print('recomputed selective ranking, errors and exposure',year,len(tests))
    if year==2024:
        prior=rows(S/'revision/repair-6/age-results.csv')
        count=0
        for p in prior:
            f=p['variant']
            if f not in ('six','both','six_lag','both_lag','six_rise','both_rise'):continue
            r=base[p['key'],p['m']]
            assert (p['L'],p['U'],p['label'])==(r[f+'_L'],r[f+'_U'],r[f])
            count+=1
        assert count==6*472
        trusted=rows(S/'revision/repair-7/continuous.csv')
        for p in trusted:
            r=base[p['key'],p['m']]
            assert p['intersection']==r['trusted_'+p['ages']]
            assert (p['C_ms'],p['E_ms'])==(r['C'],r['E'])
        old={(r['variant'],r['method'],r['answers']):r for r in rows(S/'revision/repair-6/models/run-01/point-summary.csv')}
        for t in tests:
            p=old[('base' if t['m']=='15' else 'm30'),t['method'],t['answered']]
            for i,j in [('sfa','sample_FA'),('sfr','sample_FR'),('cfa','continuous_FA'),('cfr','continuous_FR'),('answered_T','answered_T'),('guesses','guesses')]:
                assert p[i]==t[j]
        assert len(trusted)==944 and len(tests)==28
        print('reproduced 2024 stages',count,'trusted',len(trusted),'and all 28 original quota checks')
    print('verified',len(base),'baseline histories/grids')
if __name__=='__main__':verify(Path(sys.argv[1]),int(sys.argv[2]))
