# Audit of aggregate interruption reports

This reproducibility package accompanies *What Can Aggregate Outage Reports Certify About Long Interruptions?* The database derives from Agência Nacional de Energia Elétrica, Brazil, [interruption archive](https://dadosabertos.aneel.gov.br/dataset/interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao) and [emergency archive](https://dadosabertos.aneel.gov.br/dataset/ocorrencias-emergenciais-nas-redes-de-distribuicao), under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Locally numbered reports can be linkable to public information. Handle row-level material with care. They do not verify a live feed or individual customers.

## One-command offline check

Extract the archive. From this directory run the command below under Python 3.11 on macOS or Linux with NumPy 2.3.4, SciPy 1.16.3, PyArrow 25.0.1 and pandas 2.3.3. Other study tasks use the pinned packages in outage-replay/study/requirements.txt. Keep assertions enabled and over 12 GiB of free space as required by the inherited guard. Tests use temporary output and run sequentially at reduced priority. No internet connection or solver is needed to verify supplied solutions.

```sh
python3 -B run_checks.py
```

The entry point verifies each packaged digest, reproduces 104 exact-carry witnesses and the age counterexamples, checks all 72 earlier integer optimization assignments against dual prices, validates 16 single-age problems and five sampled pair problems in the follow-up plus 28 further tests on cleaned or modified records, reconstructs opposite continuous histories, and verifies the full table of continuous certificates. It compares age and flag outcomes, order partitions, payloads and subgroup tables against the included records. It does not re-acquire the raw data, check the human provenance of a publication or test a deployed system. See outage-verifier/verify.py for a separate standard-library-only sampled check.

## Source identity and chronology

| ANEEL annual Parquet | SHA-256 |
|---|---|
| 2023 | fc9f9413fd440d5e50ab477ec18cf8feafd083197785d63859f629379d051d6e |
| 2024 | efc99645fb2a7d55f5ce2f6f2b080c83282a95a412b1667a8b50d1ef32b09819 |
| 2025 | 9dac58b9b3c1f5eb5633dd853dc0f203bd9a703bedd1f41c968889a1a7e6eea5 |

The study’s original protocol SHA-256 was 0934086ae899b217c45905e1575e49f721f0c91b0111ef5f355743281d4d698d. See outage-replay/full-plan.md for its scientific reading copy, outage-verifier/protocol.txt for dated excerpts and outage-replay/study for the actual code. Private administrative material is omitted. The 2025 freeze is in outage-replay/revision/paired-repair/transfer/freeze-original.txt, SHA-256 913a2476a1703b835314552e7a2e49ba3f787a49b74f1b76cd5882c155a5be96. Earlier contact with two fragments is documented there. Internal dates are not a public registration. The earlier emergency comparison used byte ranges identified in outage-replay/revision/repair-6/occurrences/link-01.txt. The complete 2025 emergency archive was subsequently retrieved and checked against all those ranges. Its SHA-256 was 9de05927f181c241993610d73ed41263096be30f9f4fa858b83dc81cddd96801.

## What to inspect

Under outage-replay, revision/paired-repair/exact contains the optimization, solution files and continuous timing checks. The two aligned grids are separate inputs. The original maximality result there covers both ages with trusted exposure in 2024. See METHODS.md for the later single-age and transfer checks. No probability distribution over missing episode links is assumed. See revision/paired-repair/transfer for the annual fixed-rule comparison.

The new work is exploratory. See cycle-2/evidence/protocol.md, sources.md and the later update.md and further.md for the exact scope and limitations of the exploratory tests. In ticks-01 each compressed input contains five integer vectors of first tick, excluded end tick, unit weight, local order and multiplicity. A row with equal endpoints contributes no sampled time. A distinct 2025 decoded row occurs once in that file with its observed multiplicity. A row with the same sampled fields may appear separately. The overlap flag comes from the original trimmed reporting abbreviations. The scripts do not infer new operators from the local pseudonyms. The linked and restricted tables use separate emergency evidence and require the raw sources for cross-file matching. The offline calculation replays the conditional restrictions directly from anonymous matched ticks. It also checks every dated query table and the integer halving sensitivity. It cannot authenticate a match or independently deduplicate the raw fields without the original data.

## Optional replay from raw sources

Use the files with the exact hashes above, kept outside this package. Input directory names are 2024.parquet and 2025.parquet, with emergency.parquet for optional linkage. The source step validates the selected emergency byte ranges. From outage-replay/cycle-2/evidence run the following in a new protected working area. Each work path named below should be absent initially. Adjust paths as needed. The annual reader uses full source files and more space than the offline tests. Do not redistribute its intermediate files.

```sh
nice -n 15 python3 -B recreate.py /private/input /private/projections
nice -n 15 python3 -B paired_checks.py /private/projections /private/new-tables
nice -n 15 python3 -B daily.py /private/projections /private/new-prices
nice -n 15 python3 -B linked.py /private/projections /private/new-linked
nice -n 15 python3 -B restricted.py /private/projections /private/new-restricted
nice -n 15 python3 -B segment_weight.py /private/projections /private/new-segments
nice -n 15 python3 -B annual.py /private/projections /private/new-annual /private/input/emergency.parquet
nice -n 15 python3 -B export_matches.py /private/projections /private/new-matches /private/input/emergency.parquet
```

Compare results with tables-01, daily-01, linked-01, restricted-01, alt-02, annual-02 and matches-01. Check the emergency source digest printed by the last two commands. A change in any source release may invalidate the check. The last five commands need emergency.parquet. The raw file path is optional and was not exercised end to end for this revision. The reported results used archived projections of the same study, the retained emergency segments and the complete emergency archive. The optional source reader verifies those external inputs independently of the derived offline records. The earlier README files describe prior standalone packages and original source processing.

## Additional exploratory checks

From outage-replay/cycle-2/evidence the script six_exact.py accepts check six-exact-01 for the verified single-age comparisons. The script pair_transfer.py accepts check pair25-01 for the 2025 sampled pair. The top-level command calls both. Replacing check with solve and changing the directory argument to a fresh target is an optional calculation with the original SciPy version and the single-process limits. Invoke each script with nice -n 18 python3 -B and assertions enabled. The exact arithmetic checks do not invoke an optimizer. The script dated_single.py extends the original dated.py with the 12-hour series, and correction.py uses recorded estimates from the annual transfer. Their outputs are checked independently against the archived rows. The reports are simulated from annual data. No live field validation is included.


## Sampled sensitivity comparisons

The original 2024 treatment rows are in outage-replay/revision/paired-repair/transfer/run24-01/treatments.csv. The original simpler rules gave 231/232 and 233/234 decisions after omitting multi-end orders, 232/231 and 235/236 after collapsing equal times and weights, and 134/134 and 136/136 on Clean histories. Each comparison gives six hours alone then the pair, with 15/30 minutes in each case. A later exploratory check solved both sampled endpoints on the 22 single-age and six pair abstentions. The resulting counts are 231/233 and 233/234 for omission, 233/233 and 236/236 for collapse, and 135/135 and 136/136 for Clean. The collapsed K0103 quarter-hour pair upper 43,333 of 433,444 forces acceptance while elapsed exposure rejects at 39,003,180,000 of 386,887,380,000. The earlier sampled counterexample no longer reverses the collapsed decision.

Under outage-replay/cycle-2/evidence, treated-inputs-01 contains the projected stock and three age vectors for the 22 relevant grids. The checker compares both totals with the original table, verifies integer assignments and dual prices in treated-01, compares elapsed outcomes, and requires exact agreement with treated-check-01.log. The entry point runs this test. The projections were created using treated-offline.py in project mode after applying the exact treatment to the earlier cache before sampling. The separate treatment and raw input check in treated.py requires the original private 2024 transfer cache and is outside the offline checker. No comparison optimizes these treatments in continuous time.


## Further offline checks

See METHODS.md for a guide to the additional calculations. The top-level command also checks the shifted bounds and opposing elapsed histories for the 84 six-hour and 31 transfer-pair abstentions in elapsed-01, reconstructs the margins, recurrent-operator strata and withheld cells in release-02 and checks losses-01.csv against decision-level records. The original four source digests are in source-identity-01.txt. From outage-replay/cycle-2/evidence the optional source_identity.py expects the path to AUDIT.md and the four original Parquet files as arguments. The optional segment_funnel.py takes the rebuilt projection directory and a placeholder output path as arguments and prints first-segment counts for comparison with segment-funnel-01.csv. Both optional procedures need the original source material. The offline command does not download it.


## Additional archived comparisons

The same command checks the two exploratory programs prior_scores.py and elapsed_singles.py against the three tables in outage-replay/cycle-2/evidence/comparisons-03. It rebuilds all 605 pairs of opposing histories for the six standard single ages in the near-threshold strata, the two-cohort boundary results and the matched quota and loss comparisons. See METHODS.md section 7. All calculations use existing public derivatives. These tests do not train a model, infer identity across years or collect operational costs.
