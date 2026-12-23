"""Matched cohort and timing sensitivity. All comparisons use integer products."""
import csv
from itertools import product
from pathlib import Path
from statistics import median

TIMES = ('base','m5','m30','m60','shift')
MS_HOUR=3_600_000
DECISIONS=('accept','reject','abstain')
def frac(a,b):
    return a/b if b else None


def label(lo,hi,T):
    if not T:return None
    if 10*hi<=T:return 'accept'
    if 10*lo>T:return 'reject'
    return 'abstain'


def policies(r):
    out={'paired':label(r['P']['8'],r['P']['8'],r['T'])}
    for name,curve in r['bounds'].items():
        L,U,B=curve['8']
        out[name]=label(L,U,r['T'])
        out[name+'_block']=label(B,U,r['T'])
    if r['age']:
        for name in ('basic','convex','tight'):
            out['age_'+name]=label(*r['age'][name],r['T'])
        A=r['age']['sums']['8']
        out['age_tail']=label(A,A,r['T'])
    # Each local masking check is an audit, requiring data unavailable to the flag receiver.
    sl,su,_=r['bounds']['stock']['8']
    fl,fu,_=r['bounds']['flag']['8']
    xl=r['local']['lower']['demand']
    xu=r['local']['upper']['demand']
    out['demand_only']=label(sl+xl,su-xu,r['T'])
    out['demand_removed']=label(fl-xl,fu+xu,r['T'])
    assert all(k in (None,'abstain',out['paired']) for k in out.values())
    return out


def truth(r):
    return label(r['E'],r['E'],r['C'])


def new(p):
    return p['stock']=='abstain' and p['flag'] in ('accept','reject')


def write(out,name,rows):
    if not rows:raise ValueError('empty output '+name)
    with (out/(name+'.csv')).open('x',encoding='utf-8',newline='') as f:
        table=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        table.writeheader()
        table.writerows(rows)


def timing(sets,out):
    errors=[];fidelity=[];gains=[];shifts=[]
    base,old=sets['base']
    denom=sum(r['C'] for r in base.values())
    continuous={k for k in base if base[k]['C']}
    for v in TIMES:
        records,ps=sets[v]
        assert base.keys()==records.keys()
        assert all((r['C'],r['E'])==(base[k]['C'],base[k]['E']) for k,r in records.items())
        eligible=[k for k,r in records.items() if r['T']]
        assert set(eligible)<=continuous
        mult=next(iter(records.values()))['minutes']*60000
        for k,r in records.items():
            T,P,C,E=r['T'],r['P']['8'],r['C'],r['E']
            share=frac(P*C-E*T,T*C)
            errors.append(dict(variant=v,key=k,operator=r['op'],rows=r['rows'],invisible=r['invisible'],
                invisible_unit_h=r['invisible_C']/MS_HOUR,invisible_excess_unit_h=r['invisible_E']/MS_HOUR,
                observed_unit_h=T*mult/MS_HOUR,observed_excess_unit_h=P*mult/MS_HOUR,
                continuous_unit_h=C/MS_HOUR,continuous_excess_unit_h=E/MS_HOUR,
                signed_unit_h=(T*mult-C)/MS_HOUR,abs_unit_h=abs(T*mult-C)/MS_HOUR,
                signed_excess_unit_h=(P*mult-E)/MS_HOUR,abs_excess_unit_h=abs(P*mult-E)/MS_HOUR,
                signed_share_pp=None if share is None else 100*share,
                abs_share_pp=None if share is None else 100*abs(share),sampled=ps[k]['paired'],
                continuous=truth(r),flag_new=int(new(ps[k])),stock_resolved=int(ps[k]['stock'] in DECISIONS[:2])))
        for name in sorted(next(iter(ps.values()))):
            decided=[k for k in eligible if ps[k][name]!='abstain']
            missed=continuous-set(eligible)
            fa=[k for k in decided if ps[k][name]=='accept' and truth(records[k])=='reject']
            fr=[k for k in decided if ps[k][name]=='reject' and truth(records[k])=='accept']
            def w(items):return sum(records[k]['C'] for k in items)
            fidelity.append(dict(variant=v,method=name,eligible=len(eligible),lost=len(missed),
                lost_unit_h=w(missed)/MS_HOUR,continuous_groups=len(continuous),covered=len(decided),
                abstained=len(eligible)-len(decided),false_accept=len(fa),false_reject=len(fr),
                false_accept_unit_h=w(fa)/MS_HOUR,false_reject_unit_h=w(fr)/MS_HOUR,
                continuous_fraction=frac(len(decided),len(continuous)),exposure_fraction=frac(w(decided),denom),
                errors_per_decision=frac(len(fa)+len(fr),len(decided)),
                continuous_error_fraction=frac(w(fa)+w(fr),w(decided)),
                exact_transfer='falsified' if fa or fr else ('no observed errors' if decided else None)))
        for group in ('new_flag','already_stock'):
            method='flag' if group=='new_flag' else 'stock'
            candidates=[k for k in eligible if (new(ps[k]) if method=='flag' else ps[k]['stock']!='abstain')]
            for direction in ('all','accept','reject'):
                take=[k for k in candidates if direction=='all' or ps[k][method]==direction]
                wrong=[k for k in take if ps[k][method]!=truth(records[k])]
                gains.append(dict(variant=v,group=group,direction=direction,eligible=len(eligible),selected=len(take),
                    right=len(take)-len(wrong),wrong=len(wrong),right_unit_h=(w(take)-w(wrong))/MS_HOUR,
                    wrong_unit_h=w(wrong)/MS_HOUR,wrong_fraction=frac(len(wrong),len(take)),
                    weighted_wrong_fraction=frac(w(wrong),w(take)),balance=frac(len(take)-2*len(wrong),len(eligible)),
                    exposure_balance=frac(w(take)-2*w(wrong),w(eligible)),all_exposure_balance=frac(w(take)-2*w(wrong),denom),
                    transfer=('no gains' if not take else 'rejected' if 2*len(wrong)>=len(take) else 'positive balance')
                    if direction=='all' and group=='new_flag' else None))
        def where(p):return 'undefined' if p['flag'] is None else ('gain' if new(p) else 'no_gain')
        for prev,now in product(('gain','no_gain','undefined'),repeat=2):
            ids=[k for k in records if where(old[k])==prev and where(ps[k])==now]
            shifts.append(dict(variant=v,original=prev,current=now,groups=len(ids),C=w(ids),
                               fraction_of_continuous=frac(w(ids),denom)))
    summary=[]
    for v in TIMES:
        take=[e for e in errors if e['variant']==v]
        defined=[e for e in take if e['signed_share_pp'] is not None]
        f=dict(variant=v,keys=len(take),defined=len(defined))
        for name in ('rows','invisible','invisible_unit_h','invisible_excess_unit_h',
                     'observed_unit_h','observed_excess_unit_h','continuous_unit_h','continuous_excess_unit_h',
                     'signed_unit_h','abs_unit_h','signed_excess_unit_h','abs_excess_unit_h'):
            f[name]=sum(row[name] for row in take)
        for name in ('signed_share_pp','abs_share_pp'):
            values=[e[name] for e in defined]
            f['mean_'+name]=frac(sum(values),len(values))
            f['median_'+name]=median(values) if values else None
            f['max_'+name]=max(values) if values else None
        a=frac(f['observed_excess_unit_h'],f['observed_unit_h'])
        b=frac(f['continuous_excess_unit_h'],f['continuous_unit_h'])
        f['aggregate_share_difference_pp']=100*(a-b) if a is not None and b is not None else None
        summary.append(f)
    for name,rows in [('time-errors',errors),('time-summary',summary),('continuous-fidelity',fidelity),
                      ('benefit-transfer',gains),('gain-membership',shifts)]:
        write(out,name,rows)


def compare(panel,out):
    out=Path(out)
    sets={}
    population=[];movement=[];change=[]
    for v,items in panel.items():
        if v=='pooled':continue # pooled targets have a different unit
        records={r['key']:r for r in items}
        assert len(records)==len(items)
        sets[v]=records,{k:policies(r) for k,r in records.items()}
    base,old=sets['base']
    b={k for k in base if base[k]['T']}
    whole=sum(base[k]['T'] for k in b)
    denom=sum(base[k]['C'] for k in base)
    for v,(recs,ps) in sets.items():
        a={k for k in recs if recs[k]['T']}
        assert recs.keys()<=base.keys()
        both=a&b
        for mode,subset in [('retained',both),('lost',b-a),('new',a-b),('neither',base.keys()-(a|b))]:
            population.append(dict(variant=v,cohort=mode,n=len(subset),operators=len({base[k]['op'] for k in subset}),
                original_T=sum(base[k]['T'] for k in subset),variant_T=sum(recs[k]['T'] for k in subset if k in recs),
                original_continuous_ms=sum(base[k]['C'] for k in subset),
                variant_continuous_ms=sum(recs[k]['C'] for k in subset if k in recs),
                original_excess_ms=sum(base[k]['E'] for k in subset),
                variant_excess_ms=sum(recs[k]['E'] for k in subset if k in recs)))
        common=set(next(iter(old.values()))) & set(next(iter(ps.values()))) if ps else set(next(iter(old.values())))
        weights={'keys':lambda k:1,'baseline_T':lambda k:base[k]['T'],'baseline_C':lambda k:base[k]['C'],
                 'current_T':lambda k:recs[k]['T']}
        for name in sorted(common):
            cells={(i,j):[] for i,j in product(DECISIONS,repeat=2)}
            for k in both:cells[old[k][name],ps[k][name]].append(k)
            for (i,j),keys in cells.items():
                movement.append(dict(variant=v,method=name,original=i,current=j,**{k:sum(fn(i) for i in keys)
                                                                                 for k,fn in weights.items()}))
            reference='stock_block' if name.endswith('_block') else 'stock'
            for wt,fn in weights.items():
                n=sum(fn(k) for k in both)
                def tally(src):
                    dec=sum(fn(k) for k in both if src[k][name]!='abstain')
                    ref=sum(fn(k) for k in both if src[k][reference]!='abstain')
                    plus=sum(fn(k) for k in both if src[k][reference]=='abstain' and src[k][name]!='abstain')
                    lost=sum(fn(k) for k in both if src[k][reference]!='abstain' and src[k][name]=='abstain')
                    assert plus-lost==dec-ref
                    return dec,plus,lost
                left,lg,ll=tally(old)
                right,rg,rl=tally(ps)
                full={'keys':len(b),'baseline_T':whole,'baseline_C':denom,'current_T':sum(fn(k) for k in a)}[wt]
                change.append(dict(variant=v,method=name,reference=reference,weight=wt,denominator=n,base_covered=left,now_covered=right,
                    old_gained=lg,old_lost=ll,gained=rg,lost=rl,old_net=frac(lg-ll,n),new_net=frac(rg-rl,n),
                    original_rate=frac(left,n),current_rate=frac(right,n),rate_change=frac(right-left,n),
                    whole_denominator=full,covered_contribution=frac(right,full),net_contribution=frac(rg-rl,full)))
    timing(sets,out)
    write(out,'eligibility',population)
    write(out,'paired-transitions',movement)
    write(out,'matched-rates',change)
