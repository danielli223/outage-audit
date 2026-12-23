# Exploratory evidence on emergency records and geography

These are checks after seeing the main results. They do not replace the 2024 cohort, change attribution in the predeclared analysis or establish customer or incident identity. They test whether the release in hand supports that attribution.

## What the 2024 release contains

On 22 December 2026 we inspected ANEEL’s [annual emergency records](https://dadosabertos.aneel.gov.br/dataset/ocorrencias-emergenciais-nas-redes-de-distribuicao). The [2024-labelled Parquet](https://dadosabertos.aneel.gov.br/dataset/ced06b4c-45a5-4cae-8a7e-f576ffc3b412/resource/ef1d1ae6-39f1-4d9c-ace8-3c5024ca777a/download/ocorrencias-emergenciais-rede-distribuicao-2024.parquet) had 398,339,001 bytes. Its generation field is 26 November 2026. The footer supplies minimum and maximum start dates and null counts for each of 50 row groups. The [metadata log](metadata-01.jsonl) covers all 11,580,049 rows, with zero null starts, earliest 1 January 2025 00:00:00 and latest 31 December 2025 23:59:51. The other eight annual Parquet links for 2017 through 2025 return the same start range and row count. Byte sizes and footer hashes differ. These are file statistics, not a full rescanning of the underlying dates. The release labelled 2026 changes the start field and includes empty strings.

The [alternative 2024 ZIP](https://dadosabertos.aneel.gov.br/dataset/ced06b4c-45a5-4cae-8a7e-f576ffc3b412/resource/d6024771-f068-414a-8476-656e5fb83aea/download/ocorrencias-emergenciais-rede-distribuicao-2024.zip) has 351,971,255 bytes. The first 524,288 compressed bytes gave [17,857 complete CSV rows](zip-01.txt), all with 2025 opening dates. Only this prefix was examined. It cannot exclude 2024 elsewhere in the ZIP. The release has no verified 2024 coverage in the checks performed. Never infer a mismatched year from the modification date alone.

The [historical dictionary, pp. 2–3](https://dadosabertos.aneel.gov.br/dataset/ced06b4c-45a5-4cae-8a7e-f576ffc3b412/resource/8cbcef2a-fd4d-4e54-8f72-1a3a3e942314/download/dm-ocorrencias-emergenciais-nas-redes-de-distribuicao.pdf) distinguishes occurrence ID, associated interruption number, group, time and operator. Its group field is NumConjunto, while the file calls it IdeConjUndConsumidoras. Its CodIBGE description refers to a state code, whereas the catalogue describes municipalities and the 2024-labelled Parquet has seven-digit codes. The [interruption dictionary](https://dadosabertos.aneel.gov.br/dataset/ccb25653-f07b-4f28-84c2-62a89d1f5a56/resource/101e4650-6a02-4f1f-8034-4c267b1ea462/download/dm-interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao.pdf) provides an order, with no guarantee it is an occurrence ID. [AGERGS ¶¶43–45, p. 14](https://agergs.rs.gov.br/upload/arquivos/202511/25112623-nota-tecnica-9-2025-degip-agergs.pdf#page=14) describes crew-related splits before 2025, format changes in both identifiers during 2023–25 and 181 referenced interruptions missing in 2025 for the audited utility. Do not generalize that practice nationwide.

## Search for usable earlier releases

The public catalogue search covered occurrences, declared emergencies, municipal coding, geographic data, interruption files, continuity and emergency-response indicators. Queries included the exact 2024 ZIP and Parquet names, DscNumInterrupcao, NumOcorrencia, arquivo histórico ANEEL 2024, relação conjuntos municípios and versões anteriores. Catalogue ZIP and Parquet records created in March 2024 and June 2026 point to November 2026 releases. The earlier indexed resource pages led back to the same resource IDs. Both CKAN resource records showed inactive DataStore. The two DataStore probes returned HTTP 404. Package activity, activity and revision actions returned HTTP 400, unknown action. Dataset activity and history pages returned 404. Wayback availability queries for both exact download addresses as of 1 September 2026 returned empty snapshot objects. CDX queries for status 200 for each URL returned empty results. This does not prove that no historical copy exists.

[Response-time indicators](https://dadosabertos.aneel.gov.br/dataset/atendimento-ocorrencias-emergenciais) are monthly group aggregates. [Declared emergencies](https://dadosabertos.aneel.gov.br/dataset/evento-situacao-de-emergencia) begin in 2026. [Continuity indicators](https://dadosabertos.aneel.gov.br/dataset/indicadores-coletivos-de-continuidade-dec-e-fec) cannot identify which order a crew attended. [Geographic network data](https://dadosabertos.aneel.gov.br/dataset/base-de-dados-geografica-da-distribuidora-bdgd) do not themselves supply an order-to-customer assignment. The more limited question of municipality ambiguity is separately measurable.

## Reproduction conditions

Use Python 3.11.11, PyArrow 25.0.1, a single process with priority +18 and no optimization. Run each command separately. Inside this folder use the following commands, adapting paths to the archived layout. Choose a new private directory for the sparse file fragments and never distribute it. The optional keymap is the original protected two-part code-to-pseudonym map produced by the study. Recreate it only from the same verified interruption release and original sorted panel rules. The code discloses no row labels. Public resource addresses identify the datasets.

```sh
nice -n 18 python3 -B metadata.py
nice -n 18 python3 -B zip_sample.py
nice -n 18 python3 -B scope.py ../../../results/run/inputs.json
nice -n 18 python3 -B link.py "$PRIVATE_NEW_DIRECTORY"
nice -n 18 python3 -B geography.py "$PRIVATE_KEYMAP_JSON" ../../../results/tables/sampled-decisions.csv
```

Metadata hash values identify the catalogue response or indicated footer bytes. For a Parquet footer the hash covers serialized metadata, length and terminal magic. Range hashes cover only the requested bytes. The scripts do not claim a full-file digest. Official addresses are mutable. A different range hash, edition, schema or row-group ordering requires a fresh compatibility check, even if instructions still execute. A changed resource cannot reproduce the same evidence by name alone. The historical occurrence dictionary SHA-256 is `e3115f6d117eaca13d91f5d125c34094dcac1ee0aab8e780684486200f39aa24`. The [geographic dictionary](https://dadosabertos.aneel.gov.br/dataset/db9c9f60-b3b5-4504-9dfe-2637922d53ce/resource/dc85ecd2-4aca-4b1b-a69e-f1ec1b82d811/download/dm-indqual-municipio.pdf) SHA-256 is `0883d2f20fe961159abda98612e091a38234c4917781799b90275a56f3a90fb7`.

## How much could the 2024 file validate?

The [central directories](central-02.txt) for the 2024 and 2025 ZIPs each list one CSV named for the stated year. Both give 3,349,702,047 uncompressed bytes. Different checksums and compressed sizes rule out byte identity. This is supporting metadata only. The initial central-directory script missed a function argument and stopped before its network call. The corrected version produced the recorded comparison.

In the Parquet statistics, none of the 689,814 study starts can be equal to an emergency opening. A distinct test allows positive time overlap without equal starts. Even ignoring all identifiers, at most the [399 interruption rows extending into January](scope-01.txt) could overlap at all. Their time after New Year accounts for at most 144,840,668,000 of 522,985,076,729,000 continuous unit-ms, or 0.0277%. This bounds simultaneous time, not the full durations of rows that could overlap. Later openings may still refer to earlier interruptions. Matching strings alone across years cannot establish that relation. This leaves the 2024 order proxy, including 17,077 multi-end orders and 201,496,904 of 580,078,387 sampled unit-ticks, without independent incident validation. No historical occurrence-based replacement for the nine demanding gains is reported. Neither an order nor an occurrence establishes which customers were affected.

## Independent geographic check on the 2024 panel

The [INDQUAL municipality file](https://dadosabertos.aneel.gov.br/dataset/indqual-municipio) links group codes to municipal codes. The [readback](geography-01.txt) uses the actual CSV field IdeConjUnidConsumidoras and counts distinct positive numeric CodMunicipio within numeric group codes. The sole date is file generation on 5 December 2026. There is no operator or effective period. The study’s 236 operator–group histories have 236 distinct group codes, all present in the crosswalk.

| Municipal codes per group | Histories | Operators | Sampled unit-ticks | Additional flag decisions | Demanding gains |
|---|---:|---:|---:|---:|---:|
| One | 51 | 24 | 124,584,703 | 18 | 2 |
| Multiple | 185 | 34 | 455,493,684 | 72 | 7 |

Operators may appear in both rows. Among 1,104 linked municipality codes, 87 link to multiple sampled groups. No single-municipality study group has a reciprocal one-to-one code in the entire crosswalk. Historical turnover can contribute to multiplicity. This is evidence about ambiguity in assigning locations, without a basis to divide interruptions among municipalities, assert simultaneous geographic coverage in 2024 or reconstruct neighborhood-level age reports. The subgroup counts are descriptive and were calculated after observing the main results.

## Exploratory linkage outside the cohort

The [2025 occurrence](https://dadosabertos.aneel.gov.br/dataset/ced06b4c-45a5-4cae-8a7e-f576ffc3b412/resource/6adda6b2-2e24-4637-8689-f48787847e8b/download/ocorrencias-emergenciais-rede-distribuicao-2025.parquet) and [2025 interruption](https://dadosabertos.aneel.gov.br/dataset/ccb25653-f07b-4f28-84c2-62a89d1f5a56/resource/691de320-cb3d-471b-b9ec-8c1b86af8c83/download/interrupcoes-energia-eletrica-2025.parquet) releases permit a limited check on the identifier assumption. Both have starts from January through December 2025. File dates differ, 26 and 12 November 2026 respectively. We examined the first two distinct operators in occurrence-file order admitting a single-operator segment on each side with matching numeric operator, overlapping group-code ranges and overlapping starts. The zero-based occurrence/interruption row groups are 2/3 and 5/10. We kept the whole calendar months inside each pair's common start range. Segment boundaries need not delimit all reports for any month. We did not assume each segment is complete or representative.

We compared nonempty trimmed NumOrdemInterrupcao with DscNumInterrupcao within the same numeric operator and group, excluding literal zero, absent occurrence IDs, invalid intervals and nonpositive interruption weights. Count each order, occurrence and association within group. Two intervals overlap when their intersection has positive duration. No duplicate collapse, copied weights or synthetic customer assignments enter the comparison. Counts maintain the same unit in each row. The [direct result](link-01.txt) and [post hoc alternatives](alt_timing-01.txt) give the following.

| Check | First pair, July–September | Second pair, February–May |
|---|---:|---:|
| Groups on both sides | 98 | 115 |
| Eligible emergency rows | 120,445 | 176,234 |
| Interruption rows before filtering | 52,100 | 113,353 |
| Eligible interruption rows | 52,100 | 107,047 |
| Distinct orders | 26,050 | 48,310 |
| Matched orders via associated number | 0 | 39,948 |
| Multiple-end orders | 0 | 2,177 |
| Matched multiple-end orders | 0 | 1,582 |
| Matched interruption rows | 0 | 87,450 |
| Matched rows with positive overlap | 0 | 87,448 |
| Matched rows with both clocks equal | 0 | 77,222 |
| Orders matching occurrence ID instead | 14,874 | 39,948 |
| Rows with positive overlap using occurrence ID | 29,748 | 87,448 |

All number fields used for matching were populated and none was the literal zero. In the second pair 6,306 interruption rows lacked positive weight. No matched associated number linked to multiple occurrence IDs. Within group, no observed occurrence ID linked multiple matched orders. Of 1,582 matched multi-end orders in that pair, 1,581 had an overlapping occurrence for every row. Of the 87,448 overlapping rows, the occurrence opened earlier for 4,252, at the same instant for 83,194 and later for two. Even a number match does not supply a reliable unit clock.

The first pair had 32,137 occurrence IDs repeated in their groups and the second had zero. Permitting case, punctuation and numeric leading-zero differences recovered no additional orders in either pair. Ignoring numbers yields 43,608 rows with at least one same-group exact-clock coincidence in the first pair, 30 with multiple associated numbers. Exact times alone cannot establish identity. Comparing the order directly to NumOcorrencia instead recovered 14,874 orders there, covering 29,748 overlapping rows and 27,098 exact endpoint matches. This demonstrates sensitivity to field choice. These two slices cannot estimate nationwide match rates, establish a universal identifier conversion, quantify the reason for nonmatches or resolve the 2024 attribution. No row-level material is included.

Additional commands, run the final one on the same private fragments created by link.py.

```sh
nice -n 18 python3 -B end_record.py
nice -n 18 python3 -B alt_timing.py "$PRIVATE_NEW_DIRECTORY"
```

The timing check repeats the preliminary alternate-number check and adds overlap under the alternate field. To share the source loader with that check, the directory creation in link.py was made conditional on running as a script. Direct execution still requires a fresh private directory. The named segment selections and source ranges are fixed for these versions. The data checks each ran in one low-priority process with single-threaded Arrow and fixed CPU, wall and memory guards. The largest recorded peak was 417,710,080 bytes. Occurrence linkage used 25,734,699 transferred bytes, including two footer requests. The undated crosswalk used an additional 2,182,847 bytes.
