# Exploratory reporting checks after the 2024 replay

Production support for M09, M10, M11 and F17. The decisions before implementation, [derivations and commands](METHODS.md), [run receipt](compare-01.txt) and [readback](readback-01.txt) preserve the evidence. The original five layouts and the sampled study remain unchanged. All numbers here use the original 236 histories and 15-minute grid. The primary question uses an eight-hour allowance and 10% tolerance.

## Fixed-weight pricing

The replacement for a list of q positions among M is the rank of their subset. The receiver still needs the count and the nondefault values. These are calculated payload sizes, with the original padding and shared inputs.

| Field | Whole, original selected | Whole, subset rank | Daily, original selected | Daily, subset rank | Decisions |
|---|---:|---:|---:|---:|---:|
| Balanced | 20,720 | 14,042 | 91,933 | 91,780 | 54 |
| Small turnover | 59,134 | 32,284 | 111,470 | 108,004 | 119 |
| Uniform | 67,664 | 41,725 | 122,267 | 120,212 | 56 |
| Flag | 149,828 | 68,768 | 157,571 | 143,605 | 143 |
| Dyadic | 173,997 | 92,953 | 182,307 | 166,692 | 175 |
| Reserved | 176,134 | 95,090 | 185,856 | 171,243 | 165 |
| Square root | 176,134 | 95,090 | 185,856 | 171,243 | 178 |
| Exact | 208,516 | 127,458 | 216,512 | 201,483 | 184 |

All totals are bytes across the panel. Exact counts now cost less for a whole history in aggregate than the old selected flags. With the same replacement on both sides, the flag saves 58,690 whole-history bytes or 57,878 daily bytes and forgoes 41 decisions. The flag costs less in all 236 whole histories and 235 daily comparisons with one daily tie. Every new field total beats its old aggregate choice on each horizon. No claim is made about a general optimum, live latency, total system cost or the value of an avoided abstention. See the [summary](results-01/price-summary.csv) and [individual comparisons](results-01/price-detail.csv). In the summary a suffix such as `old_cheaper` counts histories in which the new scheme is cheaper than the named reference.

The new calculation used [anonymous statistics](../age/run-01/manifest.json) from 81,283 nonempty days. Checks reconciled all 7,552 combinations of history, field, original bitmap or index format, and batching horizon. The complete-history exact result also falls within the independently calculated archive range of 127,359–127,566 bytes, narrowed to 127,416–127,509 by intersecting the available padding constraints. [Synthetic encoding checks](examples-01.txt) include 2,047 flag masks through length ten, 2,008 packets over eight fields and six invalid packets. The new layout was serialized on these examples only.

## Trusted later questions

The two extremal weighted length histograms determine both whole-history endpoint functions for every subsequent allowance. Neither dated inspection nor the actual pairing follows. A dense pair costs 43,733,907 bytes. Marking only nonempty lengths and coding their multiplicities directly costs 317,849. Ranking the positive compositions of the common number of runs brings the charge to 209,098, still above the 127,458-byte exact timeline. These examples illustrate sufficiency and representation dependence. See [histogram prices](results-01/histograms.csv) and [1,287 support and composition checks](test_statistics-01.txt).

## One possibly wrong decoded field

With stocks and cohort support correct, allow at most one arbitrary decoded continuity symbol per history to be wrong at an unknown eligible boundary. This hypothetical change to the guarantee gives the following counts.

| Report | Accepted | Rejected | Open | Settled | Exposure settled |
|---|---:|---:|---:|---:|---:|
| Original flag | 53 | 90 | 93 | 143 | 60.72% |
| Guarded flag | 53 | 69 | 114 | 122 | 53.91% |
| Original exact | 57 | 127 | 52 | 184 | 78.32% |
| Guarded exact | 56 | 105 | 75 | 161 | 71.68% |

The guard preserves all 53 stock acceptances. Guarded exact reports retain every guarded flag decision and add three acceptances and 36 rejections. In the one lost exact acceptance, a possible correction raises the upper endpoint from 208,962 to 214,090 on 2,097,575 ticks. A different assumption bounding a single exact-count error to one unit can move either total by at most 32 ticks and preserves all 184 original exact decisions. That unit-scale bound does not apply to an arbitrary flag change.

[Guard totals](results-01/guard-summary.csv), [guard detail](results-01/guard-detail.csv), [6,644 oracle checks](examples-01.txt) and [20 numerical fixtures](test_statistics-01.txt) test the sharp calculation. The independent measurement of source error rates, costs, multiple mistakes and incorrect stocks remains unavailable. A wrong decoded symbol differs from a bit change in a compressed packet, which can affect several symbols.

## Scope and verification

The current SysCon assignment and ledger instruction ci-astra-specialist-peer-reviews separate production support from independent verification. This directory contains supplementary calculations and tests only. The main fixer controls manuscript wording and the assigned verifier controls closure. No external service, raw source, original-study edits, new training, or extra manuscript review was used in this work. The companion analysis was a separate assignment and supplied anonymous aggregate tables. The original five-layout timing and cost assumptions remain in [the protocol](../../../full-plan.md) and [study evidence](../../../study/timing-cost.md).
