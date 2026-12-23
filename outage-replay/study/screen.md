# Single-group computation

The [study plan](../full-plan.md) fixes the comparisons and their interpretation. Integration describes the caller and private data. This implementation covers one key or pooled operator in memory. It reads no archives and emits no identifiers. All saved numbers are Python integers. Fractions and labels are derived by the tables. A denominator of zero gives an undefined fraction and `verdict` returns `None` at zero sampled exposure. A zero mass remains a literal zero.

## Public calls

- `screen.analyze(frame, year, step_minutes=15, phase_ms=0, full=False, relaxed=False)` uses a valid DataFrame with signed int64 columns `s,e,w` and trimmed string `order`. Times are relative civil milliseconds. Unknown orders are empty strings. The usual call evaluates eight hours. Full mode evaluates 2, 4, 8, 12 and 24 hours, checking the 5%, 10% and 20% thresholds. Phase lies in the first step. All supported steps divide an hour.
- `screen.indices(v,step,phase)` uses a signed int64 vector of nonnegative milliseconds, with step and phase in milliseconds. The same ceiling maps the first included and first excluded tick. This preserves rows ending at or before the shifted origin as invisible rows.
- `screen.decode(field,x,J,symbols,relaxed=False)` accepts symbols in increasing eligible boundary order. For stock, use the internal zero placeholder at each eligible position. Stock requires zero transmitted bits. The function returns the lower and upper carry vectors including zero at tick 0. It takes no realized carries.
- `windows.endpoints(x,lo,hi,b)` takes three int64 vectors and the integer allowance in ticks. It returns lower and upper excess by tick and the matched block lower total. The engine reuses `windows.Grid` across messages, and start prefixes across allowances. `screen.verdict(L,U,T,p=10)` uses Python integer comparisons. Equality at the allowed maximum passes.
- `windows.mixed_ticks(first,end,w,orders,x)` takes visible intervals and stock and returns a Boolean mask. `windows.witness(x,carry,keep_youngest)` constructs a three-column int64 array of first tick, excluded end and weight.

## Output dictionary

| Key | Meaning |
| --- | --- |
| rows, invisible | Valid row count and number with zero sampled length |
| C, E | Continuous exposure and excess beyond eight hours in unit-milliseconds |
| invisible_C, invisible_E | Corresponding continuous masses among invisible rows |
| n, J | Public grid length and first tick on or after the next January 1. Grid indices run from 0 through n−1. With no sampled tail, n equals J |
| T, P[h] | Exposure and paired excess in unit-ticks. Each hours key h is a string |
| peak, sampled_starts | Maximum stock and total weight of visible rows, each copy counted once |
| M, q | Number of charged positions and number with positive hidden turnover, before field-specific quantization |
| forced, tail_T | Positive-capacity boundaries suppressed after J and exposure **from J**. Suppression is zero when relaxed |
| overlap_T, overlap_P, mixed_T | Stock and eight-hour paired excess at ticks with at least two active rows, then stock at mixed ticks |
| bounds[field][h] | [L,U,B] for sharp lower, sharp upper and matched block lower. Use [B,U] for a block certificate |
| points[h] | net_young and net_old keep youngest and oldest first respectively with maximum carries. exact_low and exact_high use exact carries. mid2[field] is twice the sharp midpoint, allowing exact threshold tests at half units |
| age | basic, convex and tight each give [L,U] at eight hours. sums[h] stores the cumulative age count summed over ticks for 1, 3, 6, 8, 12, 24 and 48 hours. Eight is the tailored check. Empty outside 15 and 30 minutes |
| local | Eight-hour endpoint contributions in unit-ticks, detailed below |
| witness | For any full-mode exact abstention, lower and upper each give runs (number of weighted intervals) and excess[h] at every tested allowance. Otherwise an empty object |

All fields undergo inversion and containment checks. The receiver forces carry equal to current stock after J. The auditor checks actual starts, ends and carries against that condition even when the receiver ignores it in the relaxed comparison. The grid includes every start-year tick and extends through the last positive sampled tick. Invisible end times never extend the receiver grid. In particular, J may still see a new run. The bridge to J is eligible at positive capacity.

### Window attribution

For each endpoint, `local.lower` uses flag lower minus stock lower and `local.upper` uses stock upper minus flag upper. Each reports the following sums.

- `total` sums the directional increment D across all ticks.
- `positive`, `both`, `slack` sum D where the b boundaries respectively include positive turnover, include both a stock rise and a fall, or yield positive exact local width. Each complement is total minus the reported amount. The three splits can overlap.
- `demand` sums D where exact width is positive and mixed stock mass reaches at least half of the total over the b+1 ticks through the destination. Per order, row weights add before comparison with the 10% cutoff. Unknown orders contribute to total stock only. Equal order strings are combined within the analyzed key.
- `width` sums exact local width over demanding windows where the corresponding D is positive. This measures width in unit-ticks. Divide by T for the local part of the exact width share.

For rejection gains use lower and for acceptance gains use upper. Add lower.demand and subtract upper.demand from the respective stock endpoints to test sufficiency. Subtract lower.demand and add upper.demand to the respective flag endpoints for converse removal. Both pairs undergo paired checks. At every tested allowance each window checks the zero lower under any positive flag and the one-unit upper drop exactly when a flagged edge attains minimum capacity. Zero padding cannot create a flagged edge.

### Witnesses and costs

For exact ambiguity, replay ending weights before adding new starts at each tick. Remove oldest first for the lower witness and youngest first for the upper. One ordering yields all the associated allowance endpoints. The engine reconciles every weighted start and end, year support, and all corresponding per-tick excess vectors. The anonymous summaries retain counts and totals. Regenerate the runs from the same stocks and exact carries using `windows.witness`.

`costs[field][whole|daily][fixed|rank|bitmap|index|adaptive]` records padded bytes for full or relaxed mode. Each call verifies the actual bytes, decoded symbols, length and re-encoding. The daily destination is the tick index divided by ticks per day with floor division, since phase lies in the first step. There is no midnight reset. Other runs leave costs empty.

`age_costs[bands|tail][whole|daily]` prices six counts or one, respectively, in padded bytes at the age cadences. Every tick uses the bit length of stock for each count. `menu_costs` gives whole-group illustrative bytes in full mode. paired_bit and tri_bits use one and two decision bits. paired_total and exact_pair use one and two totals of bit length T.bit_length(). paired_menu and tri_menu use 15 and 30 bits. paired_totals and exact_pairs use 5 and 10 totals. histogram uses n totals. Pad once after summing each option. No answer is sent with T=0. Age and menu costs are analytic bit tallies. Only adjacent payloads are serialized.

## Guardrails and checks

This component projects array memory before the grid and order expansions. The 2,000,000-tick ceiling, 256 MiB per-component working estimates, 20,000,000 distinct order-tick work limit and bounded million-entry chunks stop risky calls. The outer runner applies its own process, memory and time checks. The engine neither expands weights into unit rows nor clips tails. It guards the sum of weights and T before int64 cumulative calculations. Weighted products and block penalties widen to Python integers when necessary. Rolling extrema use SciPy only through 2^53 inclusive and exact int64 prefix and suffix extrema above that. Message cutpoints and packed payloads have separate limits in the field code.

On December 22, 2026 the implementation checks ran on **synthetic rows only**, including a leap calendar. From this directory run `nice -n 10 python3 -B checks/screen_dev.py` with the six thread variables in interfaces set to 1. The script also sets them before library imports and sets both Arrow pools to one. It checked shifted and invisible rows, day and year boundaries, forced and relaxed support, both gain directions, widened products and guarded refusals. The P27 example reproduced T=4,001, flag [792,800], B=769 and demanding local width 8. Two weighted histories on a second fixture attained 320 and 560 excess unit-ticks at T=4,000. All 400 extrema comparisons and 40 order-history checks passed. These are developer checks. Independent preflight and protected access belong to the coordinator.
