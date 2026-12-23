"""Exploratory check of integer scaling in the 2025 panel. Reader input is anonymous."""
from paired_checks import *
here=Path(__file__).resolve().parent
def readrows(p):return list(csv.DictReader(p.open()))
def check():
    raw={r['key']:r for r in readrows(here/'tables-01/matched25.csv') if r['view']=='original'}
    ref={(r['key'],r['m']):r for r in readrows(trans/'half25-01/base.csv')}
    records=[];count=Counter()
    for path in sorted((here/'ticks-01/25').glob('K*.npz')):
        guard(70<<20)
        s,e,w,o,c=np.load(path,allow_pickle=False)['data'].astype('i8')
        assert not np.any(c%2);s*=900000;e*=900000
        key=path.stem
        full=raw[key];half=ref[key,'15']
        row=aggregate(s,e,w*(c//2),o,2025)
        row['rows']=int(c.sum())//2
        for k in row.keys()&half.keys():assert str(row[k])==half[k],(key,k,row[k],half[k])
        for k in ['P','T','stock_U','stock_L','exact_L','exact_U','flag_L','dLower']:
            assert int(full[k])==2*int(row[k])
        for k in ['flag_U','dUpper']:
            count[k+'_not_scaled']+=int(full[k])!=2*int(row[k])
        for k in ['gain','demand','flag','exact','both','six']:
            count[k+'_changes']+=full[k]!=str(row[k])
        if full['demand']!=str(row['demand']):
            print('change',key,[(f,full[f],row[f]) for f in ['T','stock_U','flag_U','dUpper','flag','demand']])
        assert int(full['stock_U'])-int(full['flag_U'])==row['stock_U']-row['flag_U']
        assert int(full['dUpper'])==row['dUpper']
        records.append(dict(key=key,op=full['op'],recurrent=full['recurrent'],**row))
    assert len(records)==239
    print('totals',[(k,sum(r[k] for r in records)) for k in ['gain','demand','near']])
    print('demand operators',len(set(r['op'] for r in records if r['demand'])))
    print('counts',sorted(count.items()))
    for m in ['15','30']:
        changes=Counter((r['flag'],ref[r['key'],m]['flag']) for r in readrows(trans/'run25-01/base.csv') if r['m']==m)
        print(m,'minutes raw and half flags',sorted(changes.items()))
    dest.mkdir(exist_ok=False)
    save(records,'half.csv')
if __name__=='__main__':check()
