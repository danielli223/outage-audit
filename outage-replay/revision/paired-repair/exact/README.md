# Exact two-age checks on 18 complete grid histories

These are exploratory calculations selected **after** observing the 2024 replay. We used every case left open by the earlier shifted continuous-time test with stock, ages six and twelve hours, and trusted exposure for that start-year cohort. The six quarter-hour cases and twelve half-hour cases overlap in histories. Grids are separate experiments on the same records. No holdout, new year, independent field feed or estimate of future performance is implied.

## Findings

[All four optima per input](exact.csv) are certified by separate integer run assignments and exact matching dual prices. The [derivation](proof.md) gives the reduction, start and age conventions, and continuous construction. [Elapsed examples](elapsed.csv) give weighted seconds, except the recorded E_ms in weighted milliseconds. The [summary](results.txt) and [panel check](coverage.txt) retain both favorable and adverse outcomes.

| Minutes | Cases | Prior → exact summed sampled width, unit-ticks | New sampled labels | Opposite decisions using original sampled runs | Opposite after reassigning | Newly proved continuous acceptances |
|---|---:|---:|---:|---:|---:|---:|
| 15 | 6 | 55,677 → 31,223 | 0 | 4 | 5 | 1 |
| 30 | 12 | 35,343 → 20,158 | 0 | 10 | 11 | 1 |

Only one of the 36 original sampled endpoints was exact. The summed sampled widths fell 43.92% and 42.96% on the selected inputs. The largest single-case reductions as a share of sampled exposure were 0.673 and 0.615 percentage points. The only sampled abstention, K0103 at 15 minutes, has exact bounds [43,282, 43,401] for total sampled exposure 433,555. The exact shifted widths fell 11.77% and 5.67%. These comparisons do not measure average looseness over the 236 histories.

For continuous time, K0208 at 15 minutes has shifted upper 189,205 × 900 = 170,284,500 unit-seconds against 174,061,210.7 allowed. K0034 at 30 minutes has 31,988 × 1,800 = 57,578,400 against 57,594,186. In both cases the earlier sufficient upper bound was too high. The other 16 cases admit explicit opposite decisions under the same report and D. Of these, 14 already have opposites using the original sampled runs. Two more, K0218 at 15 and K0108 at 30, have opposites after reassignment. The fixed-run construction failing on these two would not alone rule out other timings.

Combining with the earlier certificates gives 75 accept, 156 reject, 5 ambiguous at 15 minutes and 72 accept, 153 reject, 11 ambiguous at 30. These outcomes cover 98.510459% and 97.206682% of continuous exposure respectively. This establishes the panel maxima of 231 and 225 sound decisions for these exact fields and conventions. The witnesses exploit anonymous integer reassignment and arbitrary amounts of exposure within gaps. They do not imply plausible operations under customer identity, population caps, linked restoration, episode count or other utility constraints. Continuous interval endpoints themselves need not be attainable.

## Read-only reproduction

Run from this directory in an extracted packet with the supplied directory structure. The checked environment was Python 3.11.11, NumPy 2.3.4 and Unix. Use assertions, nice priority at least 15, one numerical thread, more than 12 GiB free and a fresh scratch directory. The shared [resource guard](../../repair/age/limits.py) paces CPU to 32% of one core and checks the 640 MiB, 90 CPU-second and 300 elapsed-second limits. The original process also had an external serial scheduler and wall timeout. Run each command separately. No optimizer or raw source is needed to check the supplied witnesses.

```sh
work=$(mktemp -d)
nice -n 15 python3 -B verify.py fit-03 > "$work/exact.csv"
cmp "$work/exact.csv" exact.csv
nice -n 15 python3 -B clock.py pairs.json.gz > "$work/original.csv"
cmp "$work/original.csv" original.csv
nice -n 15 python3 -B clock.py pairs.json.gz fit-03 > "$work/elapsed.csv"
cmp "$work/elapsed.csv" elapsed.csv
nice -n 15 python3 -B summary.py "$work/exact.csv" "$work/elapsed.csv" > "$work/results.txt"
cmp "$work/results.txt" results.txt
nice -n 15 python3 -B audit.py > "$work/audit.txt"
cmp "$work/audit.txt" audit.txt
nice -n 15 python3 -B coverage.py > "$work/coverage.txt"
cmp "$work/coverage.txt" coverage.txt
```

[verify.py](verify.py) reconstructs every interval assignment from the three report arrays and the saved medium runs. It independently enumerates all admissible medium columns to test dual inequalities and objective equality in integers. [clock.py](clock.py) checks the five overlapping inputs from the earlier timing challenge and generates the complete elapsed histories algorithmically. [audit.py](audit.py) evaluates the earlier sufficient formulas directly, tests the supplied summaries and counts the fallback searches. [coverage.py](coverage.py) checks all archived fields against the 18 original run lists and merges decisions with the earlier [panel table](../../repair-7/continuous.csv).

## Optional optimization replay

With SciPy 1.16.3 and its HiGHS solver, use an unused output path. The original fit took 8.079 CPU seconds, 25.253 elapsed seconds and 169,672,704 bytes peak RSS. An initial unsplit attempt halted at the conservative memory guard after eight inputs. The final calculation splits only disjoint blocks, at most 4,999 columns per block here. Four components returned fractional relaxed solutions and required an integer search. All 72 optima have matching unit-denominator dual prices. A 1.25-second time limit applies to each solver call. A slow or different environment could time out, return another optimum or require a different integer candidate. The shipped certificates avoid this dependence. A failure to certify is inconclusive.

```sh
nice -n 15 python3 -B fit.py "$work/new-fit" > "$work/fit.txt"
nice -n 15 python3 -B verify.py "$work/new-fit" > "$work/rebuilt.csv"
cmp "$work/rebuilt.csv" exact.csv
```

The [candidate generator](joint.py) proposes prices and run weights. The [fit log](fit-03.txt) records the objective comparisons and machine-dependent resource usage. Each compressed JSON file in fit-03 has L and U for b and L_shift and U_shift for b+1 and b−1 respectively. Each record contains residual opt, total, sparse [tick,price] lists prefix and band, common denominator den, medium triples [start,excluded end,weight] and the number of integer retries. Each endpoint has its own witness. Solver choices can alter witness details without changing the exact optima.

## Inputs and provenance

Source interruption data are from Agência Nacional de Energia Elétrica, Brazil, under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The [decoder](../../repair/age/decode.py) reads the archived series in run-01. [Earlier totals](../../repair/age/refined.csv) and [previous cases](../../repair-6/cases.csv.gz) supply cross-checks. The [selection and continuous exposure](../../repair-7/continuous.csv) are unchanged.

The 2024 [projection](../transfer/extract.py) selected 42,378 anonymous sampled triples across the 18 cases. [pairs.json.gz](pairs.json.gz) contains sorted [first tick, excluded end tick, integer weight] triples, aggregated by both ceiling-rounded ticks after dropping empty intervals. The decompressed SHA-256 is f2403625ab318356a411541fc860097fe73380d39bf25d562ec912ba355c1214. The source SHA-256 is efc99645fb2a7d55f5ce2f6f2b080c83282a95a412b1667a8b50d1ef32b09819. No raw rows, original timestamps or mapping to actual groups are included. These checks validate compatibility and arithmetic conditional on the archived data. They cannot independently authenticate the source or verify a deployed age feed.
