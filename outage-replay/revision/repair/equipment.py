"""Exploratory F15. Compare text labels only. No row or equipment identifiers leave this function."""
from collections import defaultdict, Counter

def equipment(df):
    """One group–operator history, positive intervals and weights. Add outputs across histories."""
    c = Counter(keys=1, valid_rows=len(df))
    orders = defaultdict(list)
    def clean(x):
        # Handle strings, None, NaN and pandas.NA. Never infer an equipment ID.
        return x.strip() if isinstance(x, str) else ''
    fields = ['s','e','w','order','feeder','substation']
    for s,e,w,o,f,b in zip(*(df[k].to_numpy(copy=False) for k in fields)):
        name, pair = clean(o), (clean(f),clean(b))
        assert e>s and w>0 and name
        c['missing_descriptor_rows'] += int(not all(pair))
        orders[name].append((s,e,int(w),pair))
    c['orders'] = len(orders)
    for vals in orders.values():
        if len(vals)<2:
            continue
        # Test pairs with identical order/start/end/weight before using either descriptor.
        copies = defaultdict(list)
        for s,e,w,pair in vals:
            copies[s,e,w].append(pair)
        for labels in copies.values():
            n=len(labels)
            if n<2: continue
            c['repeat_classes']+=1
            c['repeat_extra']+=n-1
            if not all(all(pair) for pair in labels):
                c['repeat_partial_extra']+=n-1
                continue
            q=len(set(labels))
            c['repeat_distinguishable_extra']+=q-1
            c['repeat_still_equal_extra']+=n-q
            c['repeat_mixed_classes']+=int(q>1)
        if len({e for s,e,w,p in vals})<2:
            continue
        c['multi_end']+=1
        if not all(all(pair) for s,e,w,pair in vals):
            c['multi_end_partial']+=1
            continue
        c['multi_end_distinct' if len({p for s,e,w,p in vals})>1 else 'multi_end_constant']+=1
        # A later ending with same start, weight and both text labels.
        c['multi_end_equal_start_weight_labels']+=int(len(set(vals))>len({(s,w,p) for s,e,w,p in vals}))
    assert c['repeat_extra']==sum(c[x] for x in ('repeat_partial_extra','repeat_distinguishable_extra','repeat_still_equal_extra'))
    assert c['multi_end']==sum(c[x] for x in ('multi_end_partial','multi_end_distinct','multi_end_constant'))
    return dict(c)

if __name__=='__main__':
    import pandas as pd
    df=pd.DataFrame([(0,4,2,' 1','f','s'),(0,4,2,'1','f','s '),(0,4,2,'1','g','s'),(0,5,2,'1','g','s'),(1,2,2,'2',None,'t'),(1,2,2,'2','f','t'),(2,4,1,'3','f','s'),(2,6,1,'3','f','s'),(2,6,1,'4','f','s')],columns=['s','e','w','order','feeder','substation'])
    out=equipment(df)
    assert out['orders']==4 and out['multi_end']==2 and out['repeat_extra']==3
    assert out['multi_end_distinct']==out['multi_end_constant']==1
    assert out['multi_end_equal_start_weight_labels']==2
    assert out['repeat_partial_extra']==out['repeat_still_equal_extra']==out['repeat_distinguishable_extra']==1
    print('Synthetic equipment classes checked',out)
