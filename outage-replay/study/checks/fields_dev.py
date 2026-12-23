"""Synthetic-only scalar checks of the §4–5 wire representation. No protected input."""
import itertools
import math
from pathlib import Path
import random
import sys

import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fields as f


def forward(field, m, d):
    if field == 'stock':
        return 0
    if field == 'exact':
        return d
    if field == 'flag':
        return int(d > 0)
    if field == 'small':
        return int(d >= min(m, 2))
    if field == 'balanced':
        return int(d * 2 >= m + 1)
    if field == 'uniform':
        return 8 * d // (m + 1)
    if field == 'dyadic':
        return min(7, d.bit_length())
    if d == 0:
        return 0
    if field == 'reserved':
        return 1 + (7 * (d - 1)) // m
    if field == 'sqrt':
        return 1 + math.isqrt(49 * (d - 1) // m)
    raise ValueError(field)


def alphabet(field, m):
    if field == 'exact':
        return range(m + 1)
    if m < 64:
        return sorted({forward(field, m, d) for d in range(m+1)})
    return range(1 if field == 'stock' else 2 if field in ('flag', 'small', 'balanced') else 8)


def bits(value, size):
    assert 0 <= value < (1 << size)
    return format(value, '0%db' % size) if size else ''


def literal(field, m):
    return m.bit_length() if field == 'exact' else 1 if field in ('flag','small','balanced') else 3


def candidate_strings(field, caps, symbols):
    books = [alphabet(field, m) for m in caps]
    ranks = [book.index(s) for book,s in zip(books,symbols)]
    pos = [i for i,r in enumerate(ranks) if r]
    M = len(caps)
    values = ''.join(bits(ranks[i]-1, (len(books[i])-2).bit_length()) for i in pos)
    return [
        ''.join(bits(s,literal(field,m)) for s,m in zip(symbols,caps)),
        ''.join(bits(r,(len(book)-1).bit_length()) for r,book in zip(ranks,books)),
        ''.join('1' if r else '0' for r in ranks) + values,
        bits(len(pos),M.bit_length()) + ''.join(bits(i,(M-1).bit_length()) for i in pos) + values
    ]


def frames(days):
    start = 0
    for _, group in itertools.groupby(days):
        stop = start + len(list(group))
        yield slice(start, stop)
        start = stop


def scalar_pack(field, m, syms, layout, days):
    if field == 'stock':
        return b''
    chunks = []
    for part in frames(days):
        choices = candidate_strings(field, m[part], syms[part])
        if layout == 'adaptive':
            best = min(range(4), key=lambda k: len(choices[k]))
            payload = bits(best, 2) + choices[best]
        else:
            payload = choices[('fixed','rank','bitmap','index').index(layout)]
        payload += '0' * (-len(payload) % 8)
        chunks.append(int(payload, 2).to_bytes(len(payload)//8, 'big'))
    return b''.join(chunks)


def scalar_read(field, m, data, layout, days):
    """Public capacities, days, layout and bytes only. Parse strictly left to right."""
    it = iter(''.join(format(byte, '08b') for byte in data))
    consumed = 0

    def take(n):
        nonlocal consumed
        v = 0
        for _ in range(n):
            v = 2*v + int(next(it))
            consumed += 1
        return v

    result = []
    for part in frames(days):
        caps = m[part]
        M = len(caps)
        if field == 'stock':
            result.extend([0]*M)
            continue
        books = [alphabet(field, cap) for cap in caps]
        mode = take(2) if layout == 'adaptive' else ('fixed','rank','bitmap','index').index(layout)
        if mode == 0:
            result.extend(take(literal(field, cap)) for cap in caps)
        elif mode == 1:
            result.extend(book[take((len(book)-1).bit_length())] for book in books)
        else:
            if mode == 2:
                pos = [i for i in range(M) if take(1)]
            else:
                pos = [take((M-1).bit_length()) for _ in range(take(M.bit_length()))]
                assert len(pos) <= M and pos == sorted(set(pos))
            batch = [0]*M
            for i in pos:
                batch[i] = books[i][1+take((len(books[i])-2).bit_length())]
            result.extend(batch)
        assert take(-consumed % 8) == 0
    assert next(it, None) is None
    return result


def rejects(function, *args):
    try:
        function(*args)
    except (TypeError, ValueError, MemoryError):
        return
    raise AssertionError((function.__name__, args))


def check_codebooks():
    n = bad = edges = 0
    for field in f.FIELDS:
        rows = []
        for m in [*range(130), 255]:
            book = alphabet(field, m)
            by_symbol = {s: [] for s in book}
            for d in range(m+1):
                s = forward(field, m, d)
                by_symbol[s].append(d)
            for s, ds in by_symbol.items():
                assert ds == list(range(ds[0],ds[-1]+1))
                rows.extend((m,d,s,ds[0],ds[-1],book.index(s),len(book)) for d in ds)
            invalid = {0,1,2,3,4,5,6,7,8,-1,m+1}.difference(book)
            for code in invalid:
                rejects(f.invert,field,[m],[code])
                rejects(f.rank_info,field,[m],[code])
                bad += 1
        m,d,s,lo,hi,r,k = np.array(rows, dtype=np.int64).T
        assert np.array_equal(f.symbol(field,m,d),s)
        assert np.array_equal(f.invert(field,m,s),(lo,hi))
        assert np.array_equal(f.rank_info(field,m,s),(r,k))
        assert np.array_equal(f.unrank(field,m,r),s)
        n += len(d)
        for cap in [2**32+1, 2**53-1, 2**53+3, 2**56-1, f.MAX_CAPACITY]:
            candidates = {0,1,2,3,4,7,8,15,16,31,32,63,64,65,cap-1,cap}
            for j in range(9):
                for edge in (j*(cap+1)//8, j*cap//7, j*j*cap//49):
                    candidates.update(x for x in range(edge-2,edge+4) if 0 <= x <= cap)
            values = sorted(candidates)
            ms = [cap]*len(values)
            symbols = [forward(field,cap,d) for d in values]
            assert f.symbol(field,ms,values).tolist() == symbols
            ls, us = f.invert(field, ms, symbols)
            for d,s,l,u in zip(values,symbols,ls.tolist(),us.tolist()):
                assert 0 <= l <= d <= u <= cap and forward(field,cap,l) == forward(field,cap,u) == s
                assert not l or forward(field,cap,l-1) < s
                assert u == cap or forward(field,cap,u+1) > s
                edges += 1
    widths = [0,1,2,3,2**53-1,2**53,2**54-1,2**63-1]
    assert f.bit_width(widths).tolist() == [x.bit_length() for x in widths]
    print('forward, inverse, rank, K, unrank:',n,'small pairs;',bad,'unreachable; large edges:',edges)


def check_wires():
    rng = random.Random(313)
    examples = [([], [], []), ([1],[0],[1]), ([1],[1],[3]),
                ([4]*8,[1]+[0]*6+[3],[1]*4+[2]*4),
                ([1,2,7,10,63,5,8,255,5,5,9],[1,1,2,1,0,5,5,254,2,5,0],[0]*6+[4]*3+[5]*2)]
    wide = [f.MAX_CAPACITY,2**56-1,2**53+7,2**32+1,5]
    examples.append((wide,wide,[1,1,3,3,3]))
    for n in (2,3,7,8,9,16,23,31,32,64,96,128,513):
        m = [rng.randint(1,255) for _ in range(n)]
        days = [i // 17 for i in range(n)]
        for d in ([0]*n,m,[rng.randint(0,cap) if rng.random() < 0.13 else 0 for cap in m]):
            examples.append((m,d,days))
    examples.append(([1]*12+[4]*16+[12]*16+[4]*32,
                     [1]*12+[1]*2+[0]*14+[7]*16+[0]*32,
                     [0]*12+[1]*16+[2]*16+[3]*32))
    count = 0
    selected = set()
    for m,d,days in examples:
        for field in f.FIELDS:
            syms = [forward(field,cap,x) for cap,x in zip(m,d)]
            costs = f.pack_costs(field,m,syms,days)
            for mode,labels in [('whole',None),('daily',days)]:
                split = [0]*len(m) if labels is None else labels
                for layout in f.LAYOUTS:
                    data = f.pack(field,m,syms,layout,labels)
                    assert data == scalar_pack(field,m,syms,layout,split)
                    assert len(data) == costs[mode][layout]
                    assert scalar_read(field,m,data,layout,split) == syms
                    assert f.read(field,m,data,layout,labels).tolist() == syms
                    if data and layout == 'adaptive':
                        selected.add(data[0] >> 6)
                    count += 1
    assert selected == set(range(4))
    print('independent scalar bytes, length, read, re-encode:',count,'messages; selectors',sorted(selected))


def check_invalid():
    m = [4]*8
    d = [1,0,0,0,0,0,0,3]
    assert f.pack('exact',m,d,'index') == bytes.fromhex('21c8')
    assert f.pack('flag',m,[int(x>0) for x in d],'index') == bytes.fromhex('21c0')
    rejects(f.read,'exact',m,bytes.fromhex('2008'),'index')  # duplicate 0
    rejects(f.read,'exact',m,b'\x21','index')  # truncated
    rejects(f.read,'exact',m,bytes.fromhex('21c9'),'index')  # padding
    rejects(f.read,'flag',[1],b'\x40','adaptive')  # tied rank selector
    rejects(f.read,'exact',[2],b'\xc0','rank')  # impossible dense rank
    rejects(f.read,'exact',[3],b'\xe0','bitmap')  # impossible sparse rank
    rejects(f.read,'uniform',[1],b'\x20','fixed')  # unreachable literal
    rejects(f.read,'flag',[1,1],b'\x81\x80','fixed',[0,1])  # bad first pad
    rejects(f.read,'exact',[2,2],b'\xc0','index')  # count > M
    rejects(f.read,'flag',[2,2,2],b'\x70','index')  # position out of range
    rejects(f.read,'flag',[],b'\0','index')
    rejects(f.pack,'flag',[0],[0],'fixed')
    rejects(f.pack,'flag',[1,1],[0,1],'fixed',[5,4])
    rejects(f.symbol,'sqrt',[f.MAX_CAPACITY+1],[1])
    rejects(f.symbol,'flag',[1],[-1])
    rejects(f.symbol,'flag',[1],[2])
    print('P25 examples exact=21c8 flag=21c0; 16 malformed packet or input cases rejected')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError("assertions required")
    print('python',sys.version.split()[0],'numpy',np.__version__)
    check_codebooks()
    check_wires()
    check_invalid()
