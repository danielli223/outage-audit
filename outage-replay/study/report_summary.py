"""Policy comparisons. Sets contain paired histories, never independent ticks."""
from itertools import combinations, product
from statistics import median
from math import fsum

from report_core import (ONE, THREE, FIELDS, ADJ, CLASSES, OUTCOMES,
                         BINS, check, frac, hit, group, profile)


def mass(keys):
    return sum(k.T for k in keys)


def coverage(write,meta,keys,methods):
    n,T,ops = group(keys)
    prefix = dict(meta,N=n,operators=ops,T=T,unit_h=T*meta['minutes']/60)
    ref = {m:{k for k in keys if m in k.settled} for m in methods}
    for m in methods:
        data = dict(prefix,method=m)
        done = ref[m]
        for label in OUTCOMES:
            subset = [k for k in keys if k.labels[m]==label]
            count,t,o = group(subset)
            data.update({label:count,label+'_T':t,label+'_operators':o,
                         label+'_fraction':frac(count,n),label+'_weighted':frac(t,T)})
        check(data['accept']+data['reject']==len(done) and
              len(done)+data['abstain']==n and mass(done)+data['abstain_T']==T,'label totals')
        for label in CLASSES:
            bad = [k for k in done if k.labels[m]==label and k.truth!=label]
            check(not bad,'false sampled certificate')
            data['false_'+label] = len(bad)
            data['false_'+label+'_T'] = mass(bad)
        data.update(settled=len(done),settled_T=mass(done),C=frac(len(done),n),
                    C_weighted=frac(mass(done),T))
        baseline = 'stock_block' if m.endswith('_block') else 'stock'
        more,less = done-ref[baseline],ref[baseline]-done
        data.update(reference=baseline,gained=len(more),gained_T=mass(more),
                    lost=len(less),lost_T=mass(less),delta_pp=frac(100*(len(more)-len(less)),n),
                    delta_weighted_pp=frac(100*(mass(more)-mass(less)),T))
        for other in ('exact','paired'):
            extras = ref[other]-done
            reverse = done-ref[other]
            data.update({other+'_extra':len(extras),other+'_extra_T':mass(extras),
                         other+'_lost':len(reverse),other+'_lost_T':mass(reverse)})
        raw = [k.intervals[m][1]-k.intervals[m][0] for k in keys]
        data.update(profile([x/k.T for x,k in zip(raw,keys)],sum(raw),T,'width'))
        for name in ('W','extra','slack'):
            values = []
            if m in ADJ:
                f = m.removesuffix('_block')
                for k in keys:
                    L,U = k.intervals[f]
                    B = k.intervals[f+'_block'][0]
                    values.append({'W':k.W,'extra':U-L-k.W,'slack':L-B if m!=f else 0}[name])
                check(sum(values)>=0,'negative width component')
            data.update(profile([x/k.T for x,k in zip(values,keys)],sum(values),T if values else 0,name))
        if m in ADJ and n:
            check(data['width']==data['W']+data['extra']+data['slack'],'width decomposition')
        write('coverage',data)
        # Include each direction, the full paired class, and every distance bin.
        for direction in CLASSES:
            cls = [k for k in keys if k.truth==direction]
            centers = [10] if meta['p']==10 else [10,meta['p']]
            for center,band in product(centers,('all',*BINS)):
                cell = cls if band=='all' else [k for k in cls if (k.bin10 if center==10 else k.bin)==band]
                gains = more.intersection(cell)
                losses = less.intersection(cell)
                g,t,o = group(gains)
                cell_ops = len({k.op for k in cell})
                write('gains',dict(meta,method=m,reference=baseline,direction=direction,
                    band=band,distance_from=center,N=n,T=T,class_N=len(cls),class_T=mass(cls),
                    cell_N=len(cell),cell_T=mass(cell),cell_operators=cell_ops,
                    enough=len(cell)>=30 and cell_ops>=5,net_5pp=hit(g-len(losses),len(cell),5),gain=g,gain_T=t,gain_ops=o,
                    loss=len(losses),loss_T=mass(losses),full_fraction=frac(g,n),
                    full_weighted=frac(t,T),class_fraction=frac(g,len(cls)),
                    class_weighted=frac(t,mass(cls)),cell_fraction=frac(g,len(cell)),
                    cell_weighted=frac(t,mass(cell))))
    return ref


def estimates(write,meta,keys):
    n,T,ops = group(keys)
    for m in [*('mid_'+f for f in FIELDS),'net_young','net_old','exact_low','exact_high']:
        errors = [abs(k.points[m]-2*k.P) for k in keys]
        shares = [x/(2*k.T) for x,k in zip(errors,keys)]
        accepts = {k for k in keys if 100*k.points[m]<=2*k.p*k.T}
        fa = {k for k in accepts if k.truth=='reject'}
        fr = {k for k in keys if k not in accepts and k.truth=='accept'}
        write('accuracy',dict(meta,estimate=m,N=n,T=T,operators=ops,accept=len(accepts),
              reject=n-len(accepts),false_accept=len(fa),false_accept_T=mass(fa),
              false_reject=len(fr),false_reject_T=mass(fr),abs_error_twice=sum(errors),
              mean_abs_share_error=frac(fsum(shares),n),median_abs_share_error=median(shares) if n else None,
              weighted_abs_share_error=frac(sum(errors),2*T),accuracy=frac(n-len(fa)-len(fr),n),
              accuracy_weighted=frac(T-mass(fa)-mass(fr),T)))


def subsets(keys,primary):
    yield 'all',keys
    yield 'high_overlap',[k for k in keys if k.high]
    if not primary:
        return
    yield 'low_overlap',[k for k in keys if not k.high]
    yield 'near_8_12',[k for k in keys if k.near]
    for label,want in (('high_overlap_P',True),('low_overlap_P',False),('zero_P',None)):
        yield label,[k for k in keys if k.high_P is want]
    for direction in CLASSES:
        yield 'paired_'+direction,[k for k in keys if k.truth==direction]
    for band in BINS:
        yield band,[k for k in keys if k.bin==band]


def order(methods,values):
    return '>'.join('='.join(f for f in methods if values[f]==v)
                    for v in sorted({values[f] for f in methods},reverse=True))


def pairs(write,meta,keys,ref,primary,compare,unit):
    """All comparisons for the panel and high overlap. Test rankings in every named subset."""
    methods = list(ref)
    for label,subset in subsets(keys,primary):
        n,T,ops = group(subset)
        testable = n>=30 and ops>=5
        dest = {m:ref[m].intersection(subset) for m in methods}
        scores = {m:len(s) for m,s in dest.items()}
        weights = {m:mass(s) for m,s in dest.items()}
        gains = dest['flag']-dest['stock']
        g,gt,go = group(gains)
        prefix = dict(meta,subset=label,N=n,T=T,operators=ops)
        result = dict(prefix,gain=g,gain_T=gt,gain_operators=go,
            gain_pp=frac(100*g,n),gain_weighted_pp=frac(100*gt,T),enough=testable,
            gain_5pp=hit(g,n,5),subset_screen=testable and hit(g,n,5))
        for direction in CLASSES:
            items = [k for k in gains if k.truth==direction]
            result[direction] = len(items)
            result[direction+'_T'] = mass(items)
        if primary:
            for field in ('enough','gain_5pp','subset_screen'):
                compare(result,field,('subset',label),unit)
        write('subsets',result)
        # Every same-budget advantage must clear the strongest rival, including ties.
        for suffix in ('','_block'):
            for group_name,fields in (('one',ONE),('three',THREE)):
                pool = [f+suffix for f in fields]
                rank = order(pool,scores) if n else None
                rank_T = order(pool,weights) if n else None
                for method in pool:
                    nearest = max(scores[f] for f in pool if f!=method)
                    lead = scores[method]-nearest
                    row = dict(prefix,budget=group_name,method=method,
                        ranking=rank,ranking_T=rank_T,settled=scores[method],
                        settled_T=weights[method],lead=lead,lead_pp=frac(100*lead,n),
                        clear_5pp=hit(lead,n,5),enough=testable)
                    if primary:
                        for field in ('clear_5pp','ranking','ranking_T'):
                            compare(row,field,('field',label,method),unit)
                    write('ranks',row)
        # A row gives both one-sided changes. For small strata, keep the matched
        # calculations, fixed-budget contrasts and all three-bit vs flag results.
        if label in ('all','high_overlap'):
            choices = combinations(methods,2)
        else:
            choices = [('stock','flag'),*((f,f+'_block') for f in FIELDS)]
            for suffix in ('','_block'):
                for pool in (ONE,THREE):
                    choices.extend(combinations((f+suffix for f in pool),2))
                choices.extend(('flag'+suffix,f+suffix) for f in THREE)
        for a,b in choices:
            aonly = dest[a]-dest[b]
            bonly = dest[b]-dest[a]
            diff,weighted = scores[b]-scores[a],weights[b]-weights[a]
            check(diff==len(bonly)-len(aonly) and weighted==mass(bonly)-mass(aonly),
                  'paired differences')
            row = dict(prefix,A=a,B=b,A_only=len(aonly),A_only_T=mass(aonly),
                       B_only=len(bonly),B_only_T=mass(bonly),both=len(dest[a])-len(aonly),
                       both_T=weights[a]-mass(aonly),neither=n-len(dest[a])-len(bonly),
                       neither_T=T-weights[a]-mass(bonly),B_minus_A_pp=frac(100*diff,n),
                       B_minus_A_weighted_pp=frac(100*weighted,T),
                       A_leads_5pp=hit(-diff,n,5),B_leads_5pp=hit(diff,n,5),enough=testable,
                       key_order=('A' if diff<0 else 'B' if diff>0 else 'tie') if n else None,
                       exposure_order=('A' if weighted<0 else 'B' if weighted>0 else 'tie') if T else None)
            for side,changes in (('A',aonly),('B',bonly)):
                accepted = [k for k in changes if k.truth=='accept']
                row[side+'_only_accept'] = len(accepted)
                row[side+'_only_accept_T'] = mass(accepted)
                row[side+'_only_reject'] = len(changes)-len(accepted)
                row[side+'_only_reject_T'] = mass(changes)-mass(accepted)
            if primary:
                for field in ('A_leads_5pp','B_leads_5pp','key_order','exposure_order'):
                    compare(row,field,('pair',label,a,b),unit)
            write('pairs',row)
