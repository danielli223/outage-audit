"""Window attribution, simultaneous gain cells and ambiguity severity (§6)."""
from collections import defaultdict
from itertools import product

from report_core import CLASSES, OUTCOMES, check, frac, hit, group, profile
from report_summary import mass

SPLITS = ('positive','both','slack','demand')


def increments(data,items):
    d = sum(x['total'] for x in items)
    data['D'] = d
    for split in SPLITS:
        yes = sum(x[split] for x in items)
        data[split+'_D'] = yes
        data[split+'_fraction'] = frac(yes,d)
        data['other_'+split+'_D'] = d-yes
        data['other_'+split+'_fraction'] = frac(d-yes,d)
    return data


def evidence(k):
    return k.r['local']['lower' if k.truth=='reject' else 'upper']


def joint(write,meta,keys,gains):
    n,T,o = group(keys)
    g,t,a = group(gains)
    prefix = dict(meta,N=n,T=T,operators=o,gains=g,gain_T=t,gain_ops=a)
    cells = defaultdict(list)
    for k in gains:
        f,e = k.labels['flag_block'],k.labels['exact_block']
        enough = 'demand_only' in k.settled
        cells[k.truth,enough,f,e].append(k)
        z = evidence(k)
        check(z['total']>0 and (f=='abstain' or e==f),'inconsistent gain')
        check(z['width']<=k.W,'local width exceeds full uncertainty')
        write('attribution',increments(dict(meta,**k.meta,flag_block=f,exact_block=e,
              demand_suffices=enough,after_removal='demand_removed' in k.settled,
              W=k.W,local_W=z['width'],W_fraction=k.W/k.T,local_W_fraction=z['width']/k.T,
              W_ge4=100*k.W>=4*k.T,local_W_ge4=100*z['width']>=4*k.T,
              signed_pp=k.delta/k.T,distance_bin=k.bin),[z]))
    count = exposure = 0
    for cell in product(CLASSES,(False,True),OUTCOMES,OUTCOMES):
        direction,sufficient,flag,exact = cell
        histories = cells[cell]
        c,w,ops = group(histories)
        count += c
        exposure += w
        row = dict(prefix,direction=direction,demand_suffices=sufficient,flag_block=flag,
                   exact_block=exact,keys=c,cell_T=w,cell_ops=ops,
                   fraction=frac(c,n),weighted=frac(w,T),operator_fraction=frac(ops,o),
                   within_gain=frac(c,g),within_gain_T=frac(w,t),within_gain_ops=frac(ops,a))
        for name in ('W','local_W'):
            widths = [k.W if name=='W' else evidence(k)['width'] for k in histories]
            row.update(profile([x/k.T for x,k in zip(widths,histories)],sum(widths),w,name))
            below = sum(100*x<4*k.T for x,k in zip(widths,histories))
            row[name+'_lt4'] = below
            row[name+'_ge4'] = c-below
            check(below+row[name+'_ge4']==c,'width count')
        write('joint',row)
    check((count,exposure)==(g,t),'joint table did not partition the gains')
    for direction in ('all',*CLASSES):
        items = [k for k in gains if direction=='all' or k.truth==direction]
        for name,test in (
                ('all',lambda k:True),
                ('demand_only',lambda k:'demand_only' in k.settled),
                ('demand_removed',lambda k:'demand_removed' in k.settled),
                ('both_masks',lambda k:{'demand_only','demand_removed'}<=k.settled),
                ('neither_mask',lambda k:not {'demand_only','demand_removed'} & k.settled),
                ('beyond_flag_block',lambda k:'flag_block' not in k.settled),
                ('beyond_exact_block',lambda k:'exact_block' not in k.settled),
                ('demand_beyond_flag_block',lambda k:'demand_only' in k.settled and 'flag_block' not in k.settled),
                ('demand_beyond_exact_block',lambda k:'demand_only' in k.settled and 'exact_block' not in k.settled),
                ('demand_beyond_flag_exact_block_settles',lambda k:
                 {'demand_only','exact_block'}<=k.settled and 'flag_block' not in k.settled)):
            take = [k for k in items if test(k)]
            c,w,ops = group(take)
            row = dict(prefix,direction=direction,intersection=name,keys=c,cell_T=w,cell_ops=ops,
                       fraction=frac(c,n),weighted=frac(w,T),within_gain=frac(c,g),within_gain_T=frac(w,t))
            write('intersections',increments(row,[evidence(k) for k in take]))


def evaluate(write,meta,keys,compare,unit):
    n,T,ops = group(keys)
    gains = [k for k in keys if k.new]
    demand = [k for k in gains if 'demand_only' in k.settled]
    unresolved = [k for k in keys if 'exact' not in k.settled]
    severe = [k for k in unresolved if k.severe]
    check(all(not k.severe or 'exact' not in k.settled for k in keys),'severe cases must straddle 10%')
    joint(write,meta,keys,gains)
    a = sum(k.truth=='accept' for k in keys)
    low = sum(k.T*10-100*k.intervals['exact'][0] for k in unresolved)
    up = sum(100*k.intervals['exact'][1]-10*k.T for k in unresolved)
    W = sum(k.W for k in keys)
    WA = sum(k.W for k in unresolved)
    check(low>=0 and up>=0 and low+up==100*WA,'ambiguous endpoint distances')
    out = dict(meta,N=n,T=T,operators=ops,unit_h=T*meta['minutes']/60,
               paired_accept=a,paired_reject=n-a,certificate_errors=0,
               W=W,W_abstain=WA,W_fraction=frac(W,T),W_abstain_fraction=frac(WA,T),
               below_threshold_pp=frac(low,T),above_threshold_pp=frac(up,T),
               ceiling=frac(n-len(unresolved),n),ceiling_T=frac(T-mass(unresolved),T))
    for key,items in [('stock',[k for k in keys if 'stock' in k.settled]),
                      ('flag',[k for k in keys if 'flag' in k.settled]),
                      ('gain',gains),('demand',demand),
                      ('removed',[k for k in gains if 'demand_removed' in k.settled]),
                      ('new_accept',[k for k in gains if k.truth=='accept']),
                      ('new_reject',[k for k in gains if k.truth=='reject']),
                      ('unresolved',unresolved),('severe',severe)]:
        c,t,o = group(items)
        out.update({key:c,key+'_T':t,key+'_ops':o,key+'_pp':frac(100*c,n),
                    key+'_weighted_pp':frac(100*t,T)})
    check(out['gain']==out['flag']-out['stock'] and
          out['gain_T']==out['flag_T']-out['stock_T'],'non-nested flag gains')
    for side in ('lower','upper'):
        z = sum(k.r['local'][side]['total'] for k in keys)
        out[side+'_change'] = z
        out[side+'_change_fraction'] = frac(z,T)
    for field in ('overlap_T','overlap_P','mixed_T'):
        out[field] = sum(k.r[field] for k in keys)
        out[field+'_fraction'] = frac(out[field],sum(k.P for k in keys) if field=='overlap_P' else T)
    criteria = dict(groups_100=n>=100,operators_10=ops>=10,both_classes=0<a<n,
                    gain_10pp=hit(len(gains),n,10),demand_5pp=hit(len(demand),n,5),
                    demand_3ops=out['demand_ops']>=3,ambiguity_10pp=hit(len(unresolved),n,10),
                    ambiguity_T_10pp=hit(out['unresolved_T'],T,10),
                    ambiguity_3ops=out['unresolved_ops']>=3,severe_5pp=hit(len(severe),n,5),
                    severe_T_5pp=hit(out['severe_T'],T,5),severe_3ops=out['severe_ops']>=3)
    criteria.update(breadth=n>=100 and ops>=10 and 0<a<n,
                    demand_margin=criteria['demand_5pp'] and criteria['demand_3ops'],
                    coverage_margin=criteria['ambiguity_10pp'] and criteria['ambiguity_T_10pp']
                    and criteria['ambiguity_3ops'],
                    severity_margin=criteria['severe_5pp'] and criteria['severe_T_5pp']
                    and criteria['severe_3ops'])
    criteria['positive_numeric'] = criteria['gain_10pp'] and criteria['breadth'] and criteria['demand_margin']
    criteria['negative_numeric'] = criteria['coverage_margin'] and criteria['breadth']
    criteria['consequential_numeric'] = criteria['negative_numeric'] and criteria['severity_margin']
    out.update(criteria)
    for field in criteria:
        compare(out,field,('criterion',),unit)
    out['validity'] = 'separate review required'
    write('criteria',out)
    return out
