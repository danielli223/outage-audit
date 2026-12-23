# Reporting fields and byte checks

This module implements the adjacent fields and layouts in [the approved protocol, §§3–5 and 9](../full-plan.md). All seed values and generated checks here use synthetic integers. No study records were opened for these checks. The implementation interfaces assign age feeds, menu prices and the public eligibility rule to the numerical engine.

## Receiver inputs

The imports below are from `fields.py` in this directory. Inputs are aligned int64 vectors in time order. A capacity is the smaller adjacent stock. A turnover is the capacity less the number of units active continuously over the boundary.

- `symbol(field,m,d)` gives the literal report. The nine names in `FIELDS` follow §4 in order. Stock uses zero as an internal sentinel. At zero capacity the literal small-turnover comparator evaluates to one. No bits are sent at zero capacity.
- `invert(field,m,symbols)` returns the inclusive minimum and maximum turnover arrays. It rejects empty preimages. Each quantized interval is checked using the forward predicate at both endpoints and, where in range, at the two neighboring points. Monotonicity makes these sufficient. Stock admits the entire range and exact admits the symbol itself.
- `rank_info(field,m,symbols)` returns the zero-based ranks and alphabet sizes. `unrank(field,m,ranks)` reverses the rank map. Quantized alphabets are enumerated to capacity 64. Above that all their edges are reachable and distinguishable, since the maximum dyadic edge is 64 and the smallest positive spacing for the square-root formula is at least m/49. Exact uses arithmetic ranks. `bit_width(m)` computes w(m+1), with zero bits for zero. Above the exact double mantissa range, widths use two 32-bit pieces.

Before packing, select only positive capacities through the first sampled tick on or after the next January 1, or all positive capacities for the relaxed comparison. The receiver can make the same selection using public stocks and support. For forced positions the numerical engine uses the known carry. Destination day labels are nonnegative, ordered and may skip empty days. A midnight boundary uses the previous day's final stock.

- `pack(field,m,symbols,layout,days=None)` returns a single byte string. `read(field,m,data,layout,days=None)` recovers literal symbols. Omit day labels for a single batch. Supplying labels concatenates independently right-padded daily batches. Empty batches use zero bytes. Stock always costs zero.
- `pack_costs(field,m,symbols,days,verify=True)` returns `whole` and `daily` totals in **bytes**, each with `fixed`, `rank`, `bitmap`, `index` and `adaptive` in that order. With verification enabled, each layout is emitted, measured, decoded, compared with the source symbols and re-encoded from those decoded symbols. Disabling verification computes arithmetic costs only.

The writer places each integer most-significant bit first in disjoint bit ranges. The adaptive choice uses unpadded payload lengths and the first minimum, then adds two selector bits. The receiver derives the length of each batch from the public widths and received count, positions, bitmap or selector. It reads big-endian windows and checks for trailing bytes, nonzero padding, noncanonical selectors, illegal ranks or literal codes, out-of-range or nonincreasing positions and truncation. It receives no source symbols, true turnover, ranks, packet lengths or sender choices. For the adaptive canonicality check, it reconstructs candidate lengths from decoded symbols alone. A valid bit substitution can encode a different valid message. The production audit detects such a mismatch by comparing the received symbols to those originally sent.

All bin arithmetic is checked against the common capacity ceiling (2⁶³−1−49) div 49. The largest product for legal symbols is 49m and the largest rounding adjustment there is 48. Vectors have a two-million-element limit. Before packet buffers are allocated, the implementation reserves an estimated 1 KiB per eligible boundary, or 2 KiB when any capacity reaches 2²⁴, with a 256 MiB ceiling. The maximum modeled word width, batch lengths, products and offsets under these limits fit signed int64. A breached guard stops processing.

## Development checks on December 22, 2026

These are developer checks. The independent verifier has a separate assignment. No confirmation result is implied.

The first check enumerated the 8,515 capacity and turnover pairs through capacity 129 for each field. Each symbol round-tripped by rank, and every interval contained its source turnover. A second smoke check reproduced the P25 examples and zero-byte empty messages in all layouts. Both succeeded on their first runs.

The saved [scalar script](checks/fields_dev.py) independently builds literal codebooks, generates each bit string and reads the actual production bytes one bit at a time. It checks every d through capacity 129 and at 255, integer cutpoints above 2⁵³, omitted bins, empty inputs, singletons, sparse and full reports, day changes, all four adaptive selectors and malformed inputs. The integer square-root reference uses a separate formula. Reproduce from this directory with assertions enabled.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export MKL_NUM_THREADS=1 BLIS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
nice -n 10 python3 -B -u checks/fields_dev.py
```

First script run completed successfully at 02:40:15 Pacific.

```text
python 3.11.11 numpy 2.3.4
forward, inverse, rank, K, unrank: 78939 small pairs; 6866 unreachable; large edges: 5895
independent scalar bytes, length, read, re-encode: 4140 messages; selectors [0, 1, 2, 3]
P25 examples exact=21c8 flag=21c0; 16 malformed packet or input cases rejected
```

SHA-256 of the tested files

```text
f2511ff54af64873bf1811e2171cdcceee0e207481f36dfc623543203e38c09e  fields.py
94387bba8506bae3d466fcf0bffa7566cc75f9268e637bf2c906fadd97cce582  packing.py
c84af826265b7a3ac9bd841b0a05b2a52f702b841f45dd4871bbfe6c426dee38  checks/fields_dev.py
```
