# Continuous time, matched groups and reporting costs

All CSV files are UTF-8. A rate or fraction ranges from zero to one. A column ending in pp uses percentage points. T denotes sampled unit-ticks, C continuous unit-milliseconds. The eight-hour allowance resets for each uninterrupted row. The threshold is 10%. Continuous deltas subtract the continuous value from the sampled value. A newly settled case requires a stock abstention and a conclusive flag decision on the same grid.

| Tables | Contents |
|---|---|
| time-errors, time-summary | Per-group deviations and aggregate sums. Signed, absolute and share errors use the same continuous cohort. Keys with no sampled time keep their time losses and have blank share error. |
| continuous-fidelity | Both directions of disagreement, continuous time and group coverage for each rule. Undefined histories count against total coverage. An observed disagreement refutes exact transfer. A zero error count alone cannot establish a guarantee. |
| benefit-transfer, gain-membership | New and already settled cases, separated by direction. The gain membership table gives all nine transitions including undefined. Balance divides correct minus wrong decisions by the number of eligible histories, with corresponding continuous weights. Half wrong or worse rejects the gain transfer claim. |
| eligibility | Retained, lost, added and absent keys. The original and replayed histories each supply continuous exposure, continuous excess and sampled denominators. |
| paired-transitions | Matched 3 by 3 decisions for each method. The weight columns sum over the selected cell. Operator deletions use the surviving original groups. Pooled targets are separate. |
| matched-rates | Outcomes in the intersection under equal, original exposure, original continuous and current exposure weights. Each block calculation uses stock at block precision. Other gains and losses are relative to sharp stock in the corresponding variant. Each row names its reference. Covered and net contributions use the full denominator named in the row. |
| cost-layouts, cost-vs-fixed | Bytes over all groups and median by method and layout. Counts of lower, equal and higher charges compare group sizes against the fixed layout and against the panel-selected exact representation. |
| cost-keys, cost-frontier | The full cost matrix and selected scheme. Aggregate padded bytes determine one scheme for the entire panel. First-listed schemes win ties. Stock already exists and has zero incremental cost. An alternative with no higher cost, no fewer decisions and an improvement on at least one dimension dominates. Exact wins otherwise equal comparisons since it refines all adjacent reports. |
| cost-comparisons, cost-reversals | Pairwise charges and decisions only available on one side, majority and panel disagreements, reversals between daily and whole-history totals, and switches including ties. |
| cost-menu, cost-ages | Direct and threshold menus, totals, illustrative dense duration histogram, age bands and a tailored count. Each batch is padded once for each group. |
| relaxed-tails | The same records with and without the public restriction on starts after the next January tick. The comparison holds all histories fixed, counts extra eligible transitions and records changes in widths, decisions and gains. |

The dense histogram uses one count for each possible positive sampled length. All menu sizes are examples for a trusted publisher. The reusable timeline comparison assumes that the recipient must be able to repeat the calculation. No link capacity, equipment or market assumption enters the bytes.
