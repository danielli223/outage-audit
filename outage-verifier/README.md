# Independent check of the sampled witnesses

This verification package accompanies *What Can Aggregate Outage Reports Certify About Long Interruptions?* It needs Python 3.9 or newer, uses only the standard library and makes no network calls. From this directory run

```sh
python3 -B verify.py
```

Keep assertions enabled. Compare the resulting text with [expected.txt](expected.txt). Add `--paced` on Unix to cap average CPU use at about a third of a core and check memory and elapsed time. The checker reads only the files here. It does not change them.

## Inputs and limits

* [ledger.csv](ledger.csv) has one row per history and grid. C and E are total and excess continuous unit-milliseconds, T and P are sampled unit-ticks. P suffixes are allowance hours. The 15-minute menu includes 2, 4, 8, 12 and 24 hours. At 30 minutes only 8 hours was recorded. Empty cells mean unevaluated. The suffixes lo and hi give endpoints. The block column gives the lower bound using maximal positive blocks, with the same window upper. A accepts, R rejects, ? abstains. The basic, convex and planned columns successively use the six standard ages for bracketing, convexity and original time windows. The later six and both bounds use only six hours and the six/twelve pair respectively. Tolerance is inclusive at 10%.
* [changes.csv.gz](changes.csv.gz) encodes each ledger row in order. Each nonnegative tick lists the number of sampled starts and ends, including replacements. Other ticks before n have neither. The row (-1,0,0) ends a history. At n all remaining runs end. x equals previous stock less ends plus starts, r equals previous stock less ends. Nonnegative counts, support and T are checked.
* [cases.csv.gz](cases.csv.gz) gives three full paired histories on both grids as anonymous key, minutes, first occupied tick, positive length and multiplicity. It includes all runs, without operator names, interruption numbers, order, equipment, customer or location identifiers. These time series could be linkable to public records. The counts represent aggregate public interruption records. No personal identifiers are supplied. Avoid attempts to identify individuals.
* [protocol.txt](protocol.txt) records the original study date and excerpts from its decision criteria. The paired review prompted the checker and the separate integer-tick search. Neither was in the initial protocol.

The checker constructs the actual runs by ending whole or partial weighted batches from either end of a queue, then reducing them to lengths. It checks both extrema for exact, flag and stock at every recorded allowance, including the 104 witnesses for the 52 exact abstentions at 15 minutes. For the stock lower bound, all units restart each tick through J, so only post-J ticks can contribute. At 10% it searches the five discrete choices (none is separate) and, for upper bounds at 15 minutes, the entire integer domain by monotone bisection from zero to the longest extremal run. It recalculates all Table I labels and sums from ledger endpoints. It does not derive the other fields' endpoints from the raw data or independently confirm the source pairing. Continuous comparisons use observed durations, not guarantees about missing continuous histories.

The paired cases are checked against the changes. An age at least h hours means occupancy in the same run h hours earlier, including equality. The two K0103 exchanges together preserve all six published ages and exact carries at 15 minutes. The 30-minute K0103 data are a reference control. For K0048, each short run is split into single ticks, preserving all three high age counts. For K0153 the checker reconstructs each one of the three lower series separately, verifies every nonnegative spare count and fills the tail by runs starting at J. The code verifies each altered report tick by tick, requires legal support and checks the reversal against the exact integer denominator. Witnesses establish compatibility under divisible anonymous integer counts only.

## Source replay conventions

The [ANEEL concessionaire interruption archive](https://dadosabertos.aneel.gov.br/dataset/interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao) annual Parquet files have these SHA-256 fingerprints.

* 2023 development, `fc9f9413fd440d5e50ab477ec18cf8feafd083197785d63859f629379d051d6e`.
* 2024 study, `efc99645fb2a7d55f5ce2f6f2b080c83282a95a412b1667a8b50d1ef32b09819`.

Group by positive numeric IdeConjuntoUnidadeConsumidora g then nonempty trimmed SigAgente. Sort ascending by that tuple. In 2023 take the first 32 keys with g mod 101 equal to 23. In 2024 take all keys with g mod 13 equal to 7 and g mod 101 different from 23. K is one-based rank within the chosen panel. Keep rows with an in-year DatInicioInterrupcao, strictly later DatFimInterrupcao and positive NumUnidadeConsumidora. Preserve copies and all tails. No carry-in. Convert local civil times to milliseconds after January 1 midnight. Round both endpoints up to tick indices. Count occupied ticks from the rounded start through the tick before the rounded end. If these indices coincide, omit this run from stocks, starts, ends and age counts, retaining its continuous contribution. Accumulate each remaining weight at the first index and remove it at the end index. J is the next January 1 at midnight, tick 35,136 or 17,568 in leap year 2024. Later starts are impossible. Outside each history pad with zeros. Do not infer operational service quality from reassignments.

Derived from Agência Nacional de Energia Elétrica, Brazil. The source database is available under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The derived database retains that license. The supplied counts come from historical records. They do not establish independent field validation.
