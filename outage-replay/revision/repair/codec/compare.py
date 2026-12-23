"""Exploratory analytical costs and one-wrong-symbol guard from anonymous summaries.
Usage: python3 -B compare.py DAILY.csv KEY.csv NEW_OUTPUT_DIRECTORY
"""
from collections import Counter
from math import comb
from pathlib import Path
from statistics import median
import csv
import gzip
import json
import sys

from examples import FIELDS, bits, octets, width, pace
from analytic import baseline, classify, interval, label, sha, totals


def csv_rows(path):
    with (gzip.open(path,'rt',newline='') if path.suffix=='.gz' else path.open(newline='')) as src:
        yield from csv.DictReader(src)


def save(path, rows):
    with path.open('x', newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(path.name,len(rows),'rows',sha(path))


def bill(M,q,V):
    assert 0<=q<=M and V>=0 and (q or V==0)
    index=width(M+1)+q*width(max(1,M))+V
    rank=bits(M,q,V)
    assert rank<=index
    return octets(M+V),octets(index),octets(rank)


def charge(daily, data):
    # Stream day summaries. Keep only small sums by anonymous key/field.
    sums={(k,f):[0]*6 for k in data for f in FIELDS}
    prev={}
    count=0
    for row in csv_rows(daily):
        k=row['key']
        day=int(row['day'])
        M=int(row['M'])
        assert prev.get(k,-1)<day<=366 and 0<M<=96
        assert day!=366 or M==1
        prev[k]=day
        q_exact=int(row['q'])
        for f in FIELDS:
            suffix='' if f in ('flag','exact') else '_'+f
            q=int(row['q'+suffix])
            V=0 if f=='flag' else int(row['V'+suffix])
            if f in ('reserved','dyadic','sqrt'):
                assert q==q_exact
            assert q<=q_exact and 0<=V<=q*width(data[k]['peak'])
            if f in ('flag','balanced','small'):
                assert V==0
            oldbitmap,oldindex,new=bill(M,q,V)
            a=sums[k,f]
            a[0]+=M
            a[1]+=q
            a[2]+=V
            a[3]+=oldbitmap
            a[4]+=oldindex
            a[5]+=new
        count+=1
        if count%1000==0:
            pace()
    print('Nonempty day batches',count)
    estimates={}
    for i,((k,f),(M,q,V,dmap,didx,dnew)) in enumerate(sums.items()):
        r=data[k]
        assert M==r['M']
        if f in ('flag','exact'):
            assert q==r['q']
        H=r['costs'][f]
        B,I,E=bill(M,q,V)
        assert (B,I,dmap,didx)==(H['whole']['bitmap'],H['whole']['index'],
                                  H['daily']['bitmap'],H['daily']['index']), (k,f)
        if f=='exact':
            broad,tight,values=interval(r)
            assert values[0]<=V<=values[1] and tight[0]<=E<=tight[1]
        estimates[k,f,'whole']=E
        estimates[k,f,'daily']=dnew
        if i%50==0:
            pace()
    print('Reconciled all bitmap and index bytes by history and field, both batch horizons',len(sums)*4)
    return estimates


def summarize_costs(data, estimates,out):
    rows=[]
    details=[]
    for horizon in ('whole','daily'):
        prices={f:[estimates[k,f,horizon] for k in data] for f in FIELDS}
        for f in FIELDS:
            old=[r['costs'][f][horizon] for r in data.values()]
            chosen=min(old[0],key=lambda l:sum(h[l] for h in old))
            costs=prices[f]
            exact=prices['exact']
            fixed=[h['fixed'] for h in old]
            prev=[h[chosen] for h in old]
            done=[k for k,r in data.items() if label(r,f)!='abstain']
            assert all(label(data[k],f)==label(data[k],'exact') for k in done)
            row=dict(batch=horizon,field=f,old_scheme=chosen,old_price=sum(prev),
                     fixed_price=sum(fixed),new_price=sum(costs),
                     median_new=median(costs),settled=len(done),
                     settled_T=sum(data[k]['T'] for k in done))
            for prefix,against in [('old',prev),('fixed',fixed),('new_exact',exact)]:
                row[prefix+'_cheaper']=sum(a<b for a,b in zip(costs,against,strict=True))
                row[prefix+'_tie']=sum(a==b for a,b in zip(costs,against,strict=True))
                row[prefix+'_dearer']=sum(a>b for a,b in zip(costs,against,strict=True))
            rows.append(row)
            for k,b in zip(data,costs,strict=True):
                details.append(dict(batch=horizon,key=k,field=f,enumerative_bytes=b,
                                    old_selected=data[k]['costs'][f][horizon][chosen]))
            print(horizon,f,'old',row['old_price'],'new',row['new_price'],'settled',len(done),
                  'vs new exact cheaper/equal/dearer',row['new_exact_cheaper'],row['new_exact_tie'],row['new_exact_dearer'])
    save(out/'price-summary.csv',rows)
    save(out/'price-detail.csv',details)


def hist_cost(r,row):
    # Ordered support among n possible lengths. Histograms cover positive lengths only.
    R,T,n=r['sampled_starts'],r['T'],r['n']
    counts=[int(row[x]) for x in ('lower','upper')]
    assert 0<R<=T and all(1<=s<=min(n,R) and s*(s-1)//2+R<=T for s in counts)
    dense=octets(2*n*width(T+1))
    positions=sum(bits(n,s,0) for s in counts)
    # Simple option charges positive multiplicities using upper limit T.
    sparse=octets(positions+sum(counts)*width(T))
    # Better option sends R once and ranks s-1 partial sums in 1..R-1.
    comp=octets(width(T+1)+positions+sum(width(comb(R-1,s-1)) for s in counts))
    return dict(dense=dense,marked=sparse,compositions=comp)


def sensitivity(path,data,out):
    reports=[]
    histograms=[]
    bins=Counter()
    seen=set()
    for row in csv_rows(path):
        k=row['key']
        assert k not in seen
        seen.add(k)
        r=data[k]
        histograms.append(dict(key=k,**hist_cost(r,row)))
        T=r['T']
        Ls,Us,_=r['bounds']['stock']['8']
        assert 0<=int(row['max_m0'])<=int(row['max_m'])<=r['peak']
        assert 0<=int(row['max_d'])<=int(row['max_m'])
        for f in ('flag','exact'):
            L,U,_=r['bounds'][f]['8']
            old=label(r,f)
            drop=int(row['drop_'+f])
            capacity=int(row['max_m0'] if f=='flag' else row['max_m'])
            assert 0<=drop<=min(32*capacity,L-Ls)
            guarded_L=L-drop
            rise=None
            if old=='accept' and 10*Us>T:
                assert f=='exact'
                rise=int(row['rise_exact'])
                assert 0<=rise<=min(32*int(row['max_d']),Us-U)
            # The stock upper endpoint suffices on all remaining histories.
            # On old abstentions and rejections, U already exceeds the cutoff.
            upper_for_test=U+rise if rise is not None else Us
            guarded=classify(guarded_L,upper_for_test,T)
            assert guarded=='abstain' or guarded==old
            bins[f,old,guarded]+=1
            reports.append(dict(key=k,field=f,T=T,original=old,guarded=guarded,
                                L=L,U=U,largest_loss=drop,worst_L=guarded_L,
                                largest_rise_if_needed=rise,upper_for_test=upper_for_test))
        pace()
    assert seen==set(data)
    assert sum(r['largest_rise_if_needed'] is not None for r in reports)==4
    print('Single decoded-symbol error transitions',sorted(bins.items()))
    summary=[]
    for f in ('flag','exact'):
        rows=[r for r in reports if r['field']==f]
        for what in ('original','guarded'):
            kept=[r for r in rows if r[what]!='abstain']
            rej=[r for r in kept if r[what]=='reject']
            z=dict(field=f,mode=what,accept=len(kept)-len(rej),reject=len(rej),
                   abstain=len(rows)-len(kept),settled=len(kept),settled_T=sum(r['T'] for r in kept),
                   reject_T=sum(r['T'] for r in rej),reject_operators=len({data[r['key']]['op'] for r in rej}))
            print(z)
            summary.append(z)
    print('Two histogram prices', {c:sum(r[c] for r in histograms) for c in ('dense','marked','compositions')})
    save(out/'guard-summary.csv',summary)
    save(out/'guard-detail.csv',reports)
    save(out/'histograms.csv',histograms)


def main(daily,keys,out):
    assert __debug__
    out.mkdir(exist_ok=False)
    print('Exploratory follow-up. All new byte totals calculated from statistics, sampled at 15 minutes.')
    assert daily.parent==keys.parent
    manifest=json.loads((daily.parent/'manifest.json').read_text())
    assert manifest['rows']==472 and manifest['witness']==52
    for p in (daily,keys):
        assert sha(p)==manifest['files'][p.name]
        print('Input',p.name,sha(p))
    data=baseline()
    totals(data)
    estimates=charge(daily,data)
    summarize_costs(data,estimates,out)
    sensitivity(keys,data,out)
    print('Checks passed')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
