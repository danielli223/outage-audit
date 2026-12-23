# 2024 numeric index · protocol §§4–8

Internal lookup for the [2024 study](../../full-plan.md). Source data from Agência Nacional de Energia Elétrica, Brazil, [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). See [input controls](../../study/inputs.md), [sampled tables](../../study/tables.md) and [timing and prices](../../study/timing-cost.md).

Run `python3 -B build.py` here using Python 3.11 with assertions enabled. Inputs are [results/archive.json](../../results/archive.json) and its archived outputs. SHA-256 of the manifest is `e2e3c3dcebaeb5d85ef2b1397150168fb54cb112225771aa0002546dfed85243`. L is the physical CSV line including header line 1. Multipart locators give part number/line. A range plus a row filter selects only matching rows. Each CSV extract includes source locators. Decimal display uses six significant digits. — means undefined or inapplicable. A literal zero is measured. Fractions are on 0–1 unless marked pp or %. A/R/U denotes accept, reject and abstain.

Default filter is variant=base, hours=8, p=10, minutes=15, unit=key. N=236 keys, 38 operators, T=580078387 sampled unit-ticks (145019596.75 unit-hours), P=169196753 sampled excess ticks. Every share uses these denominators unless a table specifies a subset, alternate grid, replay or operator target. Convert T to unit-hours by multiplying by grid minutes/60. C and E in input and timing records use continuous unit-ms. C in sampled coverage is the settled fraction.

[Decisions and ages](#decisions) · [Prices](#prices) · [Subsets and attribution](#subsets) · [Witnesses](#witnesses) · [Menu and timing](#timing) · [Support and weights](#support) · [Input controls](#controls) · [Replays](#replays) · [Operator comparisons](#operators)

<a id="decisions"></a>

## §4 · Decisions and sharp versus matched block calculations

[sampled-coverage.csv](../../results/tables/sampled-coverage.csv) Primary rows. Δ is the pp change from each row’s own stock reference. New/lost are counts against that reference. Exact+/− counts exact-only and method-only settlements. Paired+ counts additional paired settlements over this method. The demand rows are auditor masks.

| L | method | A/R/U | settled | settled_T | C | C_weighted | new/lost | Δ/weightedΔ | exact+/− | paired+ | false_A/R |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | paired | 78 / 158 / 0 | 236 | 580078387 | 1 | 1 | 183 / 0 | 77.5424 / 89.9925 | 0 / 52 | 0 | 0 / 0 |
| 3 | stock | 53 / 0 / 183 | 53 | 58051561 | 0.224576 | 0.100075 | 0 / 0 | 0 / 0 | 131 / 0 | 183 | 0 / 0 |
| 4 | flag | 53 / 90 / 93 | 143 | 352205315 | 0.605932 | 0.607168 | 90 / 0 | 38.1356 / 50.7093 | 41 / 0 | 93 | 0 / 0 |
| 5 | balanced | 54 / 0 / 182 | 54 | 59731106 | 0.228814 | 0.102971 | 1 / 0 | 0.423729 / 0.289538 | 130 / 0 | 182 | 0 / 0 |
| 6 | small | 53 / 66 / 117 | 119 | 328056216 | 0.504237 | 0.565538 | 66 / 0 | 27.9661 / 46.5462 | 65 / 0 | 117 | 0 / 0 |
| 7 | uniform | 56 / 0 / 180 | 56 | 62714494 | 0.237288 | 0.108114 | 3 / 0 | 1.27119 / 0.803845 | 128 / 0 | 180 | 0 / 0 |
| 8 | reserved | 56 / 109 / 71 | 165 | 402692810 | 0.699153 | 0.694204 | 112 / 0 | 47.4576 / 59.4129 | 19 / 0 | 71 | 0 / 0 |
| 9 | dyadic | 56 / 119 / 61 | 175 | 436138222 | 0.741525 | 0.751861 | 122 / 0 | 51.6949 / 65.1785 | 9 / 0 | 61 | 0 / 0 |
| 10 | sqrt | 56 / 122 / 58 | 178 | 441666080 | 0.754237 | 0.76139 | 125 / 0 | 52.9661 / 66.1315 | 6 / 0 | 58 | 0 / 0 |
| 11 | exact | 57 / 127 / 52 | 184 | 454335073 | 0.779661 | 0.78323 | 131 / 0 | 55.5085 / 68.3155 | 0 / 0 | 52 | 0 / 0 |
| 12 | stock_block | 53 / 0 / 183 | 53 | 58051561 | 0.224576 | 0.100075 | 0 / 0 | 0 / 0 | 131 / 0 | 183 | 0 / 0 |
| 13 | flag_block | 53 / 14 / 169 | 67 | 129697264 | 0.283898 | 0.223586 | 14 / 0 | 5.9322 / 12.351 | 117 / 0 | 169 | 0 / 0 |
| 14 | balanced_block | 54 / 0 / 182 | 54 | 59731106 | 0.228814 | 0.102971 | 1 / 0 | 0.423729 / 0.289538 | 130 / 0 | 182 | 0 / 0 |
| 15 | small_block | 53 / 7 / 176 | 60 | 124504503 | 0.254237 | 0.214634 | 7 / 0 | 2.9661 / 11.4559 | 124 / 0 | 176 | 0 / 0 |
| 16 | uniform_block | 56 / 0 / 180 | 56 | 62714494 | 0.237288 | 0.108114 | 3 / 0 | 1.27119 / 0.803845 | 128 / 0 | 180 | 0 / 0 |
| 17 | reserved_block | 56 / 26 / 154 | 82 | 201962818 | 0.347458 | 0.348165 | 29 / 0 | 12.2881 / 24.8089 | 102 / 0 | 154 | 0 / 0 |
| 18 | dyadic_block | 56 / 26 / 154 | 82 | 195243341 | 0.347458 | 0.336581 | 29 / 0 | 12.2881 / 23.6506 | 102 / 0 | 154 | 0 / 0 |
| 19 | sqrt_block | 56 / 32 / 148 | 88 | 231316693 | 0.372881 | 0.398768 | 35 / 0 | 14.8305 / 29.8693 | 96 / 0 | 148 | 0 / 0 |
| 20 | exact_block | 57 / 33 / 146 | 90 | 235547745 | 0.381356 | 0.406062 | 37 / 0 | 15.678 / 30.5987 | 94 / 0 | 146 | 0 / 0 |
| 21 | age_basic | 45 / 91 / 100 | 136 | 389327038 | 0.576271 | 0.671163 | 94 / 11 | 35.1695 / 57.1087 | 50 / 2 | 100 | 0 / 0 |
| 22 | age_convex | 66 / 125 / 45 | 191 | 501534394 | 0.809322 | 0.864598 | 139 / 1 | 58.4746 / 76.4522 | 11 / 18 | 45 | 0 / 0 |
| 23 | age_tight | 76 / 146 / 14 | 222 | 560762172 | 0.940678 | 0.966701 | 169 / 0 | 71.6102 / 86.6625 | 1 / 39 | 14 | 0 / 0 |
| 24 | age_tail | 78 / 158 / 0 | 236 | 580078387 | 1 | 1 | 183 / 0 | 77.5424 / 89.9925 | 0 / 52 | 0 | 0 / 0 |
| 25 | demand_only | 53 / 9 / 174 | 62 | 151250693 | 0.262712 | 0.260742 | 9 / 0 | 3.81356 / 16.0666 | 122 / 0 | 174 | 0 / 0 |
| 26 | demand_removed | 53 / 64 / 119 | 117 | 255626522 | 0.495763 | 0.440676 | 64 / 0 | 27.1186 / 34.06 | 67 / 0 | 119 | 0 / 0 |

[sampled-decisions.csv](../../results/tables/sampled-decisions.csv) Primary key labels L2–237. [sampled-widths.csv](../../results/tables/sampled-widths.csv) uses variant=base, hours=8 for key-level mass components. L columns below refer to sampled-coverage.csv. Widths are fractions, while exact W, sharp extra and matched slack use ticks. Window-only settlements compare each field to its block on the same keys.

| L-window/block | field | width-mean/median/weighted | block-mean/median/weighted | W | extra | L−B | window-only | window-only_T |
|---|---|---|---|---|---|---|---|---|
| 3 / 12 | stock | 0.213069 / 0.194432 / 0.343091 | 0.2132 / 0.194454 / 0.343181 | 54047245 | 144972503 | 52184 | 0 | 0 |
| 4 / 13 | flag | 0.111912 / 0.0882144 / 0.194376 | 0.190368 / 0.161023 / 0.307169 | 54047245 | 58706175 | 65428399 | 76 | 222508051 |
| 5 / 14 | balanced | 0.210344 / 0.192492 / 0.341029 | 0.211067 / 0.193055 / 0.341359 | 54047245 | 143776305 | 191185 | 0 | 0 |
| 6 / 15 | small | 0.134906 / 0.122337 / 0.193823 | 0.198851 / 0.176769 / 0.293849 | 54047245 | 58385357 | 58023064 | 59 | 203551713 |
| 7 / 16 | uniform | 0.204416 / 0.182769 / 0.336415 | 0.208058 / 0.188913 / 0.338498 | 54047245 | 141099931 | 1208455 | 0 | 0 |
| 8 / 17 | reserved | 0.0873861 / 0.0679901 / 0.139085 | 0.171252 / 0.153914 / 0.239716 | 54047245 | 26633036 | 58373702 | 83 | 200729992 |
| 9 / 18 | dyadic | 0.0820649 / 0.0678126 / 0.130824 | 0.174492 / 0.154397 / 0.257188 | 54047245 | 21840938 | 73301093 | 93 | 240894881 |
| 10 / 19 | sqrt | 0.0747295 / 0.0637928 / 0.10595 | 0.164137 / 0.150289 / 0.212363 | 54047245 | 7412138 | 61727725 | 90 | 210349387 |
| 11 / 20 | exact | 0.0687085 / 0.0605025 / 0.0931723 | 0.160442 / 0.147225 / 0.202896 | 54047245 | 0 | 63648410 | 94 | 218787328 |

[sampled-pairs](../../results/tables/sampled-pairs) [Pair directions](pairs.csv) lists every overall and high-overlap pair on the primary grid, with one-sided accept/reject counts, masses and source part/line. The following rows compare the age fields with flag and exact. Each side counts cases it alone settles.

| L | minutes | N | T | A | B | A_only | B_only | A_only_T | B_only_T |
|---|---|---|---|---|---|---|---|---|---|
| 001/65 | 15 | 236 | 580078387 | flag | age_basic | 30 | 23 | 43995421 | 81117144 |
| 001/66 | 15 | 236 | 580078387 | flag | age_convex | 5 | 53 | 4871334 | 154200413 |
| 001/67 | 15 | 236 | 580078387 | flag | age_tight | 0 | 79 | 0 | 208556857 |
| 001/68 | 15 | 236 | 580078387 | flag | age_tail | 0 | 93 | 0 | 227873072 |
| 001/191 | 15 | 236 | 580078387 | exact | age_basic | 50 | 2 | 73229363 | 8221328 |
| 001/192 | 15 | 236 | 580078387 | exact | age_convex | 11 | 18 | 11815041 | 59014362 |
| 001/193 | 15 | 236 | 580078387 | exact | age_tight | 1 | 39 | 935309 | 107362408 |
| 001/194 | 15 | 236 | 580078387 | exact | age_tail | 0 | 52 | 0 | 125743314 |
| 001/6665 | 30 | 236 | 289868893 | flag | age_basic | 26 | 31 | 17672362 | 64036641 |
| 001/6666 | 30 | 236 | 289868893 | flag | age_convex | 5 | 66 | 2428264 | 107909344 |
| 001/6667 | 30 | 236 | 289868893 | flag | age_tight | 1 | 90 | 1053494 | 131963935 |
| 001/6668 | 30 | 236 | 289868893 | flag | age_tail | 0 | 105 | 0 | 142236802 |
| 001/6791 | 30 | 236 | 289868893 | exact | age_basic | 52 | 0 | 39906592 | 0 |
| 001/6792 | 30 | 236 | 289868893 | exact | age_convex | 11 | 15 | 5915150 | 25125359 |
| 001/6793 | 30 | 236 | 289868893 | exact | age_tight | 3 | 35 | 1944055 | 46583625 |
| 001/6794 | 30 | 236 | 289868893 | exact | age_tail | 0 | 48 | 0 | 55965931 |

[sampled-coverage.csv](../../results/tables/sampled-coverage.csv) Age scenarios. m30 uses the 30-minute grid. Width normalization uses the indicated T per row for pooled width and each key’s T for mean and median.

| L | minutes | N | T | method | accept | reject | abstain | settled_T | width_mean | width_median | width_weighted |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 21 | 15 | 236 | 580078387 | age_basic | 45 | 91 | 100 | 389327038 | 0.113167 | 0.113317 | 0.121014 |
| 22 | 15 | 236 | 580078387 | age_convex | 66 | 125 | 45 | 501534394 | 0.0486146 | 0.0496758 | 0.0462186 |
| 23 | 15 | 236 | 580078387 | age_tight | 76 | 146 | 14 | 560762172 | 0.020316 | 0.0192863 | 0.0223281 |
| 24 | 15 | 236 | 580078387 | age_tail | 78 | 158 | 0 | 580078387 | 0 | 0 | 0 |
| 333 | 30 | 236 | 289868893 | age_basic | 45 | 91 | 100 | 193996370 | 0.113253 | 0.113373 | 0.121008 |
| 334 | 30 | 236 | 289868893 | age_convex | 66 | 126 | 44 | 253113171 | 0.0486245 | 0.0497082 | 0.0462503 |
| 335 | 30 | 236 | 289868893 | age_tight | 77 | 143 | 16 | 278542532 | 0.0211198 | 0.0207428 | 0.0231371 |
| 336 | 30 | 236 | 289868893 | age_tail | 78 | 158 | 0 | 289868893 | 0 | 0 | 0 |

[sampled-accuracy.csv](../../results/tables/sampled-accuracy.csv) Forced estimates against paired sampled labels. Each prediction uses the entire primary panel. Errors are absolute share differences. [Per-key estimates](../../results/tables/sampled-estimates.csv) use variant=base and hours=8.

| L | estimate | accept | reject | false_accept | false_accept_T | false_reject | false_reject_T | mean_abs_share_error | median_abs_share_error | weighted_abs_share_error |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | mid_stock | 122 | 114 | 44 | 64895869 | 0 | 0 | 0.0660644 | 0.0487063 | 0.120403 |
| 3 | mid_flag | 78 | 158 | 1 | 1235680 | 1 | 433555 | 0.0182161 | 0.00659678 | 0.0479923 |
| 4 | mid_balanced | 124 | 112 | 46 | 70267596 | 0 | 0 | 0.0664875 | 0.0492841 | 0.12101 |
| 5 | mid_small | 90 | 146 | 12 | 12618875 | 0 | 0 | 0.0277149 | 0.02039 | 0.0466347 |
| 6 | mid_uniform | 124 | 112 | 46 | 73712526 | 0 | 0 | 0.0657333 | 0.0483015 | 0.121224 |
| 7 | mid_reserved | 76 | 160 | 0 | 0 | 2 | 2265082 | 0.0102938 | 0.00433996 | 0.0248934 |
| 8 | mid_dyadic | 73 | 163 | 0 | 0 | 5 | 6965773 | 0.00950983 | 0.00476899 | 0.0223999 |
| 9 | mid_sqrt | 75 | 161 | 0 | 0 | 3 | 3271281 | 0.00646277 | 0.00443917 | 0.0109231 |
| 10 | mid_exact | 74 | 162 | 0 | 0 | 4 | 4046077 | 0.00606924 | 0.00449173 | 0.00874412 |
| 11 | net_young | 103 | 133 | 25 | 71162831 | 0 | 0 | 0.0255962 | 0.0199259 | 0.0362105 |
| 12 | net_old | 53 | 183 | 0 | 0 | 25 | 50817808 | 0.0406821 | 0.0356565 | 0.051502 |
| 13 | exact_low | 109 | 127 | 31 | 81686014 | 0 | 0 | 0.0334367 | 0.0259755 | 0.0480102 |
| 14 | exact_high | 57 | 179 | 0 | 0 | 21 | 44057300 | 0.0352718 | 0.029127 | 0.0451621 |

<a id="prices"></a>

## §5 · Incremental padded bytes

[cost-frontier.csv](../../results/tables/cost-frontier.csv) Base only. Layout totals in [cost-layouts.csv](../../results/tables/cost-layouts.csv) filter by the same batch and field. Cost order is fixed/rank/bitmap/index/adaptive. Stock has only a zero fixed charge. Counts compare the panel-selected charge for each group with the panel-selected exact scheme. Prices exclude shared stocks. Each batch horizon covers the same N histories.

| L-front/layouts | batch | field | layout-bytes | selected | bytes | median | settled | covered_T | nondominated | cheaper/equal/dearer |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 / 2–2 | whole | stock | 0 | none | 0 | 0 | 53 | 58051561 | 1 | 236 / 0 / 0 |
| 3 / 3–7 | whole | flag | 622902 / 622902 / 622902 / 151825 / 149828 | adaptive | 149828 | 310.5 | 143 | 352205315 | 1 | 235 / 1 / 0 |
| 4 / 8–12 | whole | balanced | 622902 / 622902 / 622902 / 20720 / 20789 | index | 20720 | 72 | 54 | 59731106 | 1 | 236 / 0 / 0 |
| 5 / 13–17 | whole | small | 622902 / 622902 / 622902 / 59134 / 59205 | index | 59134 | 131 | 119 | 328056216 | 1 | 236 / 0 / 0 |
| 6 / 18–22 | whole | uniform | 1868491 / 1472880 / 631007 / 67664 / 67734 | index | 67664 | 196.5 | 56 | 62714494 | 0 | 235 / 1 / 0 |
| 7 / 23–27 | whole | reserved | 1868491 / 1472880 / 649211 / 178144 / 176134 | adaptive | 176134 | 358 | 165 | 402692810 | 0 | 233 / 3 / 0 |
| 8 / 28–32 | whole | dyadic | 1868491 / 1396361 / 647078 / 176001 / 173997 | adaptive | 173997 | 356 | 175 | 436138222 | 1 | 234 / 2 / 0 |
| 9 / 33–37 | whole | sqrt | 1868491 / 1472880 / 649211 / 178144 / 176134 | adaptive | 176134 | 358 | 178 | 441666080 | 1 | 233 / 3 / 0 |
| 10 / 38–42 | whole | exact | 2498877 / 2498877 / 681582 / 210518 / 208516 | adaptive | 208516 | 412 | 184 | 454335073 | 1 | 0 / 236 / 0 |
| 11 / 43–43 | daily | stock | 0 | none | 0 | 0 | 53 | 58051561 | 1 | 236 / 0 / 0 |
| 12 / 44–48 | daily | flag | 648769 / 648769 / 648769 / 157571 / 174773 | index | 157571 | 517 | 143 | 352205315 | 1 | 235 / 1 / 0 |
| 13 / 49–53 | daily | balanced | 648769 / 648769 / 648769 / 91933 / 127118 | index | 91933 | 397 | 54 | 59731106 | 1 | 235 / 1 / 0 |
| 14 / 54–58 | daily | small | 648769 / 648769 / 648769 / 111470 / 139818 | index | 111470 | 428.5 | 119 | 328056216 | 1 | 235 / 1 / 0 |
| 15 / 59–63 | daily | uniform | 1894430 / 1504177 / 661491 / 122267 / 153723 | index | 122267 | 479.5 | 56 | 62714494 | 0 | 234 / 2 / 0 |
| 16 / 64–68 | daily | reserved | 1894430 / 1504177 / 682303 / 185856 / 209360 | index | 185856 | 575 | 165 | 402692810 | 0 | 233 / 3 / 0 |
| 17 / 69–73 | daily | dyadic | 1894430 / 1429079 / 680330 / 182307 / 207231 | index | 182307 | 565.5 | 175 | 436138222 | 1 | 233 / 3 / 0 |
| 18 / 74–78 | daily | sqrt | 1894430 / 1504177 / 682303 / 185856 / 209360 | index | 185856 | 575 | 178 | 441666080 | 1 | 233 / 3 / 0 |
| 19 / 79–83 | daily | exact | 2533898 / 2533898 / 713819 / 216512 / 239589 | index | 216512 | 622.5 | 184 | 454335073 | 1 | 0 / 236 / 0 |

[cost-reversals.csv](../../results/tables/cost-reversals.csv) Base pairs. Differences are first minus second in bytes. Rows below have a strict aggregate or group reversal, or compare flag with exact. Changed includes ties.

L2–37 · 0/36 strict aggregate reversals, 0/36 aggregate switches including ties. [cost-comparisons.csv](../../results/tables/cost-comparisons.csv) L2–73 · 0/72 strict majority oppositions across both batches.

| L | first | second | whole_delta | daily_delta | groups_reversed | groups_changed |
|---|---|---|---|---|---|---|
| 12 | flag | uniform | 82164 | 35304 | 8 | 15 |
| 16 | flag | exact | -58688 | -58941 | 0 | 2 |
| 23 | small | uniform | -8530 | -10797 | 20 | 24 |
| 29 | uniform | dyadic | -106333 | -60040 | 1 | 2 |

[cost-vs-fixed.csv](../../results/tables/cost-vs-fixed.csv) Selected exact against fixed flag. [cost-keys.csv](../../results/tables/cost-keys.csv) gives key-level prices filtered by variant, batch and field.

| L | batch | layout | delta_bytes | cheaper | equal | dearer |
|---|---|---|---|---|---|---|
| 363 | whole | adaptive | -414386 | 225 | 0 | 11 |
| 723 | daily | index | -432257 | 232 | 0 | 4 |

[cost-menu.csv](../../results/tables/cost-menu.csv) Closed-cohort answers, totals and dense histogram.

| L | field | groups | bytes | median_bytes |
|---|---|---|---|---|
| 2 | paired_bit | 236 | 236 | 1 |
| 3 | tri_bits | 236 | 236 | 1 |
| 4 | paired_total | 236 | 711 | 3 |
| 5 | exact_pair | 236 | 1329 | 6 |
| 6 | paired_menu | 236 | 472 | 2 |
| 7 | tri_menu | 236 | 944 | 4 |
| 8 | paired_totals | 236 | 3220 | 14 |
| 9 | exact_pairs | 236 | 6303 | 27 |
| 10 | histogram | 236 | 21866983 | 92232 |

[cost-ages.csv](../../results/tables/cost-ages.csv) Age counts by cadence and batch.

| L | variant | batch | field | groups | bytes | median_bytes |
|---|---|---|---|---|---|---|
| 2 | base | whole | bands | 236 | 15493938 | 57806.5 |
| 3 | base | whole | tail | 236 | 2582407 | 9635 |
| 4 | base | daily | bands | 236 | 15523650 | 57930.5 |
| 5 | base | daily | tail | 236 | 2617367 | 9780 |
| 6 | m30 | whole | bands | 236 | 7743766 | 28863 |
| 7 | m30 | whole | tail | 236 | 1290721 | 4811 |
| 8 | m30 | daily | bands | 236 | 7773588 | 28988 |
| 9 | m30 | daily | tail | 236 | 1325911 | 4959.5 |

<a id="subsets"></a>

## §6 · Distance, overlap and joint gains

[sampled-subsets.csv](../../results/tables/sampled-subsets.csv) Within-subset denominators. The 8–12 interval includes both endpoints. Overlap groups split T or positive P at one half. Distance bins are absolute pp from 10%, inclusive on finite right edges.

| L | subset | N | operators | T | gain | gain_operators | gain_T | gain_pp | gain_weighted_pp | accept | reject |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | all | 236 | 38 | 580078387 | 90 | 25 | 294153754 | 38.1356 | 50.7093 | 0 | 90 |
| 3 | high_overlap | 232 | 38 | 578902329 | 90 | 25 | 294153754 | 38.7931 | 50.8123 | 0 | 90 |
| 4 | low_overlap | 4 | 3 | 1176058 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 5 | near_8_12 | 29 | 17 | 41777231 | 1 | 1 | 2111355 | 3.44828 | 5.05384 | 0 | 1 |
| 6 | high_overlap_P | 229 | 37 | 577548589 | 89 | 25 | 293657373 | 38.8646 | 50.8455 | 0 | 89 |
| 7 | low_overlap_P | 7 | 7 | 2529798 | 1 | 1 | 496381 | 14.2857 | 19.6214 | 0 | 1 |
| 8 | zero_P | 0 | 0 | 0 | 0 | 0 | 0 | — | — | 0 | 0 |
| 9 | paired_accept | 78 | 24 | 108869369 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 10 | paired_reject | 158 | 32 | 471209018 | 90 | 25 | 294153754 | 56.962 | 62.4253 | 0 | 90 |
| 11 | 0_to_1 | 13 | 10 | 18723004 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 12 | over_1_to_2 | 16 | 12 | 23054227 | 1 | 1 | 2111355 | 6.25 | 9.15821 | 0 | 1 |
| 13 | over_2_to_10 | 131 | 32 | 237999916 | 24 | 15 | 35878030 | 18.3206 | 15.0748 | 0 | 24 |
| 14 | over_10 | 76 | 21 | 300301240 | 65 | 20 | 256164369 | 85.5263 | 85.3025 | 0 | 65 |

[sampled-gains.csv](../../results/tables/sampled-gains.csv) Flag versus stock by paired class and distance. Cell fractions condition on the class and band. Class and full fractions divide the same numerator by the class total and N, respectively.

| L | direction | band | class_N | cell_N | cell_T | gain | gain_T | cell_fraction | class_fraction | full_fraction |
|---|---|---|---|---|---|---|---|---|---|---|
| 22 | accept | all | 78 | 78 | 108869369 | 0 | 0 | 0 | 0 | 0 |
| 23 | accept | 0_to_1 | 78 | 7 | 11423572 | 0 | 0 | 0 | 0 | 0 |
| 24 | accept | over_1_to_2 | 78 | 7 | 7126835 | 0 | 0 | 0 | 0 | 0 |
| 25 | accept | over_2_to_10 | 78 | 64 | 90318962 | 0 | 0 | 0 | 0 | 0 |
| 26 | accept | over_10 | 78 | 0 | 0 | 0 | 0 | — | 0 | 0 |
| 27 | reject | all | 158 | 158 | 471209018 | 90 | 294153754 | 0.56962 | 0.56962 | 0.381356 |
| 28 | reject | 0_to_1 | 158 | 6 | 7299432 | 0 | 0 | 0 | 0 | 0 |
| 29 | reject | over_1_to_2 | 158 | 9 | 15927392 | 1 | 2111355 | 0.111111 | 0.00632911 | 0.00423729 |
| 30 | reject | over_2_to_10 | 158 | 67 | 147680954 | 24 | 35878030 | 0.358209 | 0.151899 | 0.101695 |
| 31 | reject | over_10 | 158 | 76 | 300301240 | 65 | 256164369 | 0.855263 | 0.411392 | 0.275424 |

[Gains and losses by direction](directions.csv) uses sampled-gains.csv at the primary setting for every report. For each paired class the all row and the four bins give overlapping summaries. Each bin has its own denominator.

[sampled-ranks.csv](../../results/tables/sampled-ranks.csv) Sharp one- and three-bit comparisons on all and high-overlap keys. Lead compares with the strongest alternative in that field’s own budget.

| L | subset | N | T | budget | method | settled | settled_T | lead_pp |
|---|---|---|---|---|---|---|---|---|
| 2 | all | 236 | 580078387 | one | flag | 143 | 352205315 | 10.1695 |
| 3 | all | 236 | 580078387 | one | balanced | 54 | 59731106 | -37.7119 |
| 4 | all | 236 | 580078387 | one | small | 119 | 328056216 | -10.1695 |
| 5 | all | 236 | 580078387 | three | uniform | 56 | 62714494 | -51.6949 |
| 6 | all | 236 | 580078387 | three | reserved | 165 | 402692810 | -5.50847 |
| 7 | all | 236 | 580078387 | three | dyadic | 175 | 436138222 | -1.27119 |
| 8 | all | 236 | 580078387 | three | sqrt | 178 | 441666080 | 1.27119 |
| 16 | high_overlap | 232 | 578902329 | one | flag | 139 | 351029257 | 10.3448 |
| 17 | high_overlap | 232 | 578902329 | one | balanced | 50 | 58555048 | -38.3621 |
| 18 | high_overlap | 232 | 578902329 | one | small | 115 | 326880158 | -10.3448 |
| 19 | high_overlap | 232 | 578902329 | three | uniform | 52 | 61538436 | -52.5862 |
| 20 | high_overlap | 232 | 578902329 | three | reserved | 161 | 401516752 | -5.60345 |
| 21 | high_overlap | 232 | 578902329 | three | dyadic | 171 | 434962164 | -1.2931 |
| 22 | high_overlap | 232 | 578902329 | three | sqrt | 174 | 440490022 | 1.2931 |

[sampled-criteria.csv](../../results/tables/sampled-criteria.csv) L2 · [sampled-overlap.csv](../../results/tables/sampled-overlap.csv) has key-level masses for the primary filter. Upper and lower changes here sum over all eligible keys.

| measure | ticks | denominator | fraction |
|---|---|---|---|
| lower_change | 86003024 | 580078387 | 0.148261 |
| upper_change | 263304 | 580078387 | 0.000453911 |
| mixed_T | 330111862 | 580078387 | 0.569081 |
| overlap_T | 544829585 | 580078387 | 0.939234 |
| overlap_P | 165364599 | 169196753 | 0.977351 |

[sampled-intersections.csv](../../results/tables/sampled-intersections.csv) Direction=all. Full denominators N and T. Within-gain denominators are 90 keys, 25 operators and 294153754 ticks. Masks retain or remove demanding increments.

| L | intersection | keys | cell_ops | cell_T | fraction | weighted | within_gain | within_gain_T |
|---|---|---|---|---|---|---|---|---|
| 2 | all | 90 | 25 | 294153754 | 0.381356 | 0.507093 | 1 | 1 |
| 3 | demand_only | 9 | 7 | 93199132 | 0.0381356 | 0.160666 | 0.1 | 0.316838 |
| 4 | demand_removed | 64 | 23 | 197574961 | 0.271186 | 0.3406 | 0.711111 | 0.671672 |
| 5 | both_masks | 6 | 5 | 81295942 | 0.0254237 | 0.140146 | 0.0666667 | 0.276372 |
| 6 | neither_mask | 23 | 15 | 84675603 | 0.0974576 | 0.145973 | 0.255556 | 0.287862 |
| 7 | beyond_flag_block | 76 | 24 | 222508051 | 0.322034 | 0.383583 | 0.844444 | 0.756435 |
| 8 | beyond_exact_block | 57 | 21 | 123418078 | 0.241525 | 0.212761 | 0.633333 | 0.41957 |
| 9 | demand_beyond_flag_block | 5 | 5 | 31247711 | 0.0211864 | 0.0538681 | 0.0555556 | 0.106229 |
| 10 | demand_beyond_exact_block | 2 | 2 | 7065685 | 0.00847458 | 0.0121806 | 0.0222222 | 0.0240204 |
| 11 | demand_beyond_flag_exact_block_settles | 3 | 3 | 24182026 | 0.0127119 | 0.0416875 | 0.0333333 | 0.0822088 |

[sampled-attribution.csv](../../results/tables/sampled-attribution.csv) L2–91 · D is directional endpoint movement for newly settled keys only. Each split is calculated separately. Positive denotes a positive turnover flag, both denotes both stock directions, slack denotes positive exact local width and demand denotes demanding windows. Complement and included mass sum to D. The source also carries W, local W and paired distance for each gain.

| property | included | excluded | D | included/D |
|---|---|---|---|---|
| positive | 0 | 72997560 | 72997560 | 0 |
| both | 40469412 | 32528148 | 72997560 | 0.554394 |
| slack | 32851088 | 40146472 | 72997560 | 0.45003 |
| demand | 27283093 | 45714467 | 72997560 | 0.373753 |

[sampled-joint.csv](../../results/tables/sampled-joint.csv) L2–37 · all 36 cells. The 30 unlisted cells have zero members, zero mass and undefined pooled widths. W/T and local W/T below use the cell’s T. Local W uses demanding windows with positive directional contribution. The last columns split each normalized width at 4 pp.

| L | direction | suffices | flag-block | exact-block | keys | ops | T | W/T | local-W/T | W<4/≥4 | local<4/≥4 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 24 | reject | False | reject | reject | 10 | 5 | 9694282 | 0.0291653 | 0.00481903 | 8 / 2 | 10 / 0 |
| 27 | reject | False | abstain | reject | 16 | 11 | 74907947 | 0.11777 | 0.00657823 | 1 / 15 | 16 / 0 |
| 28 | reject | False | abstain | abstain | 55 | 21 | 116352393 | 0.0951046 | 0.0116235 | 9 / 46 | 55 / 0 |
| 33 | reject | True | reject | reject | 4 | 4 | 61951421 | 0.064977 | 0.018148 | 1 / 3 | 4 / 0 |
| 36 | reject | True | abstain | reject | 3 | 3 | 24182026 | 0.082912 | 0.0126883 | 0 / 3 | 3 / 0 |
| 37 | reject | True | abstain | abstain | 2 | 2 | 7065685 | 0.136987 | 0.0219142 | 0 / 2 | 2 / 0 |

<a id="witnesses"></a>

### Exact endpoint witnesses

[sampled-endpoints.csv](../../results/tables/sampled-endpoints.csv) Signed distances use 100 × endpoint/T − 10. Severe requires lower ≤8% and upper >12%. [Witness map](witnesses.csv) joins every primary exact abstention to the matching decompressed line in [run/records.jsonl.gz](../../results/run/records.jsonl.gz). The archive stores witness run counts and endpoint excess by horizon.

[sampled-criteria.csv](../../results/tables/sampled-criteria.csv) Primary denominators for exact abstention and severe endpoint separation. The two ceilings are fractions of keys and exposure, respectively.

| L | N | T | unresolved | unresolved_ops | unresolved_T | severe | severe_ops | severe_T | ceiling | ceiling_T |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 236 | 580078387 | 52 | 19 | 125743314 | 20 | 12 | 63305250 | 0.779661 | 0.78323 |

The following values use sampled-criteria.csv L2 and the full exposure denominator, including conclusive histories. W_abstain restricts only the numerator. Gaps are measured over exact abstentions.

| L | W | W_abstain | W_fraction | W_abstain_fraction | below_threshold_pp | above_threshold_pp |
|---|---|---|---|---|---|---|
| 2 | 54047245 | 12949035 | 0.0931723 | 0.0223229 | 0.681895 | 1.5504 |

| endpoints-L | subset | n | T | paired-A/R | lower-pp-min/max | upper-pp-min/max | width-ticks |
|---|---|---|---|---|---|---|---|
| 2–53 | all | 52 | 125743314 | 21 / 31 | -7.10106 / -0.298331 | 0.0258235 / 17.1663 | 12949035 |
| 2–53 | severe | 20 | 63305250 | 8 / 12 | -7.10106 / -2.04753 | 2.02444 / 14.6121 | 7916605 |
| 2–53 | other | 32 | 62438064 | 13 / 19 | -6.38017 / -0.298331 | 0.0258235 / 17.1663 | 5032430 |

<a id="timing"></a>

## §7 · Menu and timing

[sampled-coverage.csv](../../results/tables/sampled-coverage.csv) Base at all fifteen menu settings. Counts are settlements. Last columns use [sampled-gains.csv](../../results/tables/sampled-gains.csv), method=flag, band=all, distance_from=p. The key-level sources are [sampled-menu.csv](../../results/tables/sampled-menu.csv) plus the primary sampled-decisions.csv rows.

| L-coverage | h | p | paired-A/R | stock | flag | flag-block | exact | exact-block | new-A/R | L-gains |
|---|---|---|---|---|---|---|---|---|---|---|
| 27–45 | 2 | 5 | 0 / 236 | 0 | 236 | 221 | 236 | 236 | 0 / 236 | 297 / 307 |
| 46–64 | 2 | 10 | 0 / 236 | 0 | 235 | 206 | 236 | 235 | 0 / 235 | 652 / 657 |
| 65–83 | 2 | 20 | 1 / 235 | 1 | 228 | 162 | 236 | 222 | 0 / 227 | 867 / 877 |
| 84–102 | 4 | 5 | 0 / 236 | 0 | 233 | 136 | 236 | 194 | 0 / 233 | 1247 / 1257 |
| 103–121 | 4 | 10 | 8 / 228 | 4 | 210 | 93 | 228 | 154 | 0 / 206 | 1602 / 1607 |
| 122–140 | 4 | 20 | 51 / 185 | 37 | 161 | 76 | 206 | 117 | 0 / 124 | 1817 / 1827 |
| 141–159 | 8 | 5 | 37 / 199 | 22 | 169 | 50 | 208 | 78 | 1 / 146 | 2197 / 2207 |
| 2–26 | 8 | 10 | 78 / 158 | 53 | 143 | 67 | 184 | 90 | 0 / 90 | 22 / 27 |
| 160–178 | 8 | 20 | 160 / 76 | 122 | 151 | 126 | 184 | 141 | 0 / 29 | 2577 / 2587 |
| 179–197 | 12 | 5 | 76 / 160 | 46 | 131 | 56 | 167 | 69 | 2 / 83 | 2957 / 2967 |
| 198–216 | 12 | 10 | 145 / 91 | 92 | 129 | 96 | 162 | 111 | 0 / 37 | 3312 / 3317 |
| 217–235 | 12 | 20 | 205 / 31 | 175 | 183 | 175 | 191 | 180 | 0 / 8 | 3527 / 3537 |
| 236–254 | 24 | 5 | 194 / 42 | 131 | 139 | 134 | 152 | 139 | 1 / 7 | 3907 / 3917 |
| 255–273 | 24 | 10 | 217 / 19 | 187 | 188 | 187 | 199 | 192 | 0 / 1 | 4262 / 4267 |
| 274–292 | 24 | 20 | 226 / 10 | 222 | 223 | 222 | 227 | 225 | 0 / 1 | 4477 / 4487 |

[sampled-crossings.csv](../../results/tables/sampled-crossings.csv) [All crossing histograms](crossings.csv) give counts in menu order 2, 4, 8, 12, 24 hours, none and undefined for each threshold and field. Each distribution sums to N. B is a lower limit. Below, p=10%.

| L-range | field | paired | feasible | guaranteed | block-limit |
|---|---|---|---|---|---|
| 3–6348 | stock | 0 / 8 / 70 / 67 / 72 / 19 / 0 | 236 / 0 / 0 / 0 / 0 / 0 / 0 | 0 / 4 / 49 / 39 / 95 / 49 / 0 | 236 / 0 / 0 / 0 / 0 / 0 / 0 |
| 6–6351 | flag | 0 / 8 / 70 / 67 / 72 / 19 / 0 | 1 / 29 / 116 / 53 / 36 / 1 / 0 | 0 / 4 / 49 / 39 / 95 / 49 / 0 | 30 / 117 / 75 / 10 / 4 / 0 / 0 |
| 9–6354 | balanced | 0 / 8 / 70 / 67 / 72 / 19 / 0 | 236 / 0 / 0 / 0 / 0 / 0 / 0 | 0 / 4 / 50 / 41 / 92 / 49 / 0 | 236 / 0 / 0 / 0 / 0 / 0 / 0 |
| 12–6357 | small | 0 / 8 / 70 / 67 / 72 / 19 / 0 | 0 / 40 / 130 / 44 / 20 / 2 / 0 | 0 / 4 / 49 / 39 / 95 / 49 / 0 | 25 / 147 / 57 / 4 / 3 / 0 / 0 |
| 15–6360 | uniform | 0 / 8 / 70 / 67 / 72 / 19 / 0 | 235 / 1 / 0 / 0 / 0 / 0 / 0 | 0 / 4 / 52 / 41 / 91 / 48 / 0 | 236 / 0 / 0 / 0 / 0 / 0 / 0 |
| 18–6363 | reserved | 0 / 8 / 70 / 67 / 72 / 19 / 0 | 0 / 17 / 110 / 59 / 45 / 5 / 0 | 0 / 4 / 52 / 42 / 90 / 48 / 0 | 4 / 102 / 104 / 20 / 4 / 2 / 0 |
| 21–6366 | dyadic | 0 / 8 / 70 / 67 / 72 / 19 / 0 | 0 / 14 / 103 / 65 / 48 / 6 / 0 | 0 / 4 / 52 / 39 / 93 / 48 / 0 | 5 / 95 / 110 / 21 / 3 / 2 / 0 |
| 24–6369 | sqrt | 0 / 8 / 70 / 67 / 72 / 19 / 0 | 0 / 12 / 102 / 63 / 50 / 9 / 0 | 0 / 4 / 52 / 40 / 92 / 48 / 0 | 1 / 89 / 114 / 22 / 7 / 3 / 0 |
| 27–6372 | exact | 0 / 8 / 70 / 67 / 72 / 19 / 0 | 0 / 12 / 97 / 66 / 51 / 10 / 0 | 0 / 4 / 53 / 44 / 88 / 47 / 0 | 1 / 85 / 117 / 23 / 7 / 3 / 0 |

[time-summary.csv](../../results/tables/time-summary.csv) Base, midnight at 5, 30 and 60 minutes, and shift (+7.5 minutes at 15-minute cadence). Signed errors subtract continuous from sampled totals. Absolute errors sum absolute key errors. [time-errors.csv](../../results/tables/time-errors.csv) gives the key-level deviations.

| L | variant | keys | defined | rows | invisible | invisible_unit_h | signed_unit_h | abs_unit_h | signed_excess_unit_h | abs_excess_unit_h | mean_abs_share_pp | max_abs_share_pp | aggregate_share_difference_pp |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | base | 236 | 236 | 689814 | 28717 | 977874 | -254036 | 694013 | -24132.5 | 62089.1 | 0.0918104 | 0.522603 | 0.0343933 |
| 3 | m5 | 236 | 236 | 689814 | 16119 | 243357 | -133500 | 275646 | -20705.8 | 29472 | 0.0317262 | 0.217373 | 0.012531 |
| 4 | m30 | 236 | 236 | 689814 | 38944 | 1.84679e+06 | -339186 | 1.14963e+06 | -36678.8 | 108267 | 0.165317 | 1.29517 | 0.0428732 |
| 5 | m60 | 236 | 236 | 689814 | 56024 | 3.83713e+06 | -521611 | 2.07061e+06 | -19740.8 | 207565 | 0.293455 | 1.59048 | 0.0913445 |
| 6 | shift | 236 | 236 | 689814 | 28718 | 922584 | 2695.08 | 567030 | -7106.01 | 45293.3 | 0.0817529 | 0.585785 | -0.00543184 |

[continuous-fidelity.csv](../../results/tables/continuous-fidelity.csv) Rows shown include every nonzero disagreement plus stock, flag, exact and paired on every grid. [All rules by grid](fidelity.csv) includes zero counts, continuous exposure shares and both disagreement directions, with L locators.

| L | variant | method | continuous_groups | lost | covered | abstained | false_accept | false_reject | false_accept_unit_h | false_reject_unit_h |
|---|---|---|---|---|---|---|---|---|---|---|
| 4 | base | age_tail | 236 | 0 | 236 | 0 | 2 | 0 | 351907 | 0 |
| 12 | base | exact | 236 | 0 | 184 | 52 | 0 | 0 | 0 | 0 |
| 14 | base | flag | 236 | 0 | 143 | 93 | 0 | 0 | 0 | 0 |
| 16 | base | paired | 236 | 0 | 236 | 0 | 2 | 0 | 351907 | 0 |
| 23 | base | stock | 236 | 0 | 53 | 183 | 0 | 0 | 0 | 0 |
| 33 | m5 | exact | 236 | 0 | 180 | 56 | 0 | 0 | 0 | 0 |
| 35 | m5 | flag | 236 | 0 | 157 | 79 | 0 | 0 | 0 | 0 |
| 37 | m5 | paired | 236 | 0 | 236 | 0 | 1 | 0 | 244411 | 0 |
| 44 | m5 | stock | 236 | 0 | 53 | 183 | 0 | 0 | 0 | 0 |
| 50 | m30 | age_tail | 236 | 0 | 236 | 0 | 2 | 0 | 351907 | 0 |
| 51 | m30 | age_tight | 236 | 0 | 220 | 16 | 1 | 0 | 107496 | 0 |
| 58 | m30 | exact | 236 | 0 | 188 | 48 | 0 | 0 | 0 | 0 |
| 60 | m30 | flag | 236 | 0 | 131 | 105 | 0 | 0 | 0 | 0 |
| 62 | m30 | paired | 236 | 0 | 236 | 0 | 2 | 0 | 351907 | 0 |
| 69 | m30 | stock | 236 | 0 | 49 | 187 | 0 | 0 | 0 | 0 |
| 79 | m60 | exact | 236 | 0 | 190 | 46 | 0 | 0 | 0 | 0 |
| 81 | m60 | flag | 236 | 0 | 118 | 118 | 0 | 0 | 0 | 0 |
| 83 | m60 | paired | 236 | 0 | 236 | 0 | 2 | 0 | 351907 | 0 |
| 90 | m60 | stock | 236 | 0 | 48 | 188 | 0 | 0 | 0 | 0 |
| 104 | shift | exact | 236 | 0 | 185 | 51 | 0 | 0 | 0 | 0 |
| 106 | shift | flag | 236 | 0 | 145 | 91 | 0 | 0 | 0 | 0 |
| 108 | shift | paired | 236 | 0 | 236 | 0 | 0 | 0 | 0 | 0 |
| 115 | shift | stock | 236 | 0 | 54 | 182 | 0 | 0 | 0 | 0 |

[benefit-transfer.csv](../../results/tables/benefit-transfer.csv) Right and wrong use continuous paired answers. Direction columns give right/wrong counts, then masses in continuous unit-hours. Balance uses the grid’s eligible N and corresponding continuous exposure. Rows with zero selected have undefined wrong fraction.

| L | variant | group | eligible | selected | A-right/wrong | R-right/wrong | A-hours-right/wrong | R-hours-right/wrong | balance | exposure-balance |
|---|---|---|---|---|---|---|---|---|---|---|
| 2–4 | base | new_flag | 236 | 90 | 0 / 0 | 90 / 0 | 0 / 0 | 7.36359e+07 / 0 | 0.381356 | 0.506878 |
| 5–7 | base | already_stock | 236 | 53 | 53 / 0 | 0 / 0 | 1.45327e+07 / 0 | 0 / 0 | 0.224576 | 0.100037 |
| 8–10 | m5 | new_flag | 236 | 104 | 2 / 0 | 102 / 0 | 761469 / 0 | 8.17162e+07 / 0 | 0.440678 | 0.56774 |
| 11–13 | m5 | already_stock | 236 | 53 | 53 / 0 | 0 / 0 | 1.45327e+07 / 0 | 0 / 0 | 0.224576 | 0.100037 |
| 14–16 | m30 | new_flag | 236 | 82 | 1 / 0 | 81 / 0 | 312218 / 0 | 6.0429e+07 / 0 | 0.347458 | 0.418116 |
| 17–19 | m30 | already_stock | 236 | 49 | 49 / 0 | 0 / 0 | 1.32361e+07 / 0 | 0 / 0 | 0.207627 | 0.0911118 |
| 20–22 | m60 | new_flag | 236 | 70 | 2 / 0 | 68 / 0 | 508703 / 0 | 4.99598e+07 / 0 | 0.29661 | 0.347403 |
| 23–25 | m60 | already_stock | 236 | 48 | 48 / 0 | 0 / 0 | 1.29783e+07 / 0 | 0 / 0 | 0.20339 | 0.0893372 |
| 26–28 | shift | new_flag | 236 | 91 | 2 / 0 | 89 / 0 | 778018 / 0 | 7.27889e+07 / 0 | 0.385593 | 0.506402 |
| 29–31 | shift | already_stock | 236 | 54 | 54 / 0 | 0 / 0 | 1.49446e+07 / 0 | 0 / 0 | 0.228814 | 0.102872 |

[gain-membership.csv](../../results/tables/gain-membership.csv) Membership transitions versus base paired with [paired-transitions.csv](../../results/tables/paired-transitions.csv), method=paired, on the retained intersection. Undefined counts include either side.

| L-membership | variant | gain→gain | lost | added | undefined | L-paired | A→R | R→A |
|---|---|---|---|---|---|---|---|---|
| 2–10 | base | 90 | 0 | 0 | 0 | 128–136 | 0 | 0 |
| 11–19 | m5 | 90 | 0 | 14 | 0 | 317–325 | 1 | 0 |
| 20–28 | m30 | 81 | 9 | 1 | 0 | 542–550 | 0 | 0 |
| 29–37 | m60 | 67 | 23 | 3 | 0 | 731–739 | 0 | 0 |
| 38–46 | shift | 86 | 4 | 5 | 0 | 956–964 | 2 | 0 |

<a id="support"></a>

### Support and matched weights

[sampled-relaxed.csv](../../results/tables/sampled-relaxed.csv) Base versus relaxed year-end support. Same keys, T and paired outcomes. The panel byte totals and L locators at right use cost-frontier.csv, variant=relaxed, in whole/daily order. [relaxed-tails.csv](../../results/tables/relaxed-tails.csv) gives key-level tail masses.

| L-range | field | M | extra-M | Δwidth | changed-width | changed-label | changed-gain | relaxed-bytes | L-frontier |
|---|---|---|---|---|---|---|---|---|---|
| 2–4232 | stock | 4982357 | 7687 | 52184 | 88 | 0 | 0 | 0 / 0 | 20 / 29 |
| 3–4233 | flag | 4982357 | 7687 | 0 | 0 | 0 | 0 | 149849 / 157600 | 21 / 30 |
| 10–4240 | exact | 4982357 | 7687 | 0 | 0 | 0 | 0 | 208537 / 216541 | 28 / 37 |

[matched-rates.csv](../../results/tables/matched-rates.csv) [Matched flag versus stock](matched.csv) gives the original and replayed net gains in the intersection under equal, original T, original C and current T weights. Each row carries both the retained and full denominator, contributions and [eligibility.csv](../../results/tables/eligibility.csv) locators. Operator deletions use the anonymous criteria line as their locator. No pooled targets in matched comparisons.

<a id="controls"></a>

## §8 · Input controls and replays

JSON locators below refer to [run/inputs.json](../../results/run/inputs.json). Counts before exclusions use selected, attributable reports. Dates use signed milliseconds since the beginning of 2024. Missing, nonpositive and blank keys in scan apply to the entire source. Identity checks use the selected panel. Motive categories use raw numeric codes.

scan.sha256 = `efc99645fb2a7d55f5ce2f6f2b080c83282a95a412b1667a8b50d1ef32b09819`. scan.columns.motive = `IdeMotivoInterrupcao`.

| JSON-path | fields |
|---|---|
| scan | scanned=9211251, metadata_rows=9211251, missing_group=0, nonpositive_group=0, empty_agent=0, missing_id=0, selected_rows=702957, selected_attributable=702957, selected_empty_agent=0, selected_missing_id=0 |
| root | keys=236, raw_rows=702957, year_mismatch=0, id_affected=0, population_affected=7, eligible=236, empty_keys=0, invisible_keys=0, year=2024 |
| identity | operators=38, distinct_ids=38, operators_with_missing_ids=0, operators_with_multiple_ids=0, ids_with_multiple_operators=0, operators_sharing_ids=0, codes_with_multiple_operators=0 |
| missing | id=0, s=0, e=0, w=0, order=0, type=0, population=0, year=0, motive=0 |
| totals | rows=689814, w=64585622, T=580078387, P=169196753, C=522985076729000, E=152363954730000 |
| clock | subsecond=0, off_minute=432017, off_grid=684359, tail_rows=399, january_end=399, later_end=0, min_start_ms=232000, max_start_ms=31621616000, min_end_ms=436000, max_end_ms=32029467000, max_duration_ms=7174417000, tail_unit_ms=144840668000, later_unit_ms=0 |
| population | missing=0, nonpositive=0, changing=236, row_exceeds=1, ticks_exceed=22, T_exceed=629666, T_overage=17401, keys_without_positive_total=0, keys_with_tick_excess=7 |
| repeats | classes=6451, same_order_classes=1484, different_order_classes=4972 |
| orders | known=642502, max_rows=90 |
| raw_clock.s | min_ms=232000, max_ms=31621616000, subsecond=0, off_minute=381213, off_grid=672187 |
| raw_clock.e | min_ms=436000, max_ms=32029467000, subsecond=0, off_minute=236186, off_grid=642579 |

invalid.* includes overlapping reasons and the union. Affected keys and operators count positive row counts in by_key.*.invalid and by_operator.*.invalid. Max is the largest invalid-row count for any one operator.

| invalid | rows | keys | operators | max | usable-w | calculable | signed-ms | absolute-ms |
|---|---|---|---|---|---|---|---|---|
| missing_start | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| missing_end | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| out_of_year | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| zero_duration | 10698 | 64 | 9 | 9223 | 6292586 | 10698 | 0 | 0 |
| reversed | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| missing_weight | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| zero_weight | 2447 | 50 | 12 | 868 | 0 | 2447 | 0 | 0 |
| negative_weight | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| invalid_duration | 10698 | 64 | 9 | 9223 | 6292586 | 10698 | 0 | 0 |
| invalid_date | 10698 | 64 | 9 | 9223 | 6292586 | 10698 | 0 | 0 |
| union | 13143 | 100 | 18 | 9223 | 6292586 | 13143 | 0 | 0 |

Exposure cells use all valid reports, including invisible episodes. Orders and repetition categories can overlap. Counts for type and motive before exclusion use raw_type and raw_motive. No raw code is assigned a meaning here.

| JSON-path | raw-rows | clusters | rows | w | T | P | C | E |
|---|---|---|---|---|---|---|---|---|
| totals | — | — | 689814 | 64585622 | 580078387 | 169196753 | 522985076729000 | 152363954730000 |
| invisible | — | — | 28717 | 19540255 | 0 | 0 | 3520346758000 | 0 |
| type.scheduled | 39234 | — | 38641 | 5426409 | 26932109 | 400828 | 24218670104000 | 360572900000 |
| type.unscheduled | 663723 | — | 651173 | 59159213 | 553146278 | 168795925 | 498766406625000 | 152003381830000 |
| type.unknown | 0 | — | 0 | 0 | 0 | 0 | 0 | 0 |
| motive.0 | 531112 | — | 521521 | 42154150 | 272620346 | 34394171 | 245731336446000 | 30994498341000 |
| motive.3 | 83155 | — | 81630 | 12322747 | 238032928 | 121942947 | 214504550415000 | 109790712436000 |
| motive.6 | 53722 | — | 53100 | 7055207 | 59959943 | 12335602 | 54208063639000 | 11109334417000 |
| motive.other | 34968 | — | 33563 | 3053518 | 9465170 | 524033 | 8541126229000 | 469409536000 |
| motive.missing | 0 | — | 0 | 0 | 0 | 0 | 0 | 0 |
| population.valid_missing | — | — | 0 | 0 | 0 | 0 | 0 | 0 |
| population.valid_nonpositive | — | — | 0 | 0 | 0 | 0 | 0 | 0 |
| population.valid_excess | — | — | 1 | 22364 | 22364 | 0 | 2683680000 | 0 |
| orders.multirow | — | 24395 | 71707 | 27028296 | 221457869 | 77511998 | 199572519329000 | 69786261905000 |
| orders.vary_start | — | 9850 | 32845 | 11303943 | 103535207 | 45992931 | 93138058264000 | 41378288349000 |
| orders.vary_end | — | 17077 | 55473 | 23081097 | 201496904 | 72498149 | 181493875133000 | 65270353235000 |
| orders.vary_weight | — | 21246 | 64743 | 26583385 | 215599965 | 74074645 | 194295388312000 | 66694040564000 |
| orders.overlap | — | 21912 | 65940 | 26045412 | 212207249 | 72364784 | 191262613102000 | 65154832303000 |
| orders.equal_weight_different_ends | — | 4234 | 18068 | 5761557 | 47748797 | 21171017 | 42883892085000 | 19028874514000 |
| orders.same_start_split | — | 12570 | 44581 | 20646256 | 180847230 | 62761840 | 162926872012000 | 56510513217000 |
| repeats.projection | — | — | 22157 | 81865 | 1181209 | 473706 | 1067539012000 | 426445102000 |
| repeats.projection_extra | — | — | 15706 | 45685 | 734139 | 298963 | 663265012000 | 269172222000 |
| repeats.same_order | — | — | 3001 | 45345 | 382557 | 62902 | 349574461000 | 56475456000 |
| repeats.same_order_extra | — | — | 1517 | 22700 | 191379 | 31451 | 174881288000 | 28237728000 |
| repeats.different_order | — | — | 19166 | 36530 | 798710 | 410804 | 718019565000 | 369969646000 |
| repeats.different_order_extra | — | — | 14189 | 22985 | 542760 | 267512 | 488383724000 | 240934494000 |
| repeats.unknown_order | — | — | 0 | 0 | 0 | 0 | 0 | 0 |

[run/treatments.json](../../results/run/treatments.json) · 371 window candidates, 0 keys without a known order. Window index is zero-based in greedy order. End is exclusive. clipped_C uses intersections and whole.C uses full rows.

| windows[] | start | end | clipped_C | whole.rows | whole.C | whole.T | whole.P |
|---|---|---|---|---|---|---|---|
| 0 | 2024-05-02 | 2024-05-09 | 32000403911000 | 12819 | 50396618011000 | 55882002 | 46712131 |
| 1 | 2024-10-09 | 2024-10-16 | 28983489825000 | 18957 | 29687095978000 | 32945456 | 16668270 |
| 2 | 2024-03-21 | 2024-03-28 | 24058976516000 | 16907 | 25486658134000 | 28277403 | 12258542 |

Removal masses from treatments.json → removed[variant], at original cadence. Eligibility uses retained/lost/new/neither in [eligibility.csv](../../results/tables/eligibility.csv).

| variant | rows | T | P | C | E | L-eligibility | retained/lost/new/neither |
|---|---|---|---|---|---|---|---|
| clean_id | 0 | 0 | 0 | 0 | 0 | 26–29 | 236 / 0 / 0 / 0 |
| clean_rows | 323429 | 180822111 | 32351926 | 162756280951000 | 29136367231000 | 30–33 | 136 / 100 / 0 / 0 |
| clean_dates | 202141 | 104488797 | 16047512 | 94102187066000 | 14449948554000 | 34–37 | 172 / 64 / 0 / 0 |
| drop_invalid_operator | 69961 | 34447015 | 5041794 | 30943606380000 | 4543446660000 | 38–41 | 221 / 15 / 0 / 0 |
| collapse | 15706 | 734139 | 298963 | 663265012000 | 269172222000 | 42–45 | 236 / 0 / 0 / 0 |
| collapse_order | 1517 | 191379 | 31451 | 174881288000 | 28237728000 | 46–49 | 236 / 0 / 0 / 0 |
| unscheduled | 38641 | 26932109 | 400828 | 24218670104000 | 360572900000 | 50–53 | 236 / 0 / 0 / 0 |
| motive0 | 168293 | 307458041 | 134802582 | 277253740283000 | 121369456389000 | 54–57 | 236 / 0 / 0 / 0 |
| no3 | 81630 | 238032928 | 121942947 | 214504550415000 | 109790712436000 | 58–61 | 236 / 0 / 0 / 0 |
| no6 | 53100 | 59959943 | 12335602 | 54208063639000 | 11109334417000 | 62–65 | 236 / 0 / 0 / 0 |
| single_end | 55473 | 201496904 | 72498149 | 181493875133000 | 65270353235000 | 66–69 | 236 / 0 / 0 / 0 |
| clean_population | 18850 | 28443464 | 17538518 | 25471092895000 | 15779725829000 | 70–73 | 229 / 7 / 0 / 0 |
| drop_heaviest | 236 | 25301772 | 12202916 | 22761095185000 | 10978909252000 | 74–77 | 236 / 0 / 0 / 0 |
| drop_longest | 236 | 1559477 | 1507701 | 1403585354000 | 1356986954000 | 78–81 | 236 / 0 / 0 / 0 |
| drop_order | 1377 | 35501926 | 16650275 | 31930270772000 | 14966972015000 | 82–85 | 236 / 0 / 0 / 0 |
| drop_cluster | 7 | 3632858 | 3451962 | 3273461940000 | 3109688100000 | 86–89 | 236 / 0 / 0 / 0 |
| peak_week | 12819 | 55882002 | 46712131 | 50396618011000 | 42057519528000 | 90–93 | 236 / 0 / 0 / 0 |
| peak_three | 48683 | 117104861 | 75638943 | 105570372123000 | 68101756706000 | 94–97 | 236 / 0 / 0 / 0 |

<a id="replays"></a>

### Replay denominators and changes

[sampled-criteria.csv](../../results/tables/sampled-criteria.csv) Each line has its own N, operator count and T. New A/R gives new flag decisions over stock. Demand uses demanding contributions alone. Removed counts decisions after removing those contributions. The final two column pairs count unresolved and severe keys with the corresponding exposure fraction in percent.

| L | variant | N | ops | T | stock/flag | new-A/R | gain-pp/T-pp | demand/ops | removed | unresolved/T-% | severe/T-% |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | base | 236 | 38 | 580078387 | 53 / 143 | 0 / 90 | 38.1356 / 50.7093 | 9 / 7 | 64 | 52 / 21.677 | 20 / 10.9132 |
| 3 | m5 | 236 | 38 | 1741681590 | 53 / 157 | 2 / 102 | 44.0678 / 56.7902 | 15 / 8 | 69 | 56 / 22.5736 | 23 / 11.8675 |
| 4 | m30 | 236 | 38 | 289868893 | 49 / 131 | 1 / 81 | 34.7458 / 41.7997 | 6 / 5 | 60 | 48 / 19.3073 | 17 / 9.56858 |
| 5 | m60 | 236 | 38 | 144752021 | 48 / 118 | 2 / 68 | 29.661 / 34.7379 | 1 / 1 | 58 | 46 / 18.8922 | 16 / 9.16882 |
| 6 | shift | 236 | 38 | 581105310 | 54 / 145 | 2 / 89 | 38.5593 / 50.6383 | 11 / 7 | 64 | 51 / 21.2461 | 18 / 10.1183 |
| 7 | relaxed | 236 | 38 | 580078387 | 53 / 143 | 0 / 90 | 38.1356 / 50.7093 | 9 / 7 | 64 | 52 / 21.677 | 20 / 10.9132 |
| 8 | clean_id | 236 | 38 | 580078387 | 53 / 143 | 0 / 90 | 38.1356 / 50.7093 | 9 / 7 | 64 | 52 / 21.677 | 20 / 10.9132 |
| 9 | clean_rows | 136 | 22 | 399256276 | 30 / 85 | 0 / 55 | 40.4412 / 58.8505 | 7 / 5 | 42 | 27 / 16.4655 | 10 / 7.60345 |
| 10 | clean_dates | 172 | 31 | 475589590 | 39 / 108 | 0 / 69 | 40.1163 / 56.8765 | 8 / 6 | 50 | 36 / 19.1801 | 14 / 8.71374 |
| 11 | drop_invalid_operator | 221 | 37 | 545631372 | 49 / 138 | 0 / 89 | 40.2715 / 53.563 | 9 / 7 | 63 | 45 / 19.0642 | 15 / 7.96285 |
| 12 | collapse | 236 | 38 | 579344248 | 53 / 144 | 1 / 90 | 38.5593 / 51.0274 | 9 / 7 | 65 | 53 / 21.7496 | 20 / 10.8993 |
| 13 | collapse_order | 236 | 38 | 579887008 | 53 / 143 | 0 / 90 | 38.1356 / 50.7246 | 9 / 7 | 64 | 53 / 21.7727 | 20 / 10.9163 |
| 14 | unscheduled | 236 | 38 | 553146278 | 50 / 147 | 0 / 97 | 41.1017 / 54.5066 | 10 / 8 | 68 | 51 / 20.7541 | 17 / 9.7307 |
| 15 | motive0 | 236 | 38 | 272620346 | 88 / 157 | 2 / 67 | 29.2373 / 29.0146 | 1 / 1 | 57 | 61 / 32.8331 | 16 / 12.6549 |
| 16 | no3 | 236 | 38 | 342045459 | 69 / 137 | 1 / 67 | 28.8136 / 30.0644 | 2 / 2 | 51 | 70 / 35.7055 | 18 / 13.6507 |
| 17 | no6 | 236 | 38 | 520118444 | 64 / 157 | 0 / 93 | 39.4068 / 53.42 | 9 / 7 | 69 | 46 / 18.4312 | 16 / 9.21961 |
| 18 | single_end | 236 | 38 | 378581483 | 50 / 160 | 0 / 110 | 46.6102 / 51.6131 | 9 / 5 | 81 | 51 / 25.4927 | 20 / 15.4813 |
| 19 | clean_population | 229 | 37 | 551634923 | 50 / 137 | 0 / 87 | 37.9913 / 49.028 | 8 / 6 | 63 | 52 / 22.7947 | 20 / 11.4759 |
| 20 | drop_heaviest | 236 | 38 | 554776615 | 53 / 141 | 2 / 86 | 37.2881 / 49.3075 | 9 / 7 | 61 | 62 / 24.5354 | 23 / 11.8126 |
| 21 | drop_longest | 236 | 38 | 578518910 | 55 / 145 | 0 / 90 | 38.1356 / 50.6067 | 9 / 7 | 64 | 51 / 21.5211 | 22 / 11.6918 |
| 22 | drop_order | 236 | 38 | 544576461 | 52 / 144 | 1 / 91 | 38.9831 / 50.6331 | 8 / 6 | 62 | 61 / 24.7765 | 22 / 12.1859 |
| 23 | drop_cluster | 236 | 38 | 576445529 | 53 / 143 | 0 / 90 | 38.1356 / 50.3987 | 9 / 7 | 64 | 52 / 21.8136 | 20 / 10.982 |
| 24 | peak_week | 236 | 38 | 524196385 | 52 / 139 | 1 / 86 | 36.8644 / 43.3912 | 7 / 5 | 61 | 54 / 24.2214 | 19 / 11.5385 |
| 25 | peak_three | 236 | 38 | 462973526 | 58 / 142 | 0 / 84 | 35.5932 / 40.4584 | 6 / 5 | 54 | 56 / 27.4492 | 21 / 13.5624 |

[sampled-changes.csv](../../results/tables/sampled-changes.csv) Criteria toggles and changes to the all-key sharp flag and square-root rankings or 5 pp margins. See the same file under family=pair, subset or field for every changed comparison. [Replay totals](replays.csv) supplies exact numerators and operator breadth including anonymous deletions. [sampled-other-grids.csv](../../results/tables/sampled-other-grids.csv) covers m5 and m60, sampled-decisions.csv the other explicit per-key variants. Leave-one-operator-out results reuse base rows after removal.

| L | variant | setting | measure | base | current |
|---|---|---|---|---|---|
| 231 | m5 | — | demand_5pp | False | True |
| 232 | m5 | — | demand_margin | False | True |
| 233 | m5 | — | positive_numeric | False | True |
| 234 | m30 | all\|flag | clear_5pp | True | False |
| 235 | m30 | all\|flag | ranking_T | flag>small>balanced | small>flag>balanced |
| 442 | m60 | all\|flag | clear_5pp | True | False |
| 443 | m60 | all\|flag | ranking_T | flag>small>balanced | small>flag>balanced |
| 689 | m60 | — | demand_3ops | True | False |
| 993 | clean_rows | — | demand_5pp | False | True |
| 994 | clean_rows | — | demand_margin | False | True |
| 995 | clean_rows | — | positive_numeric | False | True |
| 1478 | motive0 | all\|sqrt | ranking | sqrt>dyadic>reserved>uniform | dyadic=sqrt>reserved>uniform |
| 1479 | motive0 | all\|sqrt | ranking_T | sqrt>dyadic>reserved>uniform | dyadic>sqrt>reserved>uniform |
| 2007 | motive0 | — | demand_3ops | True | False |
| 2442 | no3 | — | demand_3ops | True | False |
| 2723 | single_end | all\|sqrt | ranking | sqrt>dyadic>reserved>uniform | dyadic=sqrt>reserved>uniform |

<a id="operators"></a>

### Operator deletions and pooled targets

[sampled-operator-ranges.csv](../../results/tables/sampled-operator-ranges.csv) Each trial removes one operator. Source rows include all ties. Ranges here omit the operator codes. Values ending in pp use percentage points. The remaining rows give counts and mass.

| L | measure | trials | defined | base | minimum | maximum |
|---|---|---|---|---|---|---|
| 2 | N | 38 | 38 | 236 | 218 | 235 |
| 3 | T | 38 | 38 | 580078387 | 505746114 | 579521350 |
| 4 | operators | 38 | 38 | 38 | 37 | 37 |
| 6 | paired_accept | 38 | 38 | 78 | 65 | 78 |
| 7 | paired_reject | 38 | 38 | 158 | 144 | 158 |
| 30 | gain_pp | 38 | 38 | 38.1356 | 35.6164 | 40.9091 |
| 31 | gain_weighted_pp | 38 | 38 | 50.7093 | 43.4648 | 53.563 |
| 34 | demand_ops | 38 | 38 | 7 | 6 | 7 |
| 35 | demand_pp | 38 | 38 | 3.81356 | 3.0303 | 4.12844 |
| 54 | unresolved_ops | 38 | 38 | 19 | 18 | 19 |
| 55 | unresolved_pp | 38 | 38 | 22.0339 | 20.1754 | 23.7443 |
| 56 | unresolved_weighted_pp | 38 | 38 | 21.677 | 18.5147 | 24.8629 |
| 59 | severe_ops | 38 | 38 | 12 | 11 | 12 |
| 60 | severe_pp | 38 | 38 | 8.47458 | 6.78733 | 9.13242 |
| 61 | severe_weighted_pp | 38 | 38 | 10.9132 | 7.96285 | 12.5172 |

[sampled-operator-summary.csv](../../results/tables/sampled-operator-summary.csv) One target per operator. The summed calculation adds within-key bounds before applying the threshold. The pooled calculation re-encodes the combined history. [Operator transitions](../../results/tables/sampled-operator-changes.csv) use method, sum_label and pooled_label. [Operator cases](../../results/tables/sampled-operator-cases.csv) use the same method names.

| L | method | N | T | sum_settled | pooled_settled | sum_only | pooled_only | sum_only_T | pooled_only_T |
|---|---|---|---|---|---|---|---|---|---|
| 2 | paired | 38 | 580078387 | 38 | 38 | 0 | 0 | 0 | 0 |
| 3 | stock | 38 | 580078387 | 7 | 5 | 2 | 0 | 18605005 | 0 |
| 4 | flag | 38 | 580078387 | 21 | 6 | 15 | 0 | 324117070 | 0 |
| 5 | balanced | 38 | 580078387 | 7 | 5 | 2 | 0 | 18605005 | 0 |
| 6 | small | 38 | 580078387 | 14 | 6 | 8 | 0 | 263739331 | 0 |
| 7 | uniform | 38 | 580078387 | 7 | 5 | 2 | 0 | 18605005 | 0 |
| 8 | reserved | 38 | 580078387 | 26 | 10 | 16 | 0 | 310530247 | 0 |
| 9 | dyadic | 38 | 580078387 | 27 | 15 | 12 | 0 | 225117580 | 0 |
| 10 | sqrt | 38 | 580078387 | 27 | 16 | 11 | 0 | 181979748 | 0 |
| 11 | exact | 38 | 580078387 | 28 | 17 | 11 | 0 | 168022596 | 0 |
| 12 | stock_block | 38 | 580078387 | 7 | 5 | 2 | 0 | 18605005 | 0 |
| 13 | flag_block | 38 | 580078387 | 8 | 5 | 3 | 0 | 70683248 | 0 |
| 14 | balanced_block | 38 | 580078387 | 7 | 5 | 2 | 0 | 18605005 | 0 |
| 15 | small_block | 38 | 580078387 | 9 | 5 | 4 | 0 | 145015521 | 0 |
| 16 | uniform_block | 38 | 580078387 | 7 | 5 | 2 | 0 | 18605005 | 0 |
| 17 | reserved_block | 38 | 580078387 | 11 | 6 | 5 | 0 | 188153353 | 0 |
| 18 | dyadic_block | 38 | 580078387 | 10 | 6 | 4 | 0 | 145015521 | 0 |
| 19 | sqrt_block | 38 | 580078387 | 11 | 7 | 4 | 0 | 113821080 | 0 |
| 20 | exact_block | 38 | 580078387 | 11 | 7 | 4 | 0 | 113821080 | 0 |
| 21 | age_basic | 38 | 580078387 | 21 | 21 | 0 | 0 | 0 | 0 |
| 22 | age_convex | 38 | 580078387 | 32 | 32 | 0 | 0 | 0 | 0 |
| 23 | age_tight | 38 | 580078387 | 36 | 35 | 1 | 0 | 6386656 | 0 |
| 24 | age_tail | 38 | 580078387 | 38 | 38 | 0 | 0 | 0 | 0 |
| 25 | demand_only | 38 | 580078387 | 11 | 6 | 5 | 0 | 188153353 | 0 |
| 26 | demand_removed | 38 | 580078387 | 14 | 6 | 8 | 0 | 263919019 | 0 |

Pooled target in sampled-criteria.csv

| L | N | T | paired_accept | paired_reject | stock | flag | gain | gain_T | demand | unresolved | unresolved_T | severe | severe_T |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 26 | 38 | 580078387 | 11 | 27 | 5 | 6 | 1 | 2996510 | 1 | 21 | 324862468 | 14 | 235971060 |

