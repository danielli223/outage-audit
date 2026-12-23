"""Standalone scalar receiver, publisher and separate cost tally for §5.

No imports of production code, messages, row facts or audit data. Reader
arguments are only capacities, day schedule, field, layout and bytes.
"""
from itertools import groupby
from functools import lru_cache
from math import isqrt
from bisect import bisect_right
LAY=('fixed','rank','bitmap','index','adaptive')
ONE={'flag','balanced','small'}
def advertised(name,m,d):
    if name=='stock':return 0
    if name=='flag':return int(d!=0)
    if name=='exact':return d
    if name=='small':return int(d>=min(2,m))
    if name=='balanced':return int(2*d>m)
    if name=='uniform':return sum(8*d>=k*(m+1) for k in range(1,8))
    if name=='reserved':return 0 if d==0 else sum(7*(d-1)>=k*m for k in range(7))
    if name=='dyadic':return min(7,d.bit_length())
    if name=='sqrt':return 0 if d==0 else 1+isqrt(49*(d-1)//m)
    raise ValueError(name)

@lru_cache(maxsize=2048)
def book(name,m):
    """Construct public alphabet via literal interval boundaries only."""
    if name=='stock':return (0,)
    if name=='exact':return range(m+1)
    if name in ONE:return (0,1) if m else (int(name=='small'),)
    def ceildiv(p,q):return (p+q-1)//q
    if name=='dyadic':left=[0,1,2,4,8,16,32,64]
    elif name=='uniform':left=[ceildiv(k*(m+1),8) for k in range(8)]
    elif name=='reserved':left=[0]+[1+ceildiv(k*m,7) for k in range(7)]
    elif name=='sqrt':left=[0]+[1+ceildiv(k*k*m,49) for k in range(7)]
    else:raise ValueError(name)
    return tuple(i for i,a in enumerate(left) if a<=m and (i==7 or a<left[i+1]))

def read(name,caps,data,layout,days=None):
    """Read sequential bits, enforce canonical selector from decoded data only."""
    if not isinstance(data,bytes) or layout not in LAY or any(m<=0 for m in caps):raise ValueError
    if days is None:days=[0]*len(caps)
    if len(days)!=len(caps) or any(v<0 for v in days) or any(a>b for a,b in zip(days,days[1:])):raise ValueError
    at=0
    def take(n):
        nonlocal at
        if at+n>8*len(data):raise ValueError('short')
        z=0
        for _ in range(n):
            z=2*z+((data[at//8]>>(7-at%8))&1)
            at+=1
        return z
    outputs=[]
    for _,g in groupby(zip(days,caps),key=lambda r:r[0]):
        seq=[m for day,m in g]
        M=len(seq)
        if name=='stock':
            outputs.extend([0]*M)
            continue
        books=[book(name,m) for m in seq]
        widths=[m.bit_length() if name=='exact' else (1 if name in ONE else 3) for m in seq]
        rw=[(len(a)-1).bit_length() for a in books]
        vw=[(len(a)-2).bit_length() for a in books]
        tag=take(2) if layout=='adaptive' else LAY.index(layout)
        if tag==0:
            vals=[take(n) for n in widths]
            if any(s not in a for s,a in zip(vals,books)):raise ValueError('invalid literal')
        else:
            if tag==1:
                ranks=[take(n) for n in rw]
            else:
                ranks=[0]*M
                if tag==2:indices=[i for i in range(M) if take(1)]
                else:
                    q=take(M.bit_length())
                    if q>M:raise ValueError('q')
                    indices=[take((M-1).bit_length()) for _ in range(q)]
                    if indices!=sorted(set(indices)) or any(i>=M for i in indices):raise ValueError('index')
                for i in indices:ranks[i]=take(vw[i])+1
            if any(r>=len(a) for a,r in zip(books,ranks)):raise ValueError('rank')
            vals=[a[r] for a,r in zip(books,ranks)]
        if layout=='adaptive':
            nonzero=[i for i in range(M) if vals[i]!=books[i][0]]
            suffix=sum(vw[i] for i in nonzero)
            sizes=(sum(widths),sum(rw),M+suffix,M.bit_length()+len(nonzero)*(M-1).bit_length()+suffix)
            if tag!=sizes.index(min(sizes)):raise ValueError('selector')
        if take((-at)%8):raise ValueError('padding')
        outputs.extend(vals)
    if at!=len(data)*8:raise ValueError('trailing bytes')
    return outputs

def partition(caps,symbols,days):
    groups={}
    for i,(m,v) in enumerate(zip(caps,symbols,strict=True)):
        groups.setdefault(days[i] if days is not None else 0,[]).append((m,v))
    return groups.values()
def tally(name,caps,symbols,days):
    """Padded bytes via independent scalar bit counts. No bit concatenation."""
    counts=dict.fromkeys(LAY,0)
    tags=[]
    if name=='stock':return counts,tags
    for group in partition(caps,symbols,days):
        M=len(group)
        width=rank=values=q=0
        for m,v in group:
            K=len(book(name,m))
            width+=m.bit_length() if name=='exact' else (1 if name in ONE else 3)
            rank+=(K-1).bit_length()
            if v:
                q+=1
                values+=(K-2).bit_length()
        n=[width,rank,M+values,M.bit_length()+q*(M-1).bit_length()+values]
        tags.append((n.index(min(n)),n.count(min(n)),tuple(n)))
        n.append(2+min(n))
        for layout,bits in zip(LAY,n):counts[layout]+=(bits+7)//8
    return counts,tags
def encode(name,caps,symbols,layout,days):
    """Canonical publisher using concatenated strings of binary digits."""
    if name=='stock':return b''
    def binary(v,n):
        assert 0<=v<1<<n
        return bin((1<<n)+v)[3:]
    payload=bytearray()
    for group in partition(caps,symbols,days):
        M=len(group)
        fixed=dense=bitmap=values=''
        indices=[]
        for i,(m,v) in enumerate(group):
            a=book(name,m)
            rank=a.index(v)
            fixed+=binary(v,m.bit_length() if name=='exact' else 1 if name in ONE else 3)
            dense+=binary(rank,(len(a)-1).bit_length())
            bitmap+='1' if rank else '0'
            if rank:
                indices.append(i)
                values+=binary(rank-1,(len(a)-2).bit_length())
        listing=binary(len(indices),M.bit_length())+''.join(binary(i,(M-1).bit_length()) for i in indices)
        options=[fixed,dense,bitmap+values,listing+values]
        if layout=='adaptive':
            chosen=min(enumerate(options),key=lambda e:len(e[1]))
            bits=binary(chosen[0],2)+chosen[1]
        else:bits=options[LAY.index(layout)]
        while len(bits)%8:bits+='0'
        payload.extend(int(bits[i:i+8],2) for i in range(0,len(bits),8))
    return bytes(payload)
