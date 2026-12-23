# Checks for the two-age calculation

Run from this directory in an extracted copy that keeps the relative paths. Use Unix with Python 3.11 or later, assertions enabled and NumPy installed for the grid decoder. The checks read archived observations and integer certificates offline. They do not call an optimizer or fetch source records.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export MKL_NUM_THREADS=1 BLIS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
nice -n 15 python3 -B audit.py | diff - results-01.txt
nice -n 15 python3 -B visible.py | diff - visible-01.txt
nice -n 15 python3 -B grids.py | diff - grids-01.txt
```

Check that each script exits normally and the corresponding comparison is empty. Scripts use relative paths to `../paired-repair/exact/packet-files.json`, the listed files at paths relative to the package root, `../repair-7/continuous.csv`, `../repair/age/decode.py` and `../repair/age/run-01/series-*.zip`. Run the scripts separately. They include single-thread, scheduling, memory and elapsed-time checks for a small local run.

* `audit.py` reconstructs observations for the 18 selected grid cases, checks every eligible column against the signed prices, completes the integer runs with first-in first-out pairing of the oldest group and verifies four sampled extrema per case. It tests elapsed assignments and calculates spare time available below eight hours. The two totals over 236 histories use the earlier shifted bound columns as inputs.
* `visible.py` uses last-in first-out pairing. For each elapsed assignment it redistributes the time initially assigned to invisible episodes among visible runs. It first delays restoration up to the excluded grid tick and then advances onset no earlier than the previous tick plus one second or the start of the year. Each increase is capped at the time left to eight hours. Whole seconds are divided across integer multiplicities and checked for exact total, unchanged excess, support and sample times. Each of the 72 assignments uses zero invisible episodes after redistribution. This preserves the run count within each assignment. The two reassigned histories may have different counts. A positive fixed lower slack means that the original visible pairing forces rejection at the trusted total, independent of this construction.
* `grids.py` checks the stock and six- and twelve-hour counts at every aligned tick, with zero extension, and compares the trusted totals. Joint disclosure of these same aligned fields on this cohort adds no constraints to the finer continuous decision problem. Coarser-only ambiguities need not survive.

The observations are anonymous integer counts. The checks do not enforce customer identity, a common number of events, simultaneous population limits or common restoration times. The elapsed examples witness decisions. They do not optimize continuous excess.
