# Replaying the interruption reports

The analysis uses a deterministic subset of public records. All comparisons are paired by reporting group and operator, with equal weight per history for the primary contrast. Counts of affected units weight the duration calculations. The reported years are start years. Preserve the end of each episode even if it extends into the next year.

## Inputs and rights

The data are **Interrupções de Energia Elétrica nas Redes de Distribuição** from [Agência Nacional de Energia Elétrica, Brazil](https://dadosabertos.aneel.gov.br/dataset/interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao), made available under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The authors of this analysis derived the tables from those records. Use the same attribution and license for reuse of the derived database. The [manifest](../sources/manifest.json) fixes each version and source URL. The download includes 2023, 2024 and the data dictionary. If a file changes, recover the cited bytes or label the result a new replication. The loader stops on a different hash. Source codes, operator strings, order IDs and row-level audits belong in a private directory.

## Reproduction

Use Python 3.11.11 with [these package versions](requirements.txt). In a fresh environment run the following from the directory containing this file. The commands produce a new set of results. Directories for new runs must be absent. Preserve earlier attempts.

```sh
python3 -m pip install -r requirements.txt
python3 ../sources/fetch_verified.py ../raw
python3 -B checks/classes.py
python3 -B batch.py --mode pilot --data ../raw --out ../dev --private ../private-dev
python3 -B checks/bridge.py ../dev
python3 -B summarize.py ../dev ../dev-tables
python3 -B batch.py --mode study --data ../raw --out ../replay --private ../private-run
python3 -B summarize.py ../replay ../replay-tables
```

The original internal run also required an independently verified plan, test evidence and the workflow launcher. These standalone replication commands do not reproduce review history. The study command reads all rows in one column projection in batches of at most 32,768. It sets one thread for array libraries and both Arrow pools. It turns off Arrow prefetching and parallel batch reads. An outer loop handles one key at a time and pauses based on cumulative CPU time. Expect 32% of one core over a completed run. A single batch can briefly use a core. The default time guard is 1,800 seconds. The RAM high-water guard is 1,450 MiB with a separate working allocation estimate. At least 12 GiB of free disk space must remain available before launch. A stop preserves completed rows. Only a fully reconciled run writes `complete.json`. The table generator rechecks its hashes and totals.

This packet replaces the two development key fields with sorted anonymous labels. The archived analysis uses the predeclared selection and exclusions in the [plan](../full-plan.md). Earlier development is separated by year and by group code. The development panel selects the first 32 sorted keys in the original pilot residue. Run `checks/bridge.py` on that panel only. It compares the improved implementation under the former relaxed year-end rule against the original paired totals, both endpoint calculations, forced estimates and selected byte totals. The primary study instead enforces the start-year constraint after the first tick on or after January 1 of the next year.

## Reading the records

- [Cohort and sensitivity controls](inputs.md) describe the selection, data dictionary and counts in `inputs.json`, with omissions and exclusions in `treatments.json`.
- [Numerical engine](screen.md) describes the anonymous per-key output in `records.jsonl`. A key starting with K is one operator–group history. O identifies an operator. The sorted codes are local to each replay. `reused` identifies the same retained rows within a single key. These rows have identical eight-hour target results. Each baseline record provides all requested horizon and threshold combinations.
- [Representations](fields.md) describe the counts, five byte layouts and exact decoding. The reported sizes are incremental to the public stock stream, calendar, identifiers, order of messages and conventions.
- [Sampled decision tables](tables.md) contain counts and exposure shares. The pooled population has one record per operator. Deleting an entire operator sums the unchanged per-key results among the other operators.
- [Continuous outcomes and costs](timing-cost.md) explain the other tables. A blank ratio means no denominator. A zero means a defined count or share equaled zero.

The reports include accepted, rejected and unresolved screens. The direct paired calculation is the sampled reference. The continuous reference uses the dates and weights as reported. Neither reference recovers unique persons, meter histories or physical service conditions. Do not apply a certificate at one sampling cadence to another without an independent check.
