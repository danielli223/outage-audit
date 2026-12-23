"""Exploratory alternate-number check on the cached link.py segments only."""
from link import *
import re
def canonical(s):
    q=''.join(c for c in s.upper() if c.isalnum())
    if q.isdigit():q=q.lstrip('0')
    return q
def test(paths,z):
    lo,hi=dt.datetime(2025,z[2],1),dt.datetime(2025,z[3],1)
    count=collections.Counter()
    keys=collections.defaultdict(set)
    numbers=collections.defaultdict(set)
    ids=collections.defaultdict(set)
    times=collections.defaultdict(set)
    orders=set();opids=set()
    for j,p in enumerate(paths):
        guard(210<<20)
        for q in p.iter_batches(row_groups=[z[j]],columns=cols[j],batch_size=8192,use_threads=False):
            guard(65<<20)
            t=q.column(cols[j][2])
            q=q.filter(pc.and_(pc.greater_equal(t,lo),pc.less(t,hi)))
            for op,g,s,e,k,u,v in zip(*(q.column(k).to_pylist() for k in cols[j])):
                k=clean(k)
                if not g or g<1 or not k or k=='0' or not s or not e or e<=s or (not j and not clean(u)) or (j and (not u or u<1)):continue
                opids.add(op)
                if not j:
                    keys[g].add(k);numbers[g,canonical(k)].add(k);ids[g,clean(u)].add((s,e));times[g,s,e].add(k)
                    continue
                count['int_rows']+=1
                alt=ids.get((g,k),set())
                count['alt_matched_rows']+=bool(alt)
                count['alt_overlap_rows']+=any(x<e and s<y for x,y in alt)
                count['alt_equal_both_rows']+=(s,e) in alt
                orders.add((g,k))
                eq=times.get((g,s,e),set())
                count['same_endpoints_any_id']+=bool(eq)
                count['same_endpoints_ambiguous_number']+=len(eq)>1
                count['same_endpoints_same_order']+=k in eq
                count['same_endpoints_different_number_only']+=bool(eq) and k not in eq
    assert len(opids)==1
    count['orders']=len(orders)
    for g,k in orders:
        count['exact_order']+=k in keys[g]
        norm=canonical(k)
        hit=numbers.get((g,norm),set()) if norm else set()
        count['canonical_match']+=bool(hit)
        count['canonical_ambiguous']+=len(hit)>1
        count['equal_occurrence_id_instead']+=(g,k) in ids
    print('Exploratory post hoc segment diagnostic',z,dict(count),guard(),flush=True)
paths=[pq.ParquetFile(out/('source-'+str(j)),pre_buffer=False) for j in range(2)]
for z in pairs:test(paths,z)
