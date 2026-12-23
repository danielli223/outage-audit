# Continuous decisions from sampled age counts

This is an exploratory comparison developed after inspecting the fixed 2024 panel. It reuses both grids for the same 236 histories. None of these calculations was part of the planned evaluation. No additional source records enter. The assumptions on episode identity, synchronization, cohort, retention through the tail and data quality in the [sampled study](../repair-6/README.md) still apply. The bounds below are sufficient. A test leaving a history open does not prove that two compatible continuous outcomes exist.

## Reproduction

Use Python 3 with NumPy, assertions on and the same single-process resource limits as the [anonymous age replay](../repair/age/README.md). Run the commands from the extracted archive root. Use an empty working directory for every run. The script reads relative to its own path and writes one new file.

```sh
source_dir="$PWD/revision/repair-7"
work=$(mktemp -d)
cd "$work"
nice -n 15 python3 -B "$source_dir/continuous.py" > readback.txt
cmp continuous.csv "$source_dir/continuous.csv"
sed '$d' readback.txt > observed.txt
sed '$d' "$source_dir/continuous-01.txt" > reference.txt
cmp observed.txt reference.txt
```

The final line records variable resource use. The calculation reads [the decoder](../repair/age/decode.py), [limits](../repair/age/limits.py), the series ZIP files under [run-01](../repair/age/run-01/manifest.json), the [sampled endpoints](../repair-6/age-results.csv) and the [continuous reference and adjacent-field intervals](../repair-6/models/run-01/continuous-detail.csv). The last file contains contributions in integer unit-milliseconds. It is a reference from these records, not an independent field measurement. There is no raw source replay or public data release here. This supplement uses the same provenance and rights as the rest of the evidence package.

[Summary](continuous-01.txt) and [all 944 comparisons](continuous.csv) include two age choices per observed history and grid. The columns C_ms and E_ms hold total continuous exposure and continuous excess. E_ms is used only for verification. C_ms enters the rule only when a trusted total is assumed. In the table, six means the six-hour count Z and both means Z and the twelve-hour count W. Calendar, support and the stocks x are always given. A and R mean accept and reject. A question mark means unresolved. The noD labels never use either continuous total. In those rows the exact carries are used to check the floors, or to evaluate the exact carry alternative. The flag uses only whether carry equals the smaller adjacent stock. The one-hour count is used only for the named one-hour alternatives.

## If the publisher provides total continuous exposure

Write u for milliseconds per tick, D = C_ms/u, b for eight hours in ticks and h = b/4. For a run of k occupied ticks, its duration y in tick intervals lies in [max(0,k−1),k+1]. At b ≥ 2 the hidden k = 0 runs cannot contribute to excess. The total continuous excess in tick units is bounded below by sampled excess at b+1 and above by sampled excess at b−1. Reject if ten times the lower bound times u exceeds C_ms. Accept if ten times the upper bound times u is at most C_ms. Keep integer arithmetic throughout. For the seven- and ten-hour runs, exact continuity gives intervals of 1.75–2.25 hours and 1.5–2.5 hours at the two cadences. With D equivalent to 17 hours only the former forces rejection.

Two ways to get shifted endpoints from age reports follow.

1. Use convexity of the sampled positive-part total in the allowance. Let p6 be the sum of Z. Given sampled bounds L,U at b, extending the secant gives a lower endpoint max(0,ceil(((h+1)L−p6)/h)). Interpolation gives the upper endpoint floor(((h−1)U+p6)/h). Round endpoints before multiplying by ten. The chord columns use only the fixed sampled bounds and p6.
2. Recompute the timing inequalities at target age 3h+d. For the lower endpoint use d = h+1. Let S = x−Z and v be the positive rises of Z. At tick q, every mandatory entrant in the next 3h ticks was present and under six hours then, leaving R(q) = S(q) minus the sum of those rises. At t, the current units aged [3h,3h+d) entered Z in (t−d,t]. At every lag j from d through 3h this entire entry interval fits in (t−j,t−j+3h]. Thus subtract the rises over (t−d,t] and the least R(t−j) from Z(t), flooring at zero. Raise the result H(t) to at least the largest W from t through t+3h−d if observed. Set H(t) to x(t) from J+3h+d. The recent cohorts at t and t−d are disjoint members of S(t−2d), because 2d ≤ 3h. Writing Y = Z−H, add to the sum of H the ceiling of half the sum of the positive parts of Y(t)+Y(t−d)−S(t−2d). Each residual contributes at most twice.
   
   For the upper endpoint take d = h−1. A target survivor contributes to Z throughout [t−d,t]. For those younger than twelve it also contributes to Z−W throughout that window. Thus the smallest Z gives an upper bound, as does W(t) plus the least Z−W. Finally, units counted in Z−W at t+3h−d are aged [d,3h+d) now, disjoint from the target but present throughout the window. Subtract their count from the least stock there. Use only the Z bound without W. Sum the pointwise minima. The shift columns report these calculations. The same implementation at d = h reproduces all 944 sampled endpoint pairs.

| Grid and ages | Chord decisions | Shift accept | Shift reject | Shift open | Continuous exposure covered |
|---|---:|---:|---:|---:|---:|
| 15 min, six | 223 | 74 | 152 | 10 | 96.61% |
| 15 min, both | 227 | 74 | 156 | 6 | 98.18% |
| 30 min, six | 211 | 70 | 146 | 20 | 93.92% |
| 30 min, both | 216 | 71 | 153 | 12 | 97.10% |

All intervals included the recorded continuous excess. The intersection added no decisions over the shifted test. At each cadence the exposure denominator is 522,985,076,729,000 unit-ms. Both K0103 and K0153 remained open even with both fields and D. These histories explain the reversal of sampled acceptances at one or both cadences. No general minimum number of continuous fields follows. The comparison with the [existing adjacent certificates](../repair-6/models/README.md) rechecks 1,416 intervals. Stock, flag and exact tests with D settled 48, 134 and 176 respectively at 15 minutes and 45, 115 and 164 at 30.

## When total continuous exposure is withheld

For k ≥ 1 the maximum of 10(y−b)₊−y on the closed length interval occurs at an endpoint and equals 8(k−b+1)₊ + 2(k−b)₊ − (k−1). Invisible episodes can only reduce the contrast. Summing k−1 counts total carries over boundaries. The contrast_before_carries column is 8 times the shifted upper plus 2 times the sampled upper. Acceptance follows if it does not exceed a lower bound B on total carries. The actual contrast 10E_ms−C_ms was checked against u times this difference for each alternative. Hidden short episodes can dilute a rejection arbitrarily under the model.

For a count V of units aged at least g ticks, consider the boundary into t. All V(t) units cross it. Mandatory entrants into V at each s in (t,t+g) were active at s−g ≤ t−1 and are still active at s > t. Each reaches the age once, so all are distinct from one another and from V(t). Add the positive rises in that window to V(t). The sum over t is the sum of V plus (g−1) times the sum of its positive rises. This proves a local as well as an aggregate floor. All were compared with the observed carries at each boundary. The lower flag value is the smaller adjacent stock on an unflagged transition and zero otherwise. After J all current stock must carry.

| Carry information used for B | 15 min, six | 15 min, both | 30 min, six | 30 min, both |
|---|---:|---:|---:|---:|
| plain, six-hour age floor | 3 | 3 | 1 | 1 |
| one, larger of one- and six-hour totals | 61 | 61 | 54 | 54 |
| flag floor alone | 64 | 64 | 50 | 52 |
| exact carry | 66 | 66 | 57 | 57 |
| joint_plain, maximum age and support floor at each boundary | 3 | 3 | 1 | 1 |
| joint_one, also include one-hour floor at each boundary | 61 | 61 | 54 | 54 |
| joint_flag, also include flag floor at each boundary | 64 | 65 | 52 | 52 |

Each cell counts guaranteed acceptances. No other answer is certified here. The joint rows take a maximum, never a sum across age series, to avoid double counting. At 15 minutes in K0194 with both ages the required carry total was 987,650, above the flag floor 943,964 but below the combined floor 997,251. At 30 minutes with six hours alone, the local flag gains were K0086 and K0138. With D supplied, none of these no-D tests added to the shifted age answers on this panel. The available fields, measurement costs and question differ across the comparisons. These results establish neither a deployed feed nor a universal ranking.
