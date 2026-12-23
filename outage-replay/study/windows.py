"""Integer window calculations for anonymous interruption episodes.

Public inputs are one-dimensional int64 vectors, tick zero first. Every
assertion used by the calculation remains active under optimized Python.
"""
import numpy as np
from scipy.ndimage import minimum_filter1d, maximum_filter1d

I64 = (1 << 63) - 1
MAX_TICKS = 2_000_000
MAX_SPARSE = 1_000_000


def require(ok, message):
    if not ok:
        raise ValueError(message)


def vector(v):
    require(isinstance(v, np.ndarray) and v.ndim == 1 and v.dtype == np.int64,
            "expected an int64 vector")


def total(v):
    """Exact sum for nonnegative int64 values, widening before any risk."""
    if len(v) == 0:
        return 0
    if int(v.max()) * len(v) <= I64:
        return int(v.sum())
    return sum(map(int, v))


def checked_span(x):
    vector(x)
    require(0 < len(x) <= MAX_TICKS and x.min() >= 0, "invalid grid")
    # Same ceiling as the production projection for grid-only work.
    require(640 * len(x) <= 256 << 20, "grid working set exceeds 256 MiB")
    T = total(x)
    require(T <= I64, "exposure too large for int64 prefixes")
    return T


def trailing(v, b):
    """Sum of last b entries. Caller bounds nonnegative prefixes by I64."""
    z = v.cumsum(dtype=np.int64)
    if b < len(z):
        z[b:] -= z[:-b]
    return z


def extreme(v, b, largest=False):
    """Trailing minimum (or maximum) with prior zeros and no float loss."""
    require(isinstance(b, (int, np.integer)) and 1 <= b <= MAX_TICKS, "invalid window")
    b = int(b)
    if b > len(v):
        if largest:
            return np.maximum.accumulate(v)
        return np.zeros_like(v)
    if int(v.max(initial=0)) <= 1 << 53:
        func = maximum_filter1d if largest else minimum_filter1d
        return func(v, size=b, mode="constant", cval=0, origin=(b-1)//2)
    # A width-b window spans a suffix and a prefix in adjacent length-b
    # chunks. At chunk ends both are the entire chunk. No double staging.
    op = np.maximum if largest else np.minimum
    a = np.pad(v, (0, (-len(v)) % b)).reshape(-1, b)
    left = op.accumulate(a[:, ::-1], axis=1)[:, ::-1].reshape(-1)
    right = op.accumulate(a, axis=1).reshape(-1)[:len(v)]
    right[b-1:] = op(left[:len(v)-b+1], right[b-1:])
    if not largest:
        right[:b-1] = 0
    return right


def capacity(x):
    m = np.empty_like(x)
    m[0] = 0
    m[1:] = np.minimum(x[:-1], x[1:])
    return m


class Grid:
    """Reuse stock quantities for several messages and allowances."""
    def __init__(self, x):
        self.T = checked_span(x)
        self.x = x
        self.m = capacity(x)
        # Include any leading/trailing zeros in the nearest block. Both
        # exposures and starts are zero at these positions.
        self.cuts = np.flatnonzero((x > 0) & (self.m == 0))
        self.blocks = np.add.reduceat(x, self.cuts)

    def message(self, lo, hi):
        vector(lo)
        vector(hi)
        require(len(lo) == len(hi) == len(self.x) and
                np.all((0 <= lo) & (lo <= hi) & (hi <= self.m)), "invalid carry bounds")
        starts = self.x - lo
        return starts.cumsum(), hi, np.add.reduceat(starts, self.cuts)

    def endpoints(self, message, b):
        """Use rolling starts and bottleneck carries, matching B to lo."""
        require(isinstance(b, (int, np.integer)) and 1 <= b <= MAX_TICKS, "invalid allowance")
        b = int(b)
        prefix, hi, counts = message
        lower = self.x - prefix
        lower[b:] += prefix[:-b]
        np.maximum(lower, 0, out=lower)
        upper = extreme(hi, b)
        if int(counts.max(initial=0)) <= I64 // b:
            block = int(np.maximum(0, self.blocks - b * counts).sum())
        else:
            block = sum(max(0, int(mass)-b*int(k)) for mass, k in zip(self.blocks, counts))
        require(np.all(lower <= upper) and block <= int(lower.sum()), "block or sharp inequality")
        return lower, upper, block


def endpoints(x, lo, hi, b):
    """Single-window API. lo and hi are carry vectors, including tick 0."""
    grid = Grid(x)
    return grid.endpoints(grid.message(lo, hi), b)


def mixed_ticks(first, end, w, orders, x):
    """Sum by order before testing the 10% cutoff. Unknown orders supply
    exposure in x but never contribute a qualifying order.
    """
    for v in first, end, w:
        vector(v)
    checked_span(x)
    require(len(first) == len(end) == len(w) == len(orders), "order inputs disagree")
    require(640*len(x) + 448*len(w) <= 256 << 20, "order grid exceeds 256 MiB")
    require(np.all((first >= 0) & (first <= end) & (end <= len(x)) & (w > 0)),
            "invalid order row")
    require(total(w) <= I64, "order sum too large")
    names = {}
    code = np.fromiter((names.setdefault(name, len(names)) if name else -1
                        for name in orders), np.int64, count=len(w))
    known = (code >= 0) & (end > first)
    if len(names) < 2 or not known.any():
        return np.zeros(len(x), dtype=bool)
    # Sort all order events by (order,tick). Each order ends back at zero,
    # so a single prefix is sufficient for all orders.
    stride = len(x) + 1
    base = code[known] * stride
    times = np.concatenate((first[known]+base, end[known]+base))
    delta = np.concatenate((w[known], -w[known]))
    perm = np.argsort(times)
    times = times[perm]
    active = delta[perm].cumsum()
    require(active[-1] == 0 and active.min() >= 0, "unbalanced order events")
    live = (active[:-1] > 0) & (times[:-1] < times[1:])
    start = times[:-1][live] % stride
    stop = times[1:][live] % stride
    amount = active[:-1][live]
    require(np.all(start < stop), "order segment crossed a boundary")
    # Intervals contain one distinct order each, regardless of weight or
    # overlapping copies. Split the ragged index into bounded chunks.
    lengths = stop - start
    ends = lengths.cumsum()
    work = int(ends[-1]) if len(ends) else 0
    require(work <= 20_000_000, "order-tick work risk, preserve checkpoint")
    hits = np.zeros(len(x), dtype=np.int64)
    cutoff = x // 10 + (x % 10 != 0)
    for left in range(0, work, MAX_SPARSE):
        right = min(work, left+MAX_SPARSE)
        count = right - left
        require(640*len(x) + 448*len(w) + 80*count <= 256 << 20,
                "order work chunk exceeds 256 MiB")
        i = int(ends.searchsorted(left, side="right"))
        j = int(ends.searchsorted(right-1, side="right")) + 1
        sizes = lengths[i:j].copy()
        sizes[0] -= left - (int(ends[i-1]) if i else 0)
        sizes[-1] -= int(ends[j-1]) - right
        indices = np.repeat(np.arange(i, j), sizes)
        tick = np.arange(left, right) + (stop - ends)[indices]
        meets = amount[indices] >= cutoff[tick]
        hits += np.bincount(tick[meets], minlength=len(x))
    return (x > 0) & (hits >= 2)


def flag_identity(m, d, b, stock, flag):
    """Verify both structural predictions independently of aggregate gains."""
    positive = trailing(d > 0, b) > 0
    require(not np.any(flag[0][positive]), "positive flag with nonzero window lower")
    # Compare against the minimum among only flagged capacities.
    high = int(m.max()) + 1
    require(high <= I64, "flag sentinel overflow")
    at_min = positive & (extreme(np.where(d > 0, m, high), b) == stock[1])
    # Padding can supply an artificial zero to both minima at early ticks.
    at_min[:b-1] = False
    require(np.array_equal(stock[1] - flag[1], at_min), "flag upper identity failed")
    return positive


def contributions(x, m, d, mixed, b, stock, flag, exact):
    """Absolute mass at each endpoint. 'width' counts slack, not D."""
    positive = flag_identity(m, d, b, stock, flag)
    up = np.zeros(len(x), dtype=bool)
    down = np.zeros_like(up)
    up[1:] = x[1:] > x[:-1]
    down[1:] = x[1:] < x[:-1]
    both = (trailing(up, b) > 0) & (trailing(down, b) > 0)
    width = exact[1] - exact[0]
    slack = width > 0
    mixed_mass = trailing(x * mixed, b+1)
    mass = trailing(x, b+1)
    demanding = slack & (mixed_mass >= mass - mixed_mass)
    def split(increment):
        require(increment.min() >= 0, "negative flag increment")
        return dict(total=int(increment.sum()), positive=int(increment[positive].sum()),
                    both=int(increment[both].sum()), slack=int(increment[slack].sum()),
                    demand=int(increment[demanding].sum()),
                    width=int(width[demanding & (increment > 0)].sum()))
    return dict(lower=split(flag[0]-stock[0]), upper=split(stock[1]-flag[1]))


def witness(x, carry, keep_youngest):
    """Construct weighted anonymous runs as (first, excluded end, weight).

    A single ordering works for all allowances. End runs before admitting
    starts at each tick. Neither order needs event identifiers or unit rows.
    """
    from collections import deque
    checked_span(x)
    vector(carry)
    require(len(carry) == len(x) and np.all((0 <= carry) & (carry <= capacity(x))),
            "invalid witness carries")
    starts = np.append(x-carry, np.int64(0))
    ends = np.empty_like(starts)
    ends[0] = 0
    ends[1:-1] = x[:-1]-carry[1:]
    ends[-1] = x[-1]
    # Each emitted run either exhausts a start or completes an end event.
    bound = int(np.count_nonzero(starts) + np.count_nonzero(ends))
    require(len(x)*320+bound*192 <= 256 << 20, "witness allocation risk")
    records = np.empty((bound, 3), dtype=np.int64)
    active = deque()
    i = 0
    for t in np.flatnonzero((starts > 0) | (ends > 0)):
        need = int(ends[t])
        while need:
            first, available = active.popleft() if keep_youngest else active.pop()
            amount = min(need, available)
            records[i] = first, t, amount
            i += 1
            need -= amount
            if amount < available:
                put = active.appendleft if keep_youngest else active.append
                put((first, available-amount))
        if starts[t]:
            active.append((int(t), int(starts[t])))
    require(not active and not np.any(records[:i, 0] >= records[:i, 1]), "witness closure")
    first, end, w = records[:i].T
    np.subtract.at(starts, first, w)
    np.subtract.at(ends, end, w)
    require(not np.any(starts) and not np.any(ends), "witness flow mismatch")
    return records[:i]
