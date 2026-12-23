"""Exploratory small checks. No new panel access. Run with Python 3.11.11 -B."""
from collections import Counter, defaultdict
from itertools import combinations, product
from math import comb
from pathlib import Path
from time import monotonic, process_time, sleep
import sys

import more_itertools as mi

S = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(S / 'study/checks/encoding'), str(S / 'code')]
from independent_codec import advertised, book
import oracle

FIELDS = ('flag','balanced','small','uniform','reserved','dyadic','sqrt','exact')
start, cpu = monotonic(), process_time()


def pace():
    used, elapsed = process_time() - cpu, monotonic() - start
    if used > 15 or elapsed > 55:
        raise TimeoutError("light check stopped")
    sleep(max(0, used/0.30 - elapsed))


def width(n):
    assert n >= 1
    return (n-1).bit_length()


def octets(n):
    return (n+7)//8


def bits(M, q, V):
    """Given M eligible positions, q marked, V bits in nondefault values."""
    assert 0 <= q <= M and V >= 0
    return width(M+1) + width(comb(M, q)) + V


def encode(name, caps, vals):
    """One small batch. Require prefiltered eligible capacities. MSB first."""
    M = len(caps)
    assert M == len(vals) and all(m > 0 for m in caps)
    marks = tuple(i for i, v in enumerate(vals) if v)
    q = len(marks)
    # Lexicographic combination rank, using the complement of the count after it.
    R = comb(M,q)-1-sum(comb(M-i-1,q-j) for j,i in enumerate(marks))
    out, length = q, width(M+1)
    def put(v, w):
        nonlocal out, length
        assert 0 <= v < 1 << w
        out, length = (out << w) | v, length+w
    put(R, width(comb(M,q)))
    for i in marks:
        alphabet = book(name,caps[i])
        put(alphabet.index(vals[i])-1,width(len(alphabet)-1))
    return (out << ((-length)%8)).to_bytes(octets(length),'big')


def decode(name, caps, payload):
    """A separate sequential reader given only public inputs and actual bytes."""
    M = len(caps)
    stream = ''.join(format(byte,'08b') for byte in payload)
    def take(n):
        nonlocal stream
        if n > len(stream):
            raise ValueError("short batch")
        part, stream = stream[:n],stream[n:]
        return int(part or '0',2)
    q = take(M.bit_length())
    if q > M:
        raise ValueError("invalid count")
    count = comb(M,q)
    rank = take((count-1).bit_length())
    if rank >= count:
        raise ValueError("unused position rank")
    vals = [0]*M
    for pos in mi.nth_combination(range(M),q,rank):
        alphabet = book(name,caps[pos])
        r = take((len(alphabet)-2).bit_length())+1
        if r >= len(alphabet):
            raise ValueError("unused value rank")
        vals[pos] = alphabet[r]
    if len(stream)>7 or '1' in stream:
        raise ValueError("bad padding or trailer")
    return tuple(vals)


def test_code():
    n = packets = bad = 0
    for M in range(11):
        for q in range(M+1):
            for R, marks in enumerate(combinations(range(M),q)):
                vals = tuple(int(i in marks) for i in range(M))
                pkt = encode('flag', (1,)*M, vals)
                assert decode('flag',(1,)*M,pkt)==vals
                assert len(pkt)==octets(bits(M,q,0))
                assert mi.combination_index(marks,range(M))==R
                assert R == ((int.from_bytes(pkt,'big') >> ((-bits(M,q,0))%8)) & ((1<<width(comb(M,q)))-1))
                n += 1
        pace()
    for caps in [(),(1,),(3,),(1,3,5),(2,7,1,3),(1,129,65,2,255,3,8,14)]:
        tests = product(*(range(m+1) for m in caps)) if len(caps)<6 else (
            (0,)*len(caps), caps, (0,0,3,0,0,0,1,1),(1,94,3,1,255,3,5,2))
        for ds in tests:
            for name in FIELDS:
                vals=tuple(advertised(name,m,d) for m,d in zip(caps,ds,strict=True))
                packet=encode(name,caps,vals)
                V=sum((len(book(name,m))-2).bit_length() for m,v in zip(caps,vals,strict=True) if v)
                q=sum(v!=0 for v in vals)
                assert len(packet)==octets(bits(len(caps),q,V))
                replay=decode(name,caps,packet)
                assert replay==vals and encode(name,caps,replay)==packet
                packets += 1
        pace()
    for name,caps,packet in [
        ('flag',(1,)*2,b'\xc0'), # q=3
        ('flag',(1,)*3,b'\x70'), # q=1, combination rank 3
        ('exact',(3,),b'\xe0'), # q=1, d-1=3
        ('flag',(1,),b'\x01'), # bad padding
        ('flag',(1,),b''), ('flag',(1,),b'\x80\x00')]:
        try:
            decode(name,caps,packet)
        except ValueError:
            bad += 1
        else:
            raise AssertionError("invalid packet accepted")
    print('Exhaustive flag masks',n,'other small packets',packets,'invalid packets rejected',bad)
    assert decode('flag',(1,),b'\x00')==(0,) and decode('flag',(1,),b'\x80')==(1,)


def hist(e):
    return Counter(z-s for s,z in e)


def excess(h,b):
    return sum(v*max(0,k-b) for k,v in h.items())


def guarded(x,lo,hi,eligible,b):
    """One arbitrary wrong decoded symbol for flag or exact. Other data unchanged."""
    cap = (0,) + tuple(map(min,x,x[1:]))
    lower,upper=oracle.proposed(x,lo,hi,b)
    drop=rise=0
    for j in eligible:
        for_lower=for_upper=0
        for t in range(max(b,j),min(len(x),j+b)):
            a=t-b+1
            for_lower+=max(0,sum(lo[a:t+1])-sum(x[a:t]))
            # Replacing one upper capacity by m can help only at a minimum.
            if min(hi[a:t+1])==hi[j]:
                for_upper += min((*hi[a:j],cap[j],*hi[j+1:t+1]))-hi[j]
        drop=max(drop,for_lower)
        rise=max(rise,for_upper)
    return lower-drop,upper+rise


def test_endpoints():
    checks = classes = rows = 0
    for x in product(range(3),repeat=4):
        cap=(0,)+tuple(map(min,x,x[1:]))
        events=[(e,*oracle.observe(e,4)) for e in oracle.multisets(x)]
        rows+=len(events)
        for J in range(5):
            eligible=tuple(j for j,m in enumerate(cap) if m and j<=J)
            for mode in ('flag','exact'):
                classes_by_symbol=defaultdict(list)
                for e,r,v in events:
                    if any(a>J for a,z in e):continue
                    symbol=tuple(advertised(mode,cap[j],cap[j]-r[j]) for j in eligible)
                    classes_by_symbol[symbol].append(v)
                for s,obs in classes_by_symbol.items():
                    lo=hi=None
                    l,u=list(cap),list(cap)
                    for j,d in zip(eligible,s,strict=True):
                        l[j]=0 if mode=='flag' and d else cap[j]-d
                        u[j]=cap[j]-d
                    lo,hi=tuple(l),tuple(u)
                    # Oracle sorts starts in descending order at True, retaining youngest.
                    low_hist=hist(oracle.witness(x,lo,True))
                    high_hist=hist(oracle.witness(x,hi,False))
                    assert excess(low_hist,0)==sum(x)==excess(high_hist,0)
                    expanded=[p for s2,partners in classes_by_symbol.items()
                              if sum(i!=j for i,j in zip(s,s2,strict=True))<=1 for p in partners]
                    for b in range(1,5):
                        ordinary=min(v[b-1] for v in obs),max(v[b-1] for v in obs)
                        robust=min(v[b-1] for v in expanded),max(v[b-1] for v in expanded)
                        assert ordinary==(excess(low_hist,b),excess(high_hist,b))
                        assert ordinary==oracle.proposed(x,lo,hi,b)
                        assert robust==guarded(x,lo,hi,eligible,b)
                        checks+=1
                    classes+=1
        pace()
    print('Four-tick multisets',rows,'flag/exact classes across five support settings',classes,
          'joint histogram and one-error checks',checks)
    assert rows==405
    x=(1,2,1)
    r=(0,1,1)
    assert hist(oracle.witness(x,r,True))=={2:2}
    assert hist(oracle.witness(x,r,False))=={1:1,3:1}
    # Two dated histories have the same stocks and same extremal histograms.
    x=(1,)*4
    reports=[(0,0,1,1),(0,1,1,0)]
    for r in reports:
        assert all(hist(oracle.witness(x,r,mode))=={1:1,3:1} for mode in (True,False))
    assert [oracle.proposed(x[:3],r[:3],r[:3],2) for r in reports]==[(0,0),(1,1)]
    print('Equal histograms {1:1,3:1}, first three ticks at b=2 give 0 versus 1.')
    x=(1,)*36
    observed=(0,)+(1,)*35
    actual=observed[:18]+(0,)+observed[19:]
    assert oracle.proposed(x,observed,observed,32)==(4,4)
    assert oracle.proposed(x,actual,actual,32)==(0,0)
    assert guarded(x,observed,observed,range(1,36),32)==(0,4)
    print('Missed replacement at tick 18, 36 ticks, b=32, p=10. Observed [4,4], true [0,0], guarded [0,4].')


if __name__=='__main__':
    assert __debug__
    print('Exploratory synthetic checks',sys.version.split()[0],'more-itertools',mi.__version__)
    test_code()
    test_endpoints()
    print('Checks passed')
