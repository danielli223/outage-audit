# Exploratory decision and estimation alternatives

These follow-ups use the already inspected 236 histories. **No out-of-sample validation** occurred. The 15- and 30-minute grids observe the same records with different sampled targets. The hourly check reuses the same histories. The original plan, calculations and findings remain unchanged. None of these comparisons estimates performance on another year or region.

## Which 213 decisions?

Keep each field's guaranteed decisions, then fill to 213 in decreasing order of absolute distance of the estimated share from 10%. Use anonymous key to break ties. There were no ties at the quota boundary. The methods answer equal counts and can leave different histories open. See [point estimates and quotas](run-01/point-summary.csv), [ranked individual records](run-01/point-detail.csv) and [direct readback](audit-01.txt).

| Information and rule | Sampled errors at 213 | False accepts at 236 | False rejects at 236 | Mean absolute share error, pp, at 236 |
|---|---:|---:|---:|---:|
| Stock midpoint | 35 | 44 | 0 | 6.61 |
| Stock, assume net flows and uniform survival | 0 | 1 | 3 | 0.80 |
| Stock, independent uniform carries and uniform survival | 140 | 158 | 0 | 17.24 |
| Stock, lag correlation within stock bounds | 44 | 53 | 3 | 5.85 |
| Flag midpoint | 0 | 1 | 1 | 1.82 |
| Flag, independent uniform carries and uniform survival | 27 | 37 | 0 | 4.42 |
| Reserved midpoint | 0 | 0 | 2 | 1.03 |
| Exact midpoint | 0 | 0 | 4 | 0.61 |
| Exact, uniform survival | 0 | 2 | 1 | 0.83 |
| Exact, favor previous survivors | 0 | 0 | 3 | 0.61 |
| Exact, favor new arrivals | 1 | 3 | 1 | 1.05 |

At 15 minutes, 207 of 213 flag-midpoint answers and 212 exact-midpoint answers overlap the net-flow uniform stock rule's answers. Stock, flag, reserved and exact still require 160, 70, 48 and 29 guesses respectively. An admissible opposing history can make each such guess wrong simultaneously, including all 160 stock guesses. Flag midpoint errors at quota rose to one at 30 minutes and two at 60 minutes. Reserved and exact midpoints made none at quota on any of the five grids. These are panel comparisons. Neither realized loss, acquisition cost nor deployment demand is observed.

## Model assumptions

Uniformly choose the continuing units without replacement at each boundary. Conditional on the count sequence, expected old units at t equal x(t−b) times the product of r(j)/x(j−1) from t−b+1 to t. Empty previous stock gives zero. We compute this expectation directly. For the net-flow stock rule set r=m, the maximum possible carry. A different stock or flag model draws admissible integer carries independently and uniformly. The same product uses their means because the draws are independent. These assumptions change the estimates substantially.

The two duration-dependent models retain as many or as few of the previous tick's already-continuing units as possible before breaking ties uniformly. Their surviving older count at j is respectively min(r(j),r(j−1)) or max(0,r(j)−[x(j−1)−r(j−1)]). For b≥2 apply the same product to the stock of previous survivors, its older count and lag b−1. The preference distinguishes one-tick arrivals from earlier entrants. Neither policy requires a fitted duration distribution.

The stock autocorrelation diagnostic divides the centered lag-b cross-product by the full centered sum of squares, using one mean over the full grid including zero ticks. At 15 minutes the unrestricted ratio made 57 sampled errors at full coverage. Projecting it into the stock share interval gave 56 and ensured consistency with stock certificates. The raw ratio receives no quota result because it can contradict certified decisions. This is a diagnostic inspired by queueing precedents, including [Goldenshluger](https://arxiv.org/pdf/1508.00076), [anonymous matching](https://arxiv.org/pdf/1006.1674) and [convex ordering](https://doi.org/10.1287/opre.25.5.879). Our panel does not establish stationary Poisson arrivals or independent unit durations. No externally calibrated forecast was available among the authorized files. No training or external data retrieval was used.

## Continuous decisions require different evidence

With a trusted full-cohort continuous exposure D in tick units, an episode occupying k ticks lasts between max(0,k−1) and k+1 ticks. For b≥2 the continuous excess lies between sampled L(b+1) and U(b−1). Invisible episodes contribute to D but not to excess. Compare these endpoints with D/10 using integer unit-milliseconds.

| Grid | Stock, accept/reject | Flag, accept/reject | Exact, accept/reject |
|---|---:|---:|---:|
| 15 minutes | 48/0 | 48/86 | 53/123 |
| 30 minutes | 45/0 | 45/70 | 48/116 |

All 1,416 intervals contained recorded continuous excess. These are sufficient tests with additional information. Unseen short episodes can otherwise dilute any putative rejection. Some acceptances remain certifiable without D. For a visible run of duration y, maximize 10(y−b)₊−y on [k−1,k+1] at one of its endpoints. The maximum is 8(k−b+1)₊+2(k−b)₊−(k−1). Summing and bounding carries below by ℓ gives an upper bound of 8U(b−1)+2U(b)−Σℓ. Invisible runs can only reduce the contrast. A second acceptance condition requires all possible sampled lengths k to satisfy 9(k+1)≤10b. These tests together certify 0, 43 and 44 acceptances for stock, flags and exact at 15 minutes, and 0, 30 and 38 at 30 minutes. They add none to the D calculation. No sharpness is claimed. See [continuous totals](run-01/continuous-summary.csv) and [per-history evidence](run-01/continuous-detail.csv).

## Aligned hourly check

After observing zero errors at the 213-answer quota for the net-flow stock rule at 15 and 30 minutes, we evaluated hourly stocks by keeping every fourth quarter-hour observation. The same rule then made one sampled false rejection at quota. Full-coverage errors were 4, 6 and 10 on the three grids. The [hourly extension](hourly-01/point-summary.csv) rechecks the two original grids by sequential multiplication. All 236 half-hour stock series equal the corresponding subsamples and all 708 stock intervals match the original calculations. No pairings were inferred from subsampling. The saved arrays do not permit recovery of the five-minute or shifted stock series.

## Reproduction and limits

Run from this directory with Python 3.11.11, NumPy 2.3.4 and SciPy 1.16.3. Keep assertions enabled. The original run used macOS, low priority, one numerical thread, a 640 MiB memory guard with allocation reserves, elapsed-time and CPU stops, a 12 GiB free-disk check and pacing at 32% of one core or less. The scripts use Unix resource and priority interfaces. The original main and hourly passes each took under 2.5 CPU seconds and 85 MB peak memory. The 12 GiB guard is inherited from the source-processing helper even though these scripts only need the saved arrays. The test and outputs are bounded replay checks, without performance claims.

Use two new output paths. The hourly extension compares scores against the included original run in `run-01`. The audit compares the supplied output paths and independently rebuilds midpoint rankings from the archived study tables.

```sh
nice -n 15 python3 -B -u test_examples.py
nice -n 15 python3 -B -u models.py new-main
nice -n 15 python3 -B -u hourly.py new-hourly
nice -n 15 python3 -B -u audit.py new-main new-hourly
```

[Main receipt](run-01/receipt.json) and [hourly receipt](hourly-01/receipt.json) identify the exact inputs and outputs. Runtime measurements can differ between executions. The [example checks](tests-01.txt) compare 2,118 model expectations with explicit survivor enumeration and check 1,350 continuous bounds on weighted synthetic inputs. [Original results](../../../results/archive.json) and [anonymous series](../../repair/age/run-01/manifest.json) supply all empirical inputs.

The summary columns sfa and sfr count sampled false acceptances and false rejections. The corresponding continuous columns are cfa and cfr. T counts sampled unit-ticks and C and E count continuous exposure and excess in unit-milliseconds. The point table's coverage is by history and each mean absolute error gives the average over answered histories. Raw correlation is not constrained to be a physical share. Its full-coverage errors are reported without granting it a certificate or a quota comparison.
