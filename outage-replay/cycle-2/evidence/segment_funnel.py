"""Reconcile counting units in the first emergency-register segment. No identifiers exported."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'evidence'))
from annual import *
from collections import Counter,defaultdict
a=defaultdict(set)
for op,g,key,s,e,oid in get(0,2,7,10):a[op,g,oid].add((s,e,key))
seen=set();counts=Counter()
for op,g,k,s,e,v in get(1,3,7,10):
    tag=op,g,k
    order=a.get(tag,set())
    exact=any(i==s and j==e for i,j,num in order)
    visible=(s+899999)//900000<(e+899999)//900000
    typ=(int(bool(order)),int(any(i<e and j>s for i,j,num in order)),int(exact),int(exact and len(order)==1),int(visible))
    counts[typ]+=1
    seen.add((tag,typ))
codes=Counter(typ for _,typ in seen)
assert len({r[0] for r in seen})==len(seen)
print('ID,overlap,endpoints,unique-endpoints-and-associated-number,visible,orders,rows')
for typ in sorted(counts):print(*typ,codes[typ],counts[typ],sep=',')
assert sum(n for typ,n in codes.items() if typ[0])==14874
assert sum(n for typ,n in counts.items() if typ[1])==29748
assert sum(n for typ,n in counts.items() if typ[2])==27098
assert sum(n for typ,n in codes.items() if typ[3] and typ[4])==13543
guard()
