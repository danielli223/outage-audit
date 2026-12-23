# Reporting interruption durations from aggregated records

## Reading the revised results

The study asks whether an aggregate report settles a question about interruptions longer than eight hours. A reader accepts when at most a tenth of all interrupted time comes after the allowance. The reader rejects when more than a tenth must do so. Otherwise the answer is left open. Each number below counts histories, with a separate calculation for each observation interval. Age counts are reconstructed from the records. Neither year tests a deployed reporting system.

See the [response to the review](revision/paired-repair/README.md) for the scope of the new tests, [calculation details](revision/paired-repair/methods.md) for the rules, and [reporting costs](revision/paired-repair/draft/interfaces.pdf) with [plot values](revision/paired-repair/draft/interfaces.csv) for the trade-off between the information the publisher needs and the decisions a reader can make.

| Test at 15-minute intervals | 2024, 236 histories | 2025, 239 histories |
|---|---:|---:|
| Sampled time, outage count only | 53 | 49 |
| Sampled time, add a turnover flag | 143 | 120 |
| Sampled time, add exact continuity instead | 184 | 164 |
| Sampled time, count and six-hour age | 232 | 236 |
| Sampled time, count and ages six and twelve hours | 235 | 237 |
| Elapsed time, both ages with a trusted total, fixed rule | 230 | 228 |

The [2025 test rules](revision/paired-repair/transfer/freeze.md) were fixed after seeing 2024 but before computing any of the 2025 outcomes. Read the [transfer notes](revision/paired-repair/transfer/README.md), [coverage](revision/paired-repair/transfer/run25-01/coverage.csv) and [selective estimates](revision/paired-repair/transfer/run25-01/selective.csv). An earlier linkage exercise used fragments from two parts of the file. Removing 11 histories that touched either part left 226 of 228 sampled answers using both ages. A stock-based estimate using uniform survival made four mistakes among 216 selected answers in 2025, up from none among 213 in 2024. These counts apply to 15-minute observations.

**Repeated records matter.** Every retained 2025 record appeared an even number of times across all 18 fields. The [audit](revision/paired-repair/transfer/fields-01.json) finds 741,926 distinct rows among 1,486,056 retained records. The reason is unknown. [Halving all multiplicities](revision/paired-repair/transfer/half25-01/halving.json) left the two-age decisions unchanged at both intervals. One turnover-flag answer changed at 30 minutes. The original table keeps the archive as supplied.

## What a stronger calculation changes

The [exact checks](revision/paired-repair/exact/README.md) use all 18 cases left undecided by the earlier elapsed-time rule on the 2024 data. The [argument](revision/paired-repair/exact/proof.md) and [certificates](revision/paired-repair/exact/exact.csv) concern an anonymous model that permits reassignment and hidden activity between observations. They cannot establish which assignments would be plausible for actual customers.

At each interval one additional acceptance follows, bringing the 2024 total to 231 of 236 at 15 minutes and 225 of 236 at 30 minutes when the receiver knows total elapsed interruption time for that cohort. In the other [five and eleven cases](revision/paired-repair/exact/elapsed.csv), two complete histories give opposite answers with the same information. Each interval is assessed separately. The table above deliberately uses the same earlier rule in both years.

The [independent timing check](revision/exact-originality/README.md) constructs the opposite answers using only runs visible at sampling times. This check also verifies that the two aligned grids agree wherever both are observed. If a reader receives both grids together on this cohort, the finer grid already supplies those coarser observations.

The parallel [outage-verifier directory](../outage-verifier/README.md) provides a standard-library Python check for the sampled calculations and the examples that preserve individual ages. Anonymous time sequences could still be linked to external records. The checks below begin with the packaged anonymous inputs and saved results. They do not repeat the original raw data acquisition or establish the quality of the source data.

## Earlier exploratory analysis of 2024 records

Start with [the later age calculations and counterexamples](revision/repair-6/README.md). The design and the earlier three-count calculation below remain available. This later analysis was chosen after seeing the results. Using just the six-hour and twelve-hour counts with the total count settles 235 of 236 histories at 15 minutes and 236 of 236 at 30 minutes. These counts are simulated from the interruption records. They do not show what a live reporting system achieves.

One fixed threshold from 1, 3, 6, 12, 24 and 48 hours cannot match those totals on this panel. The examples test the same field at every time for every history. They do not rule out a custom eight-hour count, a direct answer to a known query or an adaptive report. The same guarantees concern sampled time only. With recorded interruption times the two-count calculation accepts one history at 15 minutes and two at 30 minutes that exceed the limit.

The [exploratory point estimates](revision/repair-6/models/run-01/point-summary.csv) answer a different question. An estimate can make few mistakes in the observed records even when other histories with the same report allow an opposite decision. At a quota of 213 out of 236 histories, the estimate that assumes no hidden turnover and randomly chosen survivors made zero sampled errors on each of the 15- and 30-minute grids and one on the [hourly grid](revision/repair-6/models/hourly-01/point-summary.csv). It made four, six and ten sampled errors respectively at full coverage. The choice of which histories to answer depends on the method. All these calculations used the same data that informed the comparison. The [continuous-time checks](revision/repair-6/models/run-01/continuous-summary.csv) distinguish what the sampled report establishes by itself from what follows with a trusted total of continuous interruption time.

## A separate test for elapsed time

The [continuous-time follow-up](revision/repair-7/README.md) uses counts sampled on the same grids to bound what could have happened between observations. It distinguishes reports with a trusted total for interruption time from reports without it. Read the [history-by-history results](revision/repair-7/continuous.csv) and the [calculation log](revision/repair-7/continuous-01.txt) together. Actual excess time is for checking answers. A receiver never gets that outcome as input.

The [counterexample log](revision/repair-6/witnesses-01.txt) uses three histories at two reporting intervals. Five of the six combinations yield nine examples with the opposite answer. K0103 at 30 minutes is the unchanged control.

## Check the files and calculations

Use the [combined package instructions](../AUDIT.md). From the directory containing run_checks.py, run `python3 -B run_checks.py`. Earlier separate ZIP instructions do not apply to this distribution.

## Original packet and first follow-up

Start with [the numerical index](analysis/numeric-index/index.md) for the history counts, unit-time denominators and comparison rows. [The design](full-plan.md) explains why the 2023 development panel and 2024 analysis differ. The study replays weighted interruption records observed at discrete times. Records cannot certify service at particular meters or the adequacy of physical backup equipment.

## Inspect the archived results

Run the following in the extracted directory using Python 3.11 or later. No package installation or web connection is required for this check.

```sh
python3 -B analysis/verify_evidence.py
python3 -B study/archive.py restore results recovered
python3 -B study/checks/reconcile.py recovered/run recovered/tables
```

Use a new output name in place of `recovered` for any repeat. The first command checks every archived digest, the frozen code manifest, sampled thresholds and the central counts. The second restores full anonymous summaries, including every compressed table. The third reconciles the reported counts with the per-history output. The top-level SHA256SUMS inventory identifies the packaged files. A consistency check cannot reveal errors in the original reporting.

## Repeat the analysis

[Reproduction instructions](study/reproduce.md) include input retrieval, dependency versions and replay commands. The source versions are identified in [the manifest](sources/manifest.json). Private key maps, source records and row-level diagnostics are excluded. A local rerun will make its own. The two identifier columns in the 2023 pilot table have been recoded in sorted order. Its comparison values are unchanged. Study scripts use the original analysis version. The plan and explanatory notes are reading copies with internal links and administrative material omitted.

See [data definitions](study/inputs.md), [intervals and witnesses](study/screen.md), [byte encodings](study/fields.md), [sampled decision tables](study/tables.md), [continuous time and price comparisons](study/timing-cost.md), and [references](sources/literature.md). The stored witness summaries give run counts and endpoint totals. The function `windows.witness` reconstructs the weighted histories from the source-derived stocks and carries.

## Data attribution

These tables derive from [Interrupções de Energia Elétrica nas Redes de Distribuição](https://dadosabertos.aneel.gov.br/dataset/interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao), Agência Nacional de Energia Elétrica (ANEEL), Brazil. The derived database is provided under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The 2024 selection is deterministic and covers only part of the archive. It does not support national prevalence estimates.

## Follow-up checks after the first manuscript

The original calculations above remain in the results directory. The [additional analyses](revision/repair/replication.md) used those same histories after the results were known. They are exploratory. The supplement includes derived anonymous counts at 15 and 30 minutes and material to rebuild the two extreme histories for each of the 52 unresolved cases under exact continuity. Equipment descriptors, original identifiers and paired source records are excluded.

The follow-up uses the [study environment](study/requirements.txt) with more-itertools 11.1.0 for coding examples. On a copy of the extracted archive, run the following from the outage-replay folder. Keep assertions enabled. Use an unused file name for the new table.

```sh
nice -n 15 python3 -B revision/repair/panel.py
cd revision/repair/age
nice -n 15 python3 -B audit.py run-01 ../../../results
nice -n 15 python3 -B refine.py run-01 reproduced.csv > reproduced.json
cmp reproduced.csv refined.csv
cmp reproduced.json refined.json
```

The first age audit checks the endpoint constructions and early exploratory intervals. The second calculates the final age bounds and partial combinations. The [age methods and their assumptions](revision/repair/age/README.md) give the inequalities and a comparison with the original analysis. The three-count results are in [refined.json](revision/repair/age/refined.json). See the [two small endpoint exchanges](revision/repair/replication.md) for the opposite answers in the last unresolved case. The original paired source is needed to establish that those particular intervals occur in that history. The [coding methods](revision/repair/codec/METHODS.md) and [coding results](revision/repair/codec/RESULTS.md) include analytical byte prices and a sensitivity check allowing one wrong symbol per history. A smaller number of unknown cases on a coarser grid does not imply a better measurement of continuous time.
