"""Exhaustive four-tick unit test. Run with python3 -B code/oracle.py [--check-pilot].

Episodes are half-open [start, stop). A boundary vector has length len(x)
and starts with zero, so edge t is the boundary INTO tick t. The default
check uses only the standard library and never imports the pilot.
"""
import argparse
from collections import Counter
from itertools import combinations_with_replacement, product


def multisets(x):
    """Enumerate unlabeled episodes once each, without a continuation rule."""
    def extend(start, remaining, episodes):
        if start == len(x):
            yield episodes
            return
        # All uncovered units here must start now. Sort their stops to
        # avoid permuting episodes that start at the same tick.
        for stops in combinations_with_replacement(range(start + 1, len(x) + 1),
                                                   remaining[start]):
            left = list(remaining)
            for stop in stops:
                for tick in range(start, stop):
                    left[tick] -= 1
            if min(left) >= 0:
                yield from extend(start + 1, left,
                                  episodes + tuple((start, z) for z in stops))
    yield from extend(0, x, ())


def observe(episodes, n):
    r = tuple(sum(start < t < stop for start, stop in episodes) for t in range(n))
    excess = tuple(sum(max(stop - start - b, 0) for start, stop in episodes)
                   for b in range(1, n + 1))
    return r, excess


def witness(x, r, oldest_first):
    """Return an episode multiset by ending either the oldest or youngest."""
    active, done = [], []
    for t, count in enumerate(x):
        active.sort(reverse=oldest_first)  # survivors first
        done.extend((start, t) for start in active[r[t]:])
        active = active[:r[t]] + [t] * (count - r[t])
    return tuple(sorted(done + [(start, len(x)) for start in active]))


def proposed(x, lo, hi, b):
    low = high = 0
    for t in range(b, len(x)):
        low += max(0, sum(lo[t-b+1:t+1]) - sum(x[t-b+1:t]))
        high += min(hi[t-b+1:t+1])
    return low, high


def require(ok, *details):
    if not ok:
        raise AssertionError(details)


def check_policies(policy_intervals, x, r, cap, counts):
    import numpy as np
    reports = policy_intervals(np.array(x), np.array(r))
    require(bool(reports), "no reports", x, r)
    for name, (lo, hi) in reports.items():
        require(len(lo) == len(hi) == len(x), "shape", name, x, r)
        for t, (a, y, z, m) in enumerate(zip(lo, r, hi, cap)):
            require(0 <= a <= y <= z <= m and int(a) == a and int(z) == z,
                    "invalid interval", name, x, r, t, a, z)
        counts["policy_vectors"] += 1
    return reports


def check_pilot_case(pilot, x, lo, hi, b, target, counts):
    import numpy as np
    args = np.array(x), np.array(lo), np.array(hi)
    got = tuple(pilot.bounds(*args, b))
    require(got == target, "pilot.bounds", x, lo, hi, b, target, got)
    counts["pilot_bounds"] += 1
    if lo == hi:
        block = pilot.block_lower(args[0], args[1], b)
        require(0 <= block <= target[0], "block_lower", x, lo, b, target, block)
        counts["exact_block_checks"] += 1


def check_bins(policy_intervals, counts):
    # One independent nonzero boundary per triple. Include capacities above
    # the size of an eight-symbol alphabet and uneven bin divisions.
    x, r, cap = [], [], []
    for m in (0, 1, 2, 7, 8, 9, 15, 16, 17, 63, 64, 65, 127, 128, 129, 255):
        for y in range(m + 1):
            x.extend((0, m, m))
            r.extend((0, 0, y))
            cap.extend((0, 0, m))
    reports = check_policies(policy_intervals, x, r, cap, counts)
    for name, (lo, hi) in reports.items():
        codes = {}
        for t in range(2, len(x), 3):
            codes.setdefault(cap[t], []).append((int(lo[t]), int(hi[t])))
        for m, table in codes.items():
            for a, z in set(table):
                require(all(table[y] == (a, z) for y in range(a, z + 1)),
                        "inconsistent bins", name, m, table)
            counts["capacity_partitions"] += 1
        print(f"  {name} maximum distinct bins across tested capacities = "
              f"{max(len(set(table)) for table in codes.values())}")


def run(pilot=None):
    c = Counter()
    n = 4
    for x in product(range(3), repeat=n):
        c["stocks"] += 1
        cap = (0,) + tuple(map(min, x, x[1:]))
        rows = [(episodes, *observe(episodes, n)) for episodes in multisets(x)]
        require(len({e for e, _, _ in rows}) == len(rows), "duplicate multiset", x)
        c["multisets"] += len(rows)
        choices = [tuple(combinations_with_replacement(range(m + 1), 2)) for m in cap]
        for intervals in product(*choices):
            lo, hi = zip(*intervals)
            feasible = {e: v for e, r, v in rows
                        if all(a <= y <= z for a, y, z in zip(lo, r, hi))}
            require(feasible, "empty", x, intervals)
            c["reports"] += 1
            c["feasible_pairs"] += len(feasible)
            if lo == hi:
                c["exact_reports"] += 1
                if pilot is not None:
                    check_policies(pilot.policy_intervals, x, lo, cap, c)
            for b, values in enumerate(zip(*feasible.values()), 1):
                target = min(values), max(values)
                got = proposed(x, lo, hi, b)
                require(got == target, "formula", x, intervals, b, target, got)
                c["report_horizons"] += 1
                c["positive_width"] += int(target[0] < target[1])
                if pilot is not None:
                    check_pilot_case(pilot, x, lo, hi, b, target, c)
            for oldest, endpoint, extremum in ((True, lo, min), (False, hi, max)):
                expected = tuple(map(extremum, zip(*feasible.values())))
                e = witness(x, endpoint, oldest)
                require(feasible.get(e) == expected and observe(e, n)[0] == endpoint,
                        "simultaneous witness", x, intervals, oldest, expected, e)
                c["common_witnesses"] += 1
    if pilot is not None:
        check_bins(pilot.policy_intervals, c)
    return c


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-pilot", action="store_true",
                        help="also test adjacent pilot.py with integer numpy arrays")
    args = parser.parse_args()
    pilot = None
    if args.check_pilot:
        import pilot
    counts = run(pilot)
    print("Exhaustive four-tick check, stocks in {0,1,2}, b in {1,2,3,4}.")
    print("Each edge independently allows every integer interval within capacity.")
    print("Feasible pairs count (report, episode multiset) combinations.")
    print("Each report has two witness checks, one per endpoint across all b.")
    for key, value in counts.items():
        print(f"{key} = {value}")
    print(f"pilot_checked = {args.check_pilot}")
    print("failures = 0")
