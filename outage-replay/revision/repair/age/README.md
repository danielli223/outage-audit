# Age and adjacent reporting checks

These are exploratory repairs after the original 2024 results were known. See the [original study](../../../full-plan.md) and [initial calculations](../../../study/screen.py). The three-threshold follow-up below supersedes the preliminary age-only comparison in this folder for decision coverage. The original study remains unchanged. The [final table](refined.csv) and [summaries](refined.json) give the primary supplementary results. The independent verifier owns closure.

## What changed

Each trial uses the same 236 histories, grid-aligned age thresholds, eight-hour per-episode allowance and inclusive 10% acceptance rule. The calendar, start-year support and stocks are shared. One tick is 15 or 30 minutes. Exact clocks, complete synchronized feeds and unit-specific episode ages remain assumptions. The study did not observe such a feed or establish equivalence to an occurrence-age service.

| Calculation | 15 min accepted / rejected / open | 30 min accepted / rejected / open |
|---|---:|---:|
| Original age totals and local windows | 76 / 146 / 14 | 77 / 143 / 16 |
| Union of original age and exact-adjacent decisions | 76 / 147 / 13 | 77 / 146 / 13 |
| Original method applied within each positive-stock block | 76 / 152 / 8 | 77 / 151 / 8 |
| Refined upper, original local lower, two thresholds | 77 / 145 / 14 | 78 / 142 / 16 |
| Both refined endpoints, three thresholds | 77 / 158 / 1 | 78 / 158 / 0 |
| Three thresholds with flags or exact adjacent reports | 77 / 158 / 1 | 78 / 158 / 0 |

The two-threshold variant gains one answer and loses another compared with the original age method at each cadence. The three-threshold method gains 13 and 16 with no loss. At 15 minutes it covers 579,644,832 of 580,078,387 unit-ticks (99.925259%), resolves 51 of 52 cases left open by exact carries and includes all 20 severe cases. At 30 minutes it covers every unit-tick, including all 48 exact abstentions and all 17 severe cases. There are no sampled errors. Relative to continuous time the two- and three-threshold refinements each make one false acceptance at 15 minutes and two at 30 minutes, with zero false rejections. The original calculation made zero and one false acceptances. These changes matter when the intended decision uses recorded elapsed time.

## Receiver and proof for M05, M14 and F09

Write A_h(t) for the count continuously active since t−h and B(t) = A₆(t) − A₁₂(t). All offsets are in hours at grid points, including specified endpoints. Use zero outside the sampled history. At each tick calculate

```
L₂(t) = max over 0 ≤ v ≤ 4 of A₁₂(t+v)
L₃(t) = max{ L₂(t), A₆(t) − min over 2 ≤ v ≤ 3 of [A₃(t−v)−A₆(t−v)] }

U(t) = min{
   min over 0 ≤ v ≤ 2 of A₆(t−v),
   A₁₂(t) + min over 0 ≤ v ≤ 2 of B(t−v),
   min over 0 ≤ v ≤ 2 of x(t−v) − B(t+4)
}
```

The implementation uses L₃(t) = x(t) at and after J+8 hours, since no sampled start can occur after J. The two-threshold diagnostic keeps L₂ unchanged. Sum endpoints separately across ticks. The receiver uses no paired observations, carries, other age cutoffs or convex totals for these tests.

- Each future 12-hour survivor up to four hours ahead already has eight hours. A current episode aged in [6,8) was in [3,6) at every lag from two to three hours. Subtracting the smallest of those capacities from A₆ bounds current excess below.
- Each current eight-hour survivor was already six hours old throughout the preceding two hours. Those in [8,12) also belonged to [6,12) then, giving the second upper term after adding A₁₂(t).
- A unit counted by B(t+4) has age in [2,8) now. It and all current eight-hour survivors were active at every tick in the preceding two hours. These two sets are disjoint, so their sum is bounded by the smallest stock in that period. This proves the third upper term.

For the reviewer's seven- and ten-hour disjoint runs starting at hours 0 and 10, T is 17 unit-hours. The original calculation gives [1,2] hours. Both endpoints of the refined method equal 2, above 1.7. See [initial](check-01.txt) and [final](check-final-01.txt) tests. Positive blocks separately recover the same answer. No episode spans a zero, so the original convexity bounds can be applied within each block before summing.

For the combined tests, intersect pointwise with the original adjacent-window lower and upper. If ℓ is a lower carry bound, at most x(j−1)−ℓ(j) episodes end into tick j and at most x(j)−ℓ(j) begin. For another upper endpoint, add the maximum number of ends in (t,t+4] to A₁₂(t+4). Each current eight-hour survivor either lasts that long or ends within this period. Also add the maximum number of starts in (t−12,t−8] to A₁₂(t). This covers every current age in [8,12). A terminal boundary closes all remaining episodes. Take the minimum of all upper endpoints. At 15 minutes the summed interval widths fall from 1,919,508 unit-ticks to 1,803,938 with flags and 1,664,000 with exact carries. At 30 minutes they fall from 1,048,285 to 991,215 and 889,027. No label changes.

The only final open case is K0103 at 15 minutes. Its paired count is 43,349 out of 433,555. The three-threshold interval is [43,241,43,424], and the joint exact interval is [43,259,43,411]. These sufficient tests alone do not prove optimal inference or ambiguity under age reports. Any constructive witness for this case is a separate test.

## Why the final follow-up differs from earlier calculations

The continuing review motivated the lag check and a search for missed temporal constraints under SEARCH-01. [Initial methods](bounds.py), [output](run-01/screen.jsonl) and [summary](summary.json) retain the block result, first two upper terms and younger-band inequality (label lag3), intersection with four convex totals within blocks (lag4) and a stronger age-cover search (strip5). In that search, partition either [6,8) or [8,12) at integer hours. An age interval [i,j) now was contained in an earlier observed [u,v) at any lag h with max(0,j−v) ≤ h ≤ i−u. Minimize over observed cutpoints 0,1,3,6,12 and all allowable lags for each piece, then over the partition costs. The joint check also caps each piece by its possible starts. None of these age-only refinements changed the initial 234 or 235 lag decisions, even when they shortened intervals.

The [initial joint test](simple-01.txt) added one decision at each cadence, K0153. The [residual-case search](search.py) then found the disjoint future cohort in the third upper term above, using only existing age inputs. [Final calculation](refine.py) rechecked all 472 records. At K0153 this term reduces the upper endpoint from 101,099 to 100,422 at 15 minutes, below the integer threshold of 100,619. At 30 minutes it reduces 50,625 to 50,274, below 50,455. This explains why the joint decision advantage disappears. All of these refinements used exposed outcomes. There is no held-out test of the changes.

## M06 and F17 cost assumptions

All costs are incremental to shared x, group, calendar, support, cadence, report definition and known batch boundaries. Each whole history or day is padded once after all fields. A trusted publisher can answer one query directly. With access to aggregate ages and matching definitions, four totals P(3), P(6), P(12), P(24) priced at four times the bit length of T per history suffice for the original convex method. This costs 2,535 bytes at 15 minutes for 191 decisions and 2,437 at 30 minutes for 192. These totals do not provide timed counts.

| Whole-batch age report | Dense 15 min | Predictive subset rank 15 min | Dense 30 min | Predictive subset rank 30 min |
|---|---:|---:|---:|---:|
| A₆, A₁₂ | 5,164,699 | 702,680 | 2,581,323 | 573,392 |
| A₃, A₆, A₁₂ | 7,747,033 | 1,306,348 | 3,871,944 | 1,039,693 |
| A₃, A₆, A₁₂, A₂₄ | 10,329,289 | 1,423,369 | 5,162,514 | 1,138,471 |
| All six original cutpoints | 15,493,938 | 2,170,528 | 7,743,766 | 1,704,282 |
| A₈ only | 2,582,407 | 355,011 | 1,290,721 | 290,980 |

Define w(n) as ceiling log base two of n for positive n. Dense counts cost w(x(t)+1) bits each. For a reproducible analytical predictive layout, process each threshold separately. Predict the previous decoded count clipped to current stock, using zero at the beginning of a batch. Zero stock fixes the count at zero. Among M known positive-stock ticks, let q predictions fail. Send q in w(M+1) bits and the index of the q-subset in w(binomial(M,q)) bits. At each exception send the ordered rank among counts 0 through x(t) excluding the prediction. There are exactly x(t) such alternatives, costing w(x(t)) bits. The receiver knows all positions after decoding the subset, and its prediction depends only on previously decoded values. This gives a lossless mapping even at x(t)=1. Empty batches cost zero. The alternative index layout uses q times w(M) position bits for M positive, instead of a subset rank. These are analytical lengths. They omit computation, headers, transport and possible compression gains. The rank approach uses the enumerative coding argument of [Cover, pp. 73–74](https://isl.stanford.edu/~cover/papers/transIT/0073cove.pdf#page=2), also examined by the separate coding repair. See [price implementation](statistics_support.py), [summary](summary.json) and [whole-batch three-threshold check](check-final-01.txt).

## F08 replay without the public source file

[The 483,020-byte witness archive](run-01/witness.zip) holds anonymous aggregate starts and endings, equivalent to stock and exact carries, for each of the 52 original exact abstentions. [Decoder](decode.py) and [replay](audit.py) check both complete weighted endpoint constructions. The queue restores the oldest first for the lower endpoint and the youngest first for the upper, assigning new starts after restorations. Every reconstructed start and end agrees, reproducing all 125,743,314 unit-ticks and both endpoints at all five allowances. The [readback](audit-01.txt) covers 255,605 lower and 249,716 upper weighted runs. The original paired records or identifying source fields are unnecessary for this audit.

[The manifest](run-01/manifest.json) covers each run file. Each series ZIP groups at most 20 keys and names entries by anonymous key and sampling minutes. The witness ZIP uses the key alone and the primary grid. An entry starts with little-endian uint32 length and vector count. The first two vectors are starts and ends into each tick, excluding the terminal closure. Remaining vectors, if present, are first differences of A₁, A₃, A₆, A₁₂, A₂₄ in order. Each vector has uint32 nonzero count z, then z uint16 tick gaps from origin or previous nonzero and z int32 signed values. Encode each of the two arrays in little-endian byte planes, low bytes first across all z entries. Reconstruct x by cumulative starts less endings and r by stock less starts. These are aggregate traces of public records. No raw identifiers, source-key mappings, orders or equipment labels are included. Keep this evidence within the authorized research materials.

## Reproduction and resource checks

Use Python 3.11.11 and the [study versions](../../../study/requirements.txt). Run in this folder with fresh output filenames. The following checks use only synthetic or archived inputs.

```sh
nice -n 15 python3 -B check.py
nice -n 15 python3 -B audit.py run-01 ../../../results
nice -n 15 python3 -B simple.py run-01
nice -n 15 python3 -B search.py run-01
nice -n 15 python3 -B refine.py run-01 comparison.csv > comparison.json
nice -n 15 python3 -B check_final.py run-01 comparison.csv
python3 -B summarize.py run-01 > comparison-initial.json
```

The optional source command is `nice -n 15 python3 -B replay.py /path/to/interrupcoes-energia-eletrica-2024.parquet fresh-output`. Use the [same source bytes and ODbL attribution](../../../study/reproduce.md), from Agência Nacional de Energia Elétrica, Brazil. The SHA-256 check precedes one eight-column projection. The [footer-only inspection](footer.txt) preceded the scan. [Source log](run-01.txt) records 9,211,251 scanned, 702,957 selected, 689,814 valid, 59,935,178 bytes of retained projection, 13.6782 process seconds, 42.7487 elapsed seconds and 444,153,856 peak RSS bytes. This exceeded the preliminary 350 MiB estimate but remained within the authorized 640 MiB high-water guard, 90 CPU seconds, 300 wall seconds, single thread, 32% average single-core pacing, one grid per key and 20 MiB output limit. Run files total 13,250,421 bytes. The shell attempted to set zsh's read-only status variable after Python completed. No rerun was used. The completion line, manifest, fresh hash audit and numerical readback establish the result independently of that wrapper error.

The [companion equipment code](../equipment.py) received each valid frame in memory. [Aggregate counts](run-01/manifest.json) include 228 of 1,517 extra same-order projected rows distinguished by the two trimmed equipment strings, 1,289 still equal, 1,016 of 17,077 multi-end orders with distinct labels, and 584 with equal starts, weights and descriptors but different ends. Text differences do not establish unit identity or explain the reporting practice. [Daily](run-01/daily.csv.gz) and [history](run-01/key.csv) statistics support the separate coding checks. The supplied M05 test, 280 synthetic checks, 240 additional final-rule pointwise checks, 472 direct endpoint and rank comparisons and all witness readbacks are repair-author tests. Independent review remains separate.
