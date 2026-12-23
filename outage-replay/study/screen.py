"""Single-group evaluation of the frozen backup-duration screen."""
from datetime import date
from operator import index

import numpy as np

from fields import FIELDS, bit_width, invert, pack_costs, symbol
from windows import (Grid, I64, MAX_TICKS, contributions, extreme,
                     flag_identity, mixed_ticks, require, total, vector, witness)

HOUR = 3_600_000
DAY = 24 * HOUR
HOURS = (2, 4, 8, 12, 24)
LEVELS = (5, 10, 20)
AGE_HOURS = (1, 3, 6, 8, 12, 24, 48)


def indices(v, step, phase):
    """First tick at or after each valid relative millisecond offset."""
    vector(v)
    step, phase = index(step), index(phase)
    require(0 <= phase < step <= DAY and np.all(v >= 0), "invalid tick coordinates")
    # For a valid v, phase-v never reaches INT64_MIN, unlike v+step-1.
    return np.maximum(0, -((phase-v) // step))


def verdict(L, U, T, p=10):
    L, U, T, p = map(index, (L, U, T, p))
    require(0 <= L <= U <= T and 0 <= p <= 100, "invalid interval or threshold")
    if T == 0:
        return None
    if 100 * U <= p * T:
        return "accept"
    return "reject" if 100 * L > p * T else "abstain"


def _check(L, U, T, P, levels):
    require(0 <= L <= P <= U <= T, "interval missed paired excess")
    for p in levels:
        v = verdict(L, U, T, p)
        if v in ("accept", "reject"):
            require((v == "accept") == (100 * P <= p * T), "false certificate")


def _support(grid, J, relaxed):
    J = index(J)
    require(J >= 0, "negative first next-year tick")
    eligible = grid.m > 0
    if not relaxed:
        require(np.array_equal(grid.x[J+1:], grid.m[J+1:]), "stock increased after J")
        eligible[J+1:] = False
    return np.flatnonzero(eligible)


def _decode(field, m, eligible, symbols):
    cap = m[eligible]
    minimum, maximum = invert(field, cap, symbols)
    lo, hi = m.copy(), m.copy()
    lo[eligible] = cap - maximum
    hi[eligible] = cap - minimum
    return lo, hi


def decode(field, x, J, symbols, relaxed=False):
    """Receiver API. Only eligible positions take symbols, including the
    stock zero sentinel. No actual start or carry information is used.
    """
    grid = Grid(x)
    return _decode(field, grid.m, _support(grid, J, relaxed), symbols)


def _column(frame, name):
    if len(frame) == 0:
        return np.empty(0, dtype=np.int64)
    a = frame[name].to_numpy(copy=False)
    vector(a)
    return a


def _mass(values, w, weight):
    """Nonnegative weighted sum. Widen before multiplying, not afterward."""
    if int(values.max(initial=0)) * weight <= I64:
        return int((values*w).sum())
    return sum(int(v) * int(u) for v, u in zip(values, w))


def _flow(n, ticks, w):
    out = np.zeros(n+1, dtype=np.int64)
    np.add.at(out, ticks, w)
    return out


def _profile(n, first, end, w, b):
    eligible = (end-first) > b
    z = _flow(n, first[eligible]+b, w[eligible])
    np.subtract.at(z, end[eligible], w[eligible])
    np.cumsum(z, out=z)
    require(z[-1] == 0 and z.min() >= 0, "age profile imbalance")
    return z[:-1]


def _age(series, T, P, ticks, x, per_day):
    sums = {str(h): int(counts.sum()) for h, counts in series.items()}
    a, c, e, f = (sums[str(h)] for h in (3, 6, 12, 24))
    require(sums["8"] == P, "age did not recover paired total")
    basic = [e, c]
    convex = [max(e, -((2*a-5*c)//3), -((f-4*e)//3)), (2*c+e)//3]
    future = extreme(series[12][::-1], 4*ticks+1, largest=True)[::-1]
    past = extreme(series[6], 2*ticks+1)
    require(np.all((future <= series[8]) & (series[8] <= past)), "local age miss")
    tight = [max(convex[0], int(future.sum())), min(convex[1], int(past.sum()))]
    for pair in (basic, convex, tight):
        _check(*pair, T, P, (10,))
    widths = bit_width(x)
    daily = np.add.reduceat(widths, np.arange(0, len(x), per_day))
    costs = {name: dict(whole=(int(daily.sum())*k+7)//8,
                        daily=int(((daily*k+7)//8).sum()))
             for name, k in (("bands", 6), ("tail", 1))}
    return dict(basic=basic, convex=convex, tight=tight, sums=sums), costs


def _menu_costs(T, n):
    width = T.bit_length()
    bits = dict(paired_bit=1, tri_bits=2, paired_total=width, exact_pair=2*width,
                paired_menu=15, tri_menu=30, paired_totals=5*width, exact_pairs=10*width,
                histogram=n*width)
    return {key: (value+7)//8 if T else 0 for key, value in bits.items()}


def _sample(frame, year, step, phase):
    span = (date(year+1,1,1)-date(year,1,1)).days * DAY
    J = -((phase-span)//step)
    require(len(frame)*448 + 640*J <= 256 << 20, "initial projection exceeds 256 MiB")
    s, e, w = (_column(frame, name) for name in ("s", "e", "w"))
    require(np.all((s >= 0) & (s < span) & (e > s) & (w > 0)), "invalid screened row")
    weight = total(w)
    require(weight <= I64, "event weight exceeds int64")
    first, end = indices(s, step, phase), indices(e, step, phase)
    require(np.all((first <= J) & (first <= end)), "cohort or index violation")
    visible = first < end
    n = max(J, int(end[visible].max(initial=0)))
    require(n <= MAX_TICKS and len(frame)*448 + 640*n <= 256 << 20,
            "projection exceeds tick or memory ceiling")
    length = e - s
    beyond = np.maximum(0, length-8*HOUR)
    invisible = ~visible
    info = dict(rows=len(frame), n=n, J=J,
                C=_mass(length, w, weight), E=_mass(beyond, w, weight),
                invisible=int(invisible.sum()),
                invisible_C=_mass(length[invisible], w[invisible], weight),
                invisible_E=_mass(beyond[invisible], w[invisible], weight))
    first, end, w = first[visible], end[visible], w[visible]
    orders = frame["order"].to_numpy(copy=False)[visible] if len(frame) else ()
    require(all(isinstance(o, str) and o.strip() == o for o in orders), "unclean order")
    starts, ends = _flow(n, first, w), _flow(n, end, w)
    x = (starts-ends).cumsum()
    require(x[-1] == starts[-1] == 0 and not np.any(starts[J+1:]), "lost or late starts")
    x = x[:-1]
    r = x - starts[:-1]
    require(r[0] == 0 and np.array_equal(r[1:], x[:-1]-ends[1:n]) and
            ends[n] == x[-1] and np.all(r >= 0), "sampled carry reconciliation")
    grid = Grid(x)
    require(grid.T == _mass(end-first, w, weight), "exposure reconciliation")
    require(np.all(r <= grid.m) and np.array_equal(r[J+1:], x[J+1:]), "forced tail failed")
    info["T"] = grid.T
    info["sampled_starts"] = int(starts.sum())
    require(info["sampled_starts"] == int(w.sum()) == int(ends.sum()),
            "sampled starts reconciliation")
    row_count = _flow(n, first, 1)
    np.subtract.at(row_count, end, 1)
    np.cumsum(row_count, out=row_count)
    require(row_count[-1] == 0 and np.array_equal(row_count[:-1] > 0, x > 0),
            "active row count reconciliation")
    overlap = row_count[:-1] >= 2
    mixed = mixed_ticks(first, end, w, orders, x)
    require(not np.any(mixed & ~overlap), "mixed orders without overlap")
    info.update(overlap_T=int(x[overlap].sum()), mixed_T=int(x[mixed].sum()))
    return info, grid, r, first, end, w, overlap, mixed


def analyze(frame, year, step_minutes=15, phase_ms=0, full=False, relaxed=False):
    """One validated group. A zero denominator has no decision or share."""
    year, step_minutes, phase_ms = map(index, (year, step_minutes, phase_ms))
    step = step_minutes * 60_000
    require(step_minutes in (5, 15, 30, 60) and 0 <= phase_ms < step, "invalid cadence")
    ticks = HOUR // step
    per_day = 24 * ticks
    info, grid, r, first, end, w, overlap, mixed = _sample(frame, year, step, phase_ms)
    n, T, x, m = info["n"], grid.T, grid.x, grid.m
    J = info["J"]
    d = m-r
    eligible = _support(grid, J, relaxed)
    cap, actual, days = m[eligible], d[eligible], eligible // per_day
    require(np.count_nonzero(actual) == np.count_nonzero(d), "hidden ineligible turnover")
    info.update(M=len(eligible), q=int(np.count_nonzero(actual)),
                forced=int(np.count_nonzero(m[J+1:])) if not relaxed else 0,
                tail_T=int(x[J:].sum()), peak=int(x.max()))
    hours = HOURS if full else (8,)
    levels = LEVELS if full else (10,)
    age_enabled = step_minutes in (15, 30)
    need = sorted(set(hours).union(AGE_HOURS if age_enabled else ()))
    active, paired = {}, {}
    previous = x
    for h in need:
        b = h*ticks
        counts = _profile(n, first, end, w, b)
        require(np.all(counts <= previous), "age monotonicity")
        previous = counts
        value = _mass(np.maximum(0, end-first-b), w, info["sampled_starts"])
        require(value == int(counts.sum()), "aligned age total differs from row excess")
        if h in hours:
            paired[str(h)] = value
        active[h] = counts
    info.update(P=paired, overlap_P=int(active[8][overlap].sum()),
                age={}, age_costs={}, menu_costs=_menu_costs(T, n) if full else {})
    if age_enabled:
        info["age"], info["age_costs"] = _age({h:active[h] for h in AGE_HOURS},
                                               T, paired["8"], ticks, x, per_day)
    bounds, costs, points = {}, {}, {str(h): dict(mid2={}) for h in hours}
    saved = {}
    net = grid.message(m, m)
    # Stock and exact are needed for windowwise nesting checks on every report.
    for field in ("stock", "exact", "flag", *(f for f in FIELDS if f not in ("stock", "exact", "flag"))):
        symbols = symbol(field, cap, actual)
        lo, hi = _decode(field, m, eligible, symbols)
        require(np.all((lo <= r) & (r <= hi)), "symbol excludes actual carry")
        if field == "exact":
            require(np.array_equal(lo, r) and np.array_equal(hi, r), "incorrect exact receiver")
        if field == "stock":
            require(np.array_equal(hi, m) and not np.any(lo[eligible]), "incorrect stock receiver")
        if field == "flag":
            require(np.array_equal(hi, m-(d > 0)) and np.array_equal(lo, m*(d == 0)),
                    "incorrect flag receiver")
        if full or relaxed:
            costs[field] = pack_costs(field, cap, symbols, days, verify=True)
        msg = grid.message(lo, hi)
        result = {}
        previous_pair = (x, x, T)
        for h in hours:
            b = h*ticks
            label = str(h)
            low, high, B = entry = grid.endpoints(msg, b)
            L, U = int(low.sum()), int(high.sum())
            require(np.all((low <= active[h]) & (active[h] <= high)), "local paired miss")
            require(np.all((low <= previous_pair[0]) & (high <= previous_pair[1]))
                    and B <= previous_pair[2], "allowance monotonicity")
            previous_pair = entry
            _check(L, U, T, paired[label], levels)
            _check(B, U, T, paired[label], levels)
            result[label] = [L, U, B]
            point = points[label]
            point["mid2"][field] = L+U
            if field in ("stock", "exact"):
                saved[field, h] = entry
            if field == "stock":
                # All-m carries. Keep youngest first for the lower point
                # and oldest first for the upper (the stock upper itself).
                young = grid.endpoints(net, b)[0]
                require(np.all((low <= young) & (young <= high)), "net estimate outside stock")
                point.update(net_young=int(young.sum()), net_old=U)
                if relaxed:
                    require(L == 0, "relaxed stock lower must vanish")
                continue
            stock = saved["stock", h]
            exact = saved["exact", h]
            require(np.all((stock[0] <= low) & (low <= exact[0]) &
                           (exact[1] <= high) & (high <= stock[1])) and
                    stock[2] <= B <= exact[2], "field nesting")
            if field == "exact":
                point.update(exact_low=L, exact_high=U)
            if field == "flag":
                if h == 8:
                    local = contributions(x, m, d, mixed, b, stock, entry, exact)
                    lower, upper = local["lower"], local["upper"]
                    sl, su, _ = bounds["stock"]["8"]
                    require(lower["total"] == L-sl and upper["total"] == su-U,
                            "local mass reconciliation")
                    _check(sl+lower["demand"], su-upper["demand"], T, paired[label], levels)
                    _check(L-lower["demand"], U+upper["demand"], T, paired[label], levels)
                    info["local"] = local
                else:
                    flag_identity(m, d, b, stock, entry)
        bounds[field] = result
    # Construct both ordered histories for each primary-grid ambiguity,
    # including ambiguities away from the primary allowance or threshold.
    info["witness"] = {}
    if full and any(verdict(L, U, T, p) == "abstain"
                    for L, U, _ in bounds["exact"].values() for p in levels):
        for side, name in enumerate(("lower", "upper")):
            runs = witness(x, r, keep_youngest=(side == 0))
            start, stop, weight = runs.T
            require(np.all(start <= J), "witness proposed an impossible start")
            excess = {}
            for h in hours:
                profile = _profile(n, start, stop, weight, h*ticks)
                require(np.array_equal(profile, saved["exact", h][side]),
                        "ordered witness missed an exact endpoint")
                excess[str(h)] = int(profile.sum())
            info["witness"][name] = dict(runs=len(runs), excess=excess)
    info.update(bounds=bounds, points=points, costs=costs)
    return info
