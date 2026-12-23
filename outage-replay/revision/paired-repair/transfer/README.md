# Transfer of the frozen age tests and selective estimates

We applied the [fixed rules](freeze.md) to a separate start year of Agência Nacional de Energia Elétrica's [interruption records](https://dadosabertos.aneel.gov.br/dataset/interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). These supplementary calculations followed inspection of 2024 results. The [internal time record](freeze-proof.json) is dated 14:53:28 UTC on 22 December 2026. The [annual file receipt](source-01.json) is dated 14:58:23 UTC that day. The protocol path in the time record is relative to the packet root. Verify the recorded digest against [the original protocol bytes](freeze-original.txt). The Markdown reading copy may omit links to internal review correspondence. This is a local record of order, with no external registration or independent time authority.

The screened 2025 outcomes were new. An [earlier linkage study](../../repair-6/occurrences/METHODS.md) examined parts of interruption row groups 3 and 10, counting from zero. The exclusion check removes **every** history touching either group before validity filtering. A new year can reuse operators, reporting systems and customers. Each grid reuses the same annual rows. Both counts and reference outcomes derive from those rows. There is no field validation of cohort continuity, clock synchronization, real-time availability or generalization to new providers. Anonymous history and operator labels are local to each annual roster. Do not join years by these numbers.

## Annual results

The [2025 scan](extract25-01.json) selected 1,518,672 of 19,424,656 rows. It retained 1,486,056, spanning all twelve months. There were 26,870 nonpositive durations and 5,756 nonpositive weights with 10 overlaps. No selected agent, start or end was missing. All 982 eligible rows ending after the year kept their tails. All 239 histories from 38 operators had positive sampled exposure on both grids. Exclusion leaves 228 histories, 36 operators and 1,406,798 eligible rows. A positive interval may miss every grid point. It still contributes to continuous exposure.

[Coverage](run25-01/coverage.csv) records decisions by method. Six uses stock and the inclusive six-hour count. Pair adds the twelve-hour count. The two trusted columns also require a matching total of elapsed exposure, using the intersection of shifted and chord bounds. These omit later optimizations for [selected 2024 histories](../exact/README.md).

| 2025 cohort | Minutes | Histories | Stock | Flag | Exact carry | Six | Pair | Trusted six | Trusted pair |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Full | 15 | 239 | 49 | 120 | 164 | 236 | 237 | 219 | 228 |
| Full | 30 | 239 | 48 | 109 | 171 | 234 | 236 | 205 | 219 |
| Excluding prior contact | 15 | 228 | 46 | 114 | 156 | 225 | 226 | 208 | 217 |
| Excluding prior contact | 30 | 228 | 45 | 104 | 162 | 223 | 225 | 195 | 208 |

The sampled pair accepted 87 and rejected 150 at 15 minutes, then accepted 86 and rejected 150 at 30 minutes. Settled sampled exposure was 911,918,478 / 918,879,056 and 454,862,224 / 459,158,690 unit-ticks. None of those decisions reversed against recorded elapsed time. The full sampled reference included one 30-minute acceptance that reversed. At 30 minutes the trusted six-hour test covered 205 / 239 histories and 719,867,842,930,000 / 827,879,315,586,000 unit-milliseconds. Both fall below 90%. The trusted pair covered 219 / 239 and 783,886,823,822,000 / 827,879,315,586,000, both above 90%.

[Selective estimates](run25-01/selective.csv) answer different subsets, taking certificates first. At the 216-history quota, the net uniform stock estimate made one sampled false acceptance and three false rejections at 15 minutes, then five false rejections at 30 minutes. The flag midpoint made three and four false acceptances, the reserved midpoint one at each cadence. The exact-carry midpoint made zero sampled errors at that quota with 52 and 45 guesses. At full coverage it made nine and eight errors, while net uniform made twelve and thirteen. Dropping the eleven histories with prior contact leaves four and five net uniform errors and three and four flag midpoint errors at the 206-history quota. The observed 2024 zero-error result for selective net uniform did not persist. No score tie crossed these quotas. Empirical success of a guess gives no worst-case certificate. The CSV also records errors relative to continuous labels, including five false acceptances for the flag midpoint at the 30-minute full-cohort quota.

## Separate integrity diagnostics after observing the annual counts

The [first diagnostic](posthoc.md) grouped identical start, end and weight within history. All 723,953 distinct projections occurred an even number of times. [Keeping one copy per projection](repeated25-02/coverage.csv) retained all sampled reference labels and pair decisions. Six-hour coverage became 234 and 233, and trusted pair coverage became 229 and 219. Distinct orders may share a projection. An initial run stopped at a missing import before writing the tables. The [sanitized traceback](repeated-01.txt) and [successful rerun](repeated-02.txt) are retained.

The [full-field check](full-audit.md) compared all 18 decoded columns on each retained row with no trimming for equality. The partition function uses group code and start day to bound memory. Equal rows always share a partition, and the grouping compares the original values. Of [741,926 distinct row vectors](fields-01.json), 740,836 occurred twice, 1,078 four times and 12 six times. The cause and intended multiplicity are unknown.

A [third diagnostic](halve.md) halves all complete-row multiplicities. This is equivalent for these rules to halving each projection count. The [743,028 retained records](half25-01/halving.json) halved every exposure and excess. All sampled reference, six, pair, trusted age, stock, exact and reserved decisions persisted. One more flag case settled at 30 minutes. At 216 answers the sampled net, flag and exact midpoint error counts remained 4/5, 3/4 and 0/0 respectively in both diagnostics. Each diagnostic has its own directory. Within that directory, base means all eligible histories under the named treatment. The original annual results remain unchanged.

## 2024 treatment and cutoff checks

The [2024 input](extract24-01.json) produced 236 histories from 38 operators and 689,814 valid records. The [treatment results](run24-01/coverage.csv) use the original within-history filters. There were no zero-exposure exclusions. Entries below give settled histories on the 15- and 30-minute grids in that order.

| Treatment | Histories | Rows | Six | Pair |
|---|---:|---:|---:|---:|
| Original | 236 | 689,814 | 232 / 232 | 235 / 236 |
| One copy per start, end and weight | 236 | 674,108 | 232 / 231 | 235 / 236 |
| Also require the same nonempty order to merge | 236 | 688,297 | 232 / 232 | 235 / 236 |
| Omit nonempty orders with multiple end times | 236 | 634,341 | 231 / 232 | 233 / 234 |
| Only histories without invalid rows | 136 | 366,385 | 134 / 134 | 136 / 136 |

[Replaying the original constructions](run24-01/probes.csv) shows that the 15-minute K0103 swap still adds nine ticks after projection collapse, but 43,281 and 43,290 both satisfy the limit for 433,444. It still reverses under the same-order and single-end filters. Both K0048 reversals disappear when multi-end orders are omitted. The K0153 alternatives preserving one, three or six hours separately still reverse on both grids wherever retained. All three histories leave the clean cohort. Failure of an original construction does not establish uniqueness, and baseline minimality need not extend to other treatments.

The [boundary counts](run24-01/stress-summary.csv) distinguish equality in actual elapsed time since recorded start from equality in ticks since first occupation. A physical equality requires an on-grid start and a still active row at that instant. A row ending exactly then contributes zero. The four physical tests had 2,961, 1,253, 1,734 and 685 history-ticks respectively where the disappearing weight exceeded one unit.

| Clock | Minutes | 6 h rows | 6 h unit-ticks | 12 h rows | 12 h unit-ticks | Six settled | Pair settled |
|---|---:|---:|---:|---:|---:|---:|---:|
| Physical | 15 | 6,989 | 132,995 | 3,589 | 38,477 | 232 | 235 |
| Physical | 30 | 3,858 | 85,353 | 1,885 | 23,531 | 232 | 235 |
| Sampled | 15 | 221,835 | 4,675,125 | 125,182 | 1,864,767 | 223 | 232 |
| Sampled | 30 | 218,045 | 4,548,780 | 124,043 | 1,846,483 | 220 | 228 |

For each count, the [interval calculation](receiver.py) spans the strict value through the inclusive value. The target stays fixed. The lower bound uses the least possible six-hour rise, the positive part of current lower minus previous upper, and the largest spare stock, stock minus lower. In each lagged spare-stock constraint the subtracted recent rises also enter the longer window of mandatory entrants with the opposite sign. Cancel their common terms before applying the lower rises. The remaining mandatory entries only strengthen the lower bound. Use the lower twelve-hour count for the future lower bound and take the largest compatible allowances in the upper bounds. The joint correction follows by applying the same two-time inequality to residuals above this lower bound, using the smallest six-hour counts and largest spare stock. Each residual is charged at most twice. This conservative relaxation loses zero and one pair decision for physical equality, or three and eight for sampled equality. These losses are abstentions. They need not occur with an exactly known clock convention.

## Reproduction

Use the extracted packet structure, Unix, Python 3.11.11 with assertions enabled and [the study packages](../../../study/requirements.txt). Run in this directory, one command at a time. The [common resource checks](../../repair/age/limits.py) require priority at least +15 and over 12 GiB free. Production used a single serial slot, one numerical thread, a 640 MiB memory guard, 90 CPU and 300 elapsed seconds per process and 32% average single-core pacing. Public-file requests use resumable ranges. The largest observed process peak was 332,333,056 bytes. The download used 279.703 wall seconds and 2.209 CPU seconds. The largest CPU time was 18.756 seconds for the 2024 evaluation. Timings include the external execution wrapper and depend on the machine and connection.

### Local checks without annual source files

```sh
nice -n 15 python3 -B synthetic.py
nice -n 15 python3 -B verify.py run24-01 2024
nice -n 15 python3 -B verify.py run25-01 2025
nice -n 15 python3 -B verify.py repeated25-02 2025
nice -n 15 python3 -B verify.py half25-01 2025
nice -n 15 python3 -B audit_tables.py
```

The [synthetic checks](synthetic-01.txt) cover tails, off-grid and aligned starts, filters and independent row totals. The [2024 verification](verify24-01.txt) compares 2,832 staged decisions and endpoints, 944 trusted decisions and all 28 estimator summaries to prior outputs. The [2025 verification](verify25-01.txt) reconstructs quota ordering and errors from stored bounds and forecast scores. The [table check](audit-tables-01.txt) tests every coverage count, threshold, exposure and interval containment, cutoff and probe arithmetic, repetitions and scaling. These checks take saved inputs as given.

For each annual result, base.csv has one record per history and cadence. T and P denote sampled total and eight-hour excess in unit-ticks. C and E denote their elapsed counterparts in unit-milliseconds. Trusted-method endpoints are in unit-milliseconds and all others use unit-ticks. A accepts at or below one tenth, R rejects above it and ? abstains. Predictions are fractions or floating-point expectations. Coverage counts sampled and elapsed exposure on settled histories. The sample row in that table compares the complete sampled reference to the continuous reference. In selective.csv, FA and FR count false acceptances and rejections. The ties field marks a score tie straddling the answer quota.

### Full reconstruction from the public sources

Use a fresh private directory outside the packet. The [original source manifest](../../../sources/manifest.json) identifies the 2024 input. The [new source record](source-01.json) provides the exact 2025 file and digest. Both loaders refuse a changed digest. If the host replaces a file, recover the original bytes for an exact run. Annual inputs, Arrow buckets and individual projections stay private.

```sh
umask 077
private=$(mktemp -d)
raw="$private/raw"
mkdir "$raw"
nice -n 15 python3 -B ../../../sources/fetch_verified.py "$raw"
nice -n 15 python3 -B obtain.py "$raw" > "$private/source.json"
source24="$raw/interrupcoes-energia-eletrica-2024.parquet"
source25="$raw/interrupcoes-energia-eletrica-2025.parquet"
nice -n 15 python3 -B extract.py 2024 "$source24" "$private/base" > "$private/input24.json"
nice -n 15 python3 -B stream.py "$source25" "$private/annual" source-01.json > "$private/input25.json"
nice -n 15 python3 -B evaluate.py 2024 "$private/base" "$private/check24"
nice -n 15 python3 -B tabulate.py "$private/check24" 2024
nice -n 15 python3 -B verify.py "$private/check24" 2024
nice -n 15 python3 -B evaluate.py 2025 "$private/annual" "$private/check25"
nice -n 15 python3 -B tabulate.py "$private/check25" 2025
nice -n 15 python3 -B verify.py "$private/check25" 2025
nice -n 15 python3 -B direct.py "$private/annual" "$private/check25" 2025
nice -n 15 python3 -B repeated.py "$private/annual" "$private/check25" "$private/collapse"
nice -n 15 python3 -B verify.py "$private/collapse" 2025
nice -n 15 python3 -B all_fields.py "$source25" "$private/audit" source-01.json > "$private/fields.json"
nice -n 15 python3 -B halve.py "$private/annual" "$private/check25" "$private/half"
nice -n 15 python3 -B verify.py "$private/half" 2025
diff -r run24-01 "$private/check24"
diff -r run25-01 "$private/check25"
diff -r repeated25-02 "$private/collapse"
diff -r half25-01 "$private/half"
```

The 2024 projection fits in the original in-memory limit. The 2025 stream writes per-history buckets directly in batches of at most 32,768 rows. Its largest history held 28,534 selected records. This avoids a full in-memory projection above 1.5 million selected records while retaining the specified cohort. The 2024 extractor also writes the 18 weighted run lists in base/pairs.json under the private directory. Its digest is recorded in [the source check](extract24-01.json). [The independent formula implementation](direct.py) reproduced the sampled and trusted age endpoints on all 478 annual history-grid cases. Its [largest absolute difference](direct25-01.txt) for the net uniform score was below 5.56 × 10⁻¹⁷. This is a second calculation from the same source rows.

The table directories are deterministic for this environment. Network metadata, retrieval time and resource receipts may vary across runs. Use the raw-input digests, counts, labels and integer endpoints when comparing across systems.
