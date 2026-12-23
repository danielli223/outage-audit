"""Measured report sizes. No mixture of layouts across groups is free."""
from statistics import median
from itertools import combinations
from timing import policies,write,frac
from fields import FIELDS, LAYOUTS

def compare(cost,alternative):
    return dict(cheaper=sum(x<y for x,y in zip(cost,alternative,strict=True)),
                equal=sum(x==y for x,y in zip(cost,alternative,strict=True)),
                dearer=sum(x>y for x,y in zip(cost,alternative,strict=True)))


def group_label(v):
    return 'less' if v<0 else 'same' if v==0 else 'more'


def cost_tables(panel,out):
    layout_rows=[];decisions=[];cross=[];sizes=[];menus=[];age=[];relaxed=[];switch=[];direct=[]
    for v in ('base','relaxed'):
        rr=[r for r in panel[v] if r['T']]
        if not rr: raise ArithmeticError('no usable history')
        T=sum(r['T'] for r in rr)
        labels=[policies(r) for r in rr]
        covered={f:[p[f]!='abstain' for p in labels] for f in FIELDS}
        n={f:sum(covered[f]) for f in FIELDS}
        mass={f:sum(r['T']*d for r,d in zip(rr,covered[f],strict=True)) for f in FIELDS}
        totals={}; data={}
        for horizon in ['whole','daily']:
            def costs(field,layout):
                if field=='stock':return [0 for r in rr]
                return [r['costs'][field][horizon][layout] for r in rr]
            bills={f:{a:costs(f,a) for a in LAYOUTS} for f in FIELDS}
            best={f:min(LAYOUTS,key=lambda a:sum(bills[f][a])) for f in FIELDS}
            cheap={f:bills[f][best[f]] for f in FIELDS}
            price={f:sum(cheap[f]) for f in FIELDS}
            totals[horizon]=price
            data[horizon]=cheap
            for f in FIELDS:
                modes=('fixed',) if f=='stock' else LAYOUTS
                for a in modes:
                    per_key=bills[f][a]
                    fixed=compare(per_key,bills[f]['fixed'])
                    exact=compare(per_key,cheap['exact'])
                    layout_rows.append(dict(variant=v,batch=horizon,field=f,layout=a,
                        groups=len(rr),bytes=sum(per_key),median_bytes=median(per_key),
                        chosen=int(a==best[f]),exact_scheme=best['exact'],
                        **{'vs_fixed_'+k:j for k,j in fixed.items()},
                        **{'vs_best_exact_'+k:j for k,j in exact.items()}))
                    for g in FIELDS:
                        # Compare against each other preagreed fixed-width representation.
                        cross.append(dict(variant=v,batch=horizon,field=f,layout=a,other_fixed=g,
                            delta_bytes=sum(per_key)-sum(bills[g]['fixed']),**compare(per_key,bills[g]['fixed'])))
                dominates=[g for g in FIELDS if g!=f and price[g]<=price[f] and n[g]>=n[f] and
                           (price[g]<price[f] or n[g]>n[f] or g=='exact')]
                decisions.append(dict(variant=v,batch=horizon,field=f,mode='none' if f=='stock' else best[f],
                    groups=len(rr),bytes=price[f],median_bytes=median(cheap[f]),settled=n[f],
                    settled_share=frac(n[f],len(rr)),covered_T=mass[f],covered_share=frac(mass[f],T),
                    nondominated=int(not dominates),dominated_by=' '.join(dominates),
                    exact_delta=price[f]-price['exact'],**compare(cheap[f],cheap['exact'])))
                for j,r in enumerate(rr):
                    prices={a:bills[f][a][j] for a in modes}
                    sizes.append(dict(variant=v,key=r['key'],batch=horizon,field=f,
                        **{a:prices.get(a) for a in LAYOUTS},
                        min_layouts=' '.join(a for a in modes if prices[a]==min(prices.values())),
                        panel_scheme=best[f],charged=cheap[f][j],label=labels[j][f],
                        exact_delta=cheap[f][j]-cheap['exact'][j]))
            for f,g in combinations(FIELDS,2):
                l=covered[f];r=covered[g]
                plus=[i for i in range(len(rr)) if l[i] and not r[i]]
                minus=[i for i in range(len(rr)) if r[i] and not l[i]]
                assert n[f]-n[g]==len(plus)-len(minus)
                comp=compare(cheap[f],cheap[g])
                direct.append(dict(variant=v,batch=horizon,first=f,second=g,delta_bytes=price[f]-price[g],
                    first_only=len(plus),second_only=len(minus),first_only_T=sum(rr[i]['T'] for i in plus),
                    second_only_T=sum(rr[i]['T'] for i in minus),
                    strict_majority_opposes=int((price[f]<price[g] and 2*comp['dearer']>len(rr)) or
                        (price[f]>price[g] and 2*comp['cheaper']>len(rr))),**comp))
        for f,g in combinations(FIELDS,2):
            whole,daily=[totals[h][f]-totals[h][g] for h in ('whole','daily')]
            pairs=[(x-y,a-b) for x,y,a,b in zip(data['whole'][f],data['whole'][g],
                                data['daily'][f],data['daily'][g],strict=True)]
            switch.append(dict(variant=v,first=f,second=g,whole_delta=whole,daily_delta=daily,
                       reversed=int(whole*daily<0),order_changed=int(group_label(whole)!=group_label(daily)),
                       groups_reversed=sum(x*y<0 for x,y in pairs),groups_changed=sum(group_label(x)!=group_label(y) for x,y in pairs)))
    for v in ('base','m30'):
        use=[r for r in panel[v] if r['T']]
        for h in ('whole','daily'):
            for a in ('bands','tail'):
                per=[r['age_costs'][a][h] for r in use]
                age.append(dict(variant=v,batch=h,field=a,groups=len(per),bytes=sum(per),
                                median_bytes=median(per) if per else None))
    for name in panel['base'][0]['menu_costs']:
        cost=[r['menu_costs'][name] for r in panel['base'] if r['T']]
        menus.append(dict(field=name,groups=len(cost),bytes=sum(cost),median_bytes=median(cost)))
    base={r['key']:r for r in panel['base']}
    for r in panel['relaxed']:
        orig=base[r['key']]
        assert (orig['T'],orig['C'],orig['P']['8'])==(r['T'],r['C'],r['P']['8'])
        q0=policies(orig);q1=policies(r)
        for f in FIELDS:
            l0,u0,_=orig['bounds'][f]['8'];l1,u1,_=r['bounds'][f]['8']
            # Adding fields after J replaces forced carry by intervals containing
            # it. An exact disclosure remains identical.
            assert l1<=l0<=u0<=u1 and (f!='exact' or (l0,u0)==(l1,u1))
            relaxed.append(dict(key=r['key'],op=r['op'],field=f,T=r['T'],tail_T=r['tail_T'],
                additional_boundaries=r['M']-orig['M'],observed=q0[f],relaxed=q1[f],changed=int(q0[f]!=q1[f]),
                width0=u0-l0,width_relaxed=u1-l1,diff=u1-l1-u0+l0,
                gain0=int(q0['stock']=='abstain' and q0[f]!='abstain'),
                gain_relaxed=int(q1['stock']=='abstain' and q1[f]!='abstain')))
    for filename,rows in [('cost-layouts',layout_rows),('cost-frontier',decisions),('cost-vs-fixed',cross),
                          ('cost-keys',sizes),('cost-menu',menus),('cost-ages',age),('relaxed-tails',relaxed),
                          ('cost-reversals',switch),('cost-comparisons',direct)]:
        write(out,filename,rows)
