"""Public adjacent-report codebooks. All interval endpoints are inclusive."""
from __future__ import annotations

import numpy as np

FIELDS = ('stock','flag','balanced','small','uniform','reserved','dyadic','sqrt','exact')
LAYOUTS = ('fixed', 'rank', 'bitmap', 'index', 'adaptive')
_DYADIC = np.array([0, 1, 2, 4, 8, 16, 32, 64], dtype=np.int64)
# Conservative common bound covering 49*m+48 and all other bin arithmetic.
MAX_CAPACITY = (2**63 - 1 - 49) // 49


def _vector(v, n=None):
    a = np.asarray(v)
    if a.ndim != 1 or (n is not None and a.size != n):
        raise ValueError("expected aligned vectors")
    if a.size > 2_000_000:
        raise MemoryError("tick guard")
    if a.size and (a.dtype.kind not in 'iu' or
                   (a.dtype.kind == 'u' and int(a.max()) > 2**63 - 1)):
        raise TypeError("expected int64-compatible integers")
    return a.astype(np.int64, copy=False)


def _capacity(field, m):
    if field not in FIELDS:
        raise ValueError("unknown field")
    m = _vector(m)
    if m.size and (m.min() < 0 or m.max() > MAX_CAPACITY):
        raise ValueError("negative or unsafe capacity")
    return m


def bit_width(m):
    """w(m+1), exact through INT64_MAX by splitting above the float mantissa."""
    m = _vector(m)
    if m.size and m.min() < 0:
        raise ValueError("negative width argument")
    if m.size and m.max() > 2**53 - 1:
        high = m >> 32
        return np.where(high, 32 + np.frexp(high)[1],
                        np.frexp(m & 0xffffffff)[1]).astype(np.int64)
    return np.frexp(m)[1].astype(np.int64)


def _forward(field, m, d):
    if field == 'stock':
        return np.zeros_like(m)
    if field == 'exact':
        return d.copy()
    if field == 'flag':
        return (d > 0).astype(np.int64)
    if field == 'small':
        return (d >= np.minimum(m, 2)).astype(np.int64)
    if field in ('uniform', 'balanced'):
        bins = 8 if field == 'uniform' else 2
        return (bins * d) // (m + 1)
    if field == 'reserved':
        return np.where(d == 0, 0, 1 + 7 * (d - 1) // np.maximum(m, 1))
    if field == 'dyadic':
        return np.searchsorted(_DYADIC, d, side='right') - 1
    if field == 'sqrt':
        # The index counts satisfied left edges. Multiplication handles ties
        # exactly and also skips every coincident edge in an empty bin.
        position = 49 * (d - 1)
        result = (d > 0).astype(np.int64)
        for square in (1, 4, 9, 16, 25, 36):
            result += (position >= square * m)
        return result
    raise ValueError("unknown field")


def symbol(field, m, d):
    m = _capacity(field, m)
    d = _vector(d, m.size)
    if np.any(d < 0) or np.any(d > m):
        raise ValueError("turnover outside capacity")
    return _forward(field, m, d)


def invert(field, m, symbols):
    """Decode without d. Audit endpoints and immediate exterior via forward map."""
    m = _capacity(field, m)
    s = _vector(symbols, m.size)
    if np.any(s < 0) or np.any(s > (m if field == 'exact' else 7)):
        raise ValueError("symbol outside alphabet")
    if field == 'stock':
        if np.any(s):
            raise ValueError("stock takes the zero sentinel")
        return np.zeros_like(m), m.copy()
    if field == 'exact':
        return s.copy(), s.copy()
    if field in ('flag', 'small'):
        split = np.ones_like(m) if field == 'flag' else np.minimum(m, 2)
        lo = np.where(s == 0, 0, split)
        hi = np.where(s == 0, split - 1, m)
    elif field in ('uniform', 'balanced'):
        bins = 8 if field == 'uniform' else 2
        lo = (s * (m + 1) + bins - 1) // bins
        hi = ((s + 1) * (m + 1) - 1) // bins
    elif field == 'dyadic':
        lo = _DYADIC[s]
        hi = np.where(s == 7, m, np.minimum(m, _DYADIC[np.minimum(s+1, 7)] - 1))
    else:
        # Positive bins [1+ceil(m*a/h), 1+ceil(m*b/h)).
        a, b, h = (s - 1, s, 7) if field == 'reserved' else ((s-1)**2, s**2, 49)
        lo = np.where(s == 0, 0, 1 + (m * a + h - 1) // h)
        hi = (m * b + h - 1) // h
    if np.any(lo > hi) or np.any(hi > m) or np.any(lo < 0):
        raise ValueError("empty symbol preimage")
    if not (np.array_equal(_forward(field, m, lo), s) and
            np.array_equal(_forward(field, m, hi), s)):
        raise ValueError("unreachable symbol")
    # All nine maps are monotone. Equal endpoint values and strict changes
    # immediately outside suffice to verify the entire preimage independently.
    if (np.any((lo > 0) & (_forward(field, m, np.maximum(lo-1, 0)) >= s)) or
            np.any((hi < m) & (_forward(field, m, np.minimum(hi+1, m)) <= s))):
        raise ArithmeticError("inversion omitted a reachable endpoint")
    return lo, hi


def _tables():
    """For m >= 64 all quantized symbols are reachable with rank = symbol."""
    result = {}
    for field in FIELDS:
        if field in ('stock', 'exact'):
            continue
        n = np.empty(65, np.int64)
        ranks = np.full((65, 8), -1, np.int64)
        symbols = ranks.copy()
        for cap in range(65):
            d = np.arange(cap+1, dtype=np.int64)
            codes = np.unique(_forward(field, np.full_like(d, cap), d))
            n[cap] = codes.size
            ranks[cap, codes] = np.arange(codes.size)
            symbols[cap, :codes.size] = codes
        result[field] = (n, ranks, symbols)
    return result


_TABLE = _tables()


def _K(field, m):
    if field == 'stock':
        return np.ones_like(m)
    if field == 'exact':
        return m + 1
    return _TABLE[field][0][np.minimum(m, 64)]


def rank_info(field, m, symbols):
    m = _capacity(field, m)
    s = _vector(symbols, m.size)
    K = _K(field, m)
    if field in ('stock', 'exact'):
        if np.any(s < 0) or np.any(s >= K):
            raise ValueError("unreachable symbol")
        return s.copy(), K
    if np.any(s < 0) or np.any(s > 7):
        raise ValueError("invalid code")
    ranks = _TABLE[field][1][np.minimum(m, 64), s]
    if np.any(ranks < 0):
        raise ValueError("unreachable symbol")
    return ranks, K


def unrank(field, m, ranks):
    m = _capacity(field, m)
    r = _vector(ranks, m.size)
    if np.any(r < 0) or np.any(r >= _K(field, m)):
        raise ValueError("unreachable rank")
    if field in ('stock', 'exact'):
        return r.copy()
    return _TABLE[field][2][np.minimum(m, 64), r]


def pack(field, m, symbols, layout, days=None):
    from packing import encode
    return encode(field, m, symbols, layout, days)


def read(field, m, data, layout, days=None):
    from packing import decode
    return decode(field, m, data, layout, days)


def pack_costs(field, m, symbols, days, verify=True):
    from packing import costs
    return costs(field, m, symbols, days, verify)
