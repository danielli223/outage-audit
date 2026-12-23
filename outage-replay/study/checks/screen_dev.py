"""Synthetic implementation checks only. No source data or identifiers."""
import json
import os
from pathlib import Path
import sys

for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
            "MKL_NUM_THREADS", "BLIS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pyarrow as pa
pa.set_cpu_count(1)
pa.set_io_thread_count(1)
import pandas as pd

import screen
import windows

STEP = 900_000
SPAN = 366 * screen.DAY


def case(rows, **options):
    data = pd.DataFrame(rows, columns=("s", "e", "w", "order"))
    out = screen.analyze(data, 2024, **options)
    json.dumps(out, allow_nan=False)
    return out


def expect_refusal(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("guard did not fire")


def fixed():
    assert case([], full=True)["T"] == 0
    phase = STEP // 2
    shifted = case([(0, phase, 7, ""), (0, phase+1, 3, "a"),
                    (phase, phase+STEP, 1, "b")], phase_ms=phase)
    assert (shifted["T"], shifted["invisible"], shifted["invisible_C"]) == (4, 1, 7*phase)
    assert shifted["mixed_T"] == 4 and shifted["overlap_T"] == 4
    # Leap day and the last day of the same leap year are both visible.
    leap = [(i*screen.DAY, i*screen.DAY+1, 1, "") for i in (0, 59, 365)]
    d = case(leap)
    assert d["T"] == 3 and d["n"] == d["J"] == 35136
    # A single unit can first appear at J, but no new units can enter later.
    tail = [(SPAN-1, SPAN+40*STEP, 1, "q")]
    restricted = case(tail, full=True)
    relaxed = case(tail, relaxed=True)
    assert restricted["tail_T"] == restricted["T"] == 40
    assert restricted["M"] == 0 and restricted["forced"] == relaxed["M"] == 39
    assert restricted["bounds"]["stock"]["8"] == [8, 8, 8]
    assert relaxed["bounds"]["stock"]["8"] == [0, 8, 0]
    assert restricted["costs"]["flag"]["whole"]["fixed"] == 0
    assert relaxed["costs"]["flag"]["whole"]["fixed"] == 5
    # The first following January tick itself is chargeable, even after a shift.
    later = [(SPAN-STEP, SPAN+STEP, 5, "a"), (SPAN-1, SPAN+2*STEP, 1, "b")]
    test = case(later, phase_ms=phase, full=True)
    assert (test["M"], test["forced"], test["tail_T"]) == (1, 1, 7)
    example = [(0, 40*STEP, 50, "a"), (0, 40*STEP, 50, "b"),
               (20*STEP, 21*STEP, 1, "c")]
    d = case(example, full=True)
    assert d["T"] == 4001 and d["bounds"]["flag"]["8"] == [792, 800, 769]
    assert d["age"]["tight"] == [800, 800]
    assert d["local"]["lower"] == dict(total=792, positive=0, both=792,
                                         slack=792, demand=792, width=8)
    cuts = [(0, 40, 40), (0, 10, 30), (0, 30, 30), (10, 40, 30), (30, 40, 30)]
    d = case([(s*STEP, e*STEP, w, str(i)) for i, (s,e,w) in enumerate(cuts)], full=True)
    assert d["T"] == 4000 and d["bounds"]["exact"]["8"] == [320, 560, 0]
    assert d["witness"]["lower"]["excess"]["8"] == 320
    assert d["witness"]["upper"]["excess"]["8"] == 560
    assert d["local"]["upper"]["demand"] == 8 and d["local"]["upper"]["width"] == 240
    # Flag at a tied minimum turns an abstention into an acceptance.
    # 36 ticks, capacity 10. Stock upper 40/360, flag upper 36/360.
    accepted = case([(0, 36*STEP, 9, "a"), (0, 18*STEP, 1, "b"),
                     (18*STEP, 36*STEP, 1, "c")])
    assert accepted["bounds"]["stock"]["8"][1] == 40
    assert accepted["bounds"]["flag"]["8"][1] == 36
    assert accepted["local"]["upper"]["total"] == 4
    assert accepted["local"]["upper"]["positive"] == 4
    # Widen continuous products and force the non-double minimum path.
    big = (1 << 53) + 11
    d = case([(0, 36*STEP, big, "x")])
    assert d["T"] == 36*big and d["C"] == 36*STEP*big
    assert d["bounds"]["flag"]["8"] == [4*big]*3
    assert d["P"]["8"] == d["age"]["sums"]["8"] == 4*big
    expect_refusal(case, [(0, 1024*STEP, big, "")])
    expect_refusal(case, [(0, windows.I64, 1, "")])
    expect_refusal(case, [(SPAN, SPAN+1, 1, "")])
    expect_refusal(screen.decode, "exact", np.array([1,1,2]), 1, [0])
    print("Calendar, age, paired and continuous totals, forced tails, both directions, "
          "P27, witness, widened products and rejection guards passed.")


def vectors():
    rng = np.random.default_rng(23941)
    for i in range(25):
        v = rng.integers(0, 101, size=31)
        if i % 2:
            v += (1 << 53) + 3
        for b in (1, 2, 3, 4, 8, 11, 31, 32):
            head = [0]*(b-1) + list(map(int, v))
            for largest, fn in ((False, min), (True, max)):
                got = windows.extreme(v, b, largest)
                assert got.tolist() == [fn(head[j:j+b]) for j in range(len(v))]
    old = windows.MAX_SPARSE
    try:
        # Exercise segment and chunk boundaries, including a row straddling
        # several chunks and multiple rows of the same order at the cutoff.
        windows.MAX_SPARSE = 7
        for _ in range(40):
            first = rng.integers(0, 20, size=24)
            end = np.minimum(21, first+rng.integers(1, 16, size=24))
            w = rng.integers(1, 150, size=24)
            names = rng.choice(["","a","b","c","d","e"], size=24)
            x, expected = [], []
            for t in range(21):
                mass = {}
                for a, z, wt, name in zip(first, end, w, names):
                    if a <= t < z:
                        mass[name] = mass.get(name, 0) + int(wt)
                x.append(sum(mass.values()))
                expected.append(sum(1 for k,v in mass.items() if k and 10*v >= x[-1]) >= 2)
            assert windows.mixed_ticks(first, end, w, names, np.array(x)).tolist() == expected
    finally:
        windows.MAX_SPARSE = old
    print("400 integer rolling extrema and 40 mixed-order histories passed.")


if __name__ == "__main__":
    assert __debug__
    fixed()
    vectors()
