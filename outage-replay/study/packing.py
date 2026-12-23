"""Batched MSB-first publisher and separate byte-stream receiver for §5."""
from __future__ import annotations

import numpy as np

from fields import LAYOUTS, _K, _capacity, _vector, bit_width, rank_info, unrank


class _Schedule:
    """Only public information. Empty days have no fields, bits or headers."""
    def __init__(self, field, m, days):
        self.field = field
        self.m = m = _capacity(field, m)
        if np.any(m == 0):
            raise ValueError("prefilter to eligible positive capacities")
        reserve = m.size * (2048 if m.size and m.max() >= 2**24 else 1024)
        if reserve > 256 * 2**20:
            raise MemoryError("packet scratch estimate exceeds 256 MiB")
        if days is None:
            cuts = np.empty(0, dtype=np.int64)
        else:
            days = _vector(days, m.size)
            if np.any(days < 0) or np.any(days[1:] < days[:-1]):
                raise ValueError("destination days must be nonnegative and ordered")
            cuts = np.flatnonzero(days[1:] != days[:-1]) + 1
        self.edges = np.r_[0, cuts, m.size] if m.size else np.array([0], np.int64)
        self.M = np.diff(self.edges)
        self.batch = np.repeat(np.arange(self.M.size), self.M)
        self.cw, self.pw = bit_width(self.M), bit_width(self.M-1)
        self.K = _K(field, m)
        self.rw = bit_width(self.K-1)
        self.vw = bit_width(np.maximum(self.K-2, 0))
        if field in ('stock', 'exact'):
            self.fw = self.rw
        else:
            self.fw = np.full_like(m, 1 if field in ('flag','balanced','small') else 3)

    def sums(self, vector):
        return np.add.reduceat(vector, self.edges[:-1], dtype=np.int64)

    def offsets(self, widths):
        """Starting bit positions relative to each batch's value section."""
        prefix = np.cumsum(widths, dtype=np.int64) - widths
        return prefix - prefix[self.edges[:-1]][self.batch]


def _put(out, offsets, widths, values):
    """Place disjoint words by splitting into octets at arbitrary bit offsets."""
    if not widths.size or not np.any(widths):
        return
    # The extra output byte permits a zero spill after the last physical byte.
    # A word ending at e has low octet (or prefix) ending at e, MSB first.
    end = offsets + widths
    for low in range(0, int(widths.max()), 8):
        active = widths > low
        n = np.minimum(widths[active]-low, 8)
        bit = end[active] - low - n
        i = bit >> 3
        chunk = ((values[active] >> low) & ((1 << n) - 1)) << (16 - (bit & 7) - n)
        np.bitwise_or.at(out, i, (chunk >> 8).astype(np.uint8))
        np.bitwise_or.at(out, i + 1, chunk.astype(np.uint8))


def _exclusive(values):
    return np.cumsum(values, dtype=np.int64) - values


class _Publisher:
    def __init__(self, public, symbols):
        self.book = b = public
        self.symbols = _vector(symbols, b.m.size)
        self.ranks, _ = rank_info(b.field, b.m, self.symbols)
        self.used = self.ranks != 0
        self.q = b.sums(self.used)
        values = b.sums(b.vw * self.used)
        self.lengths = np.stack((b.sums(b.fw), b.sums(b.rw),
                                 b.M + values, b.cw + b.pw * self.q + values))
        self.choice = self.lengths.argmin(axis=0)

    def bits(self, layout):
        if self.book.field == 'stock':
            return np.zeros_like(self.q)
        if layout == 'adaptive':
            return 2 + self.lengths.min(axis=0)
        return self.lengths[LAYOUTS.index(layout)]

    def emit(self, layout):
        b = self.book
        if layout not in LAYOUTS:
            raise ValueError("unknown layout")
        if not b.m.size or b.field == 'stock':
            return b''
        nbytes = (self.bits(layout) + 7) // 8
        base = 8 * _exclusive(nbytes)
        out = np.zeros(int(nbytes.sum()) + 1, np.uint8)
        if layout == 'adaptive':
            codes = self.choice
            _put(out, base, np.full_like(base, 2), codes)
            base += 2
        else:
            codes = np.full_like(base, LAYOUTS.index(layout))
        batch = b.batch
        by_word = codes[batch]
        bitmap = by_word == 2
        index = by_word == 3
        if bitmap.any():
            mask_pos = base[batch] + np.arange(batch.size) - b.edges[batch]
            _put(out, mask_pos[bitmap], np.ones(bitmap.sum(), np.int64),
                 self.used[bitmap].astype(np.int64))
        if index.any():
            send = codes == 3
            _put(out, base[send], b.cw[send], self.q[send])
            positions = np.flatnonzero(index & self.used)
            groups = batch[positions]
            ordinal = np.arange(groups.size) - _exclusive(self.q * send)[groups]
            where = base[groups] + b.cw[groups] + ordinal * b.pw[groups]
            _put(out, where, b.pw[groups], positions-b.edges[groups])
        # Dense symbols/ranks and sparse nondefault ranks have a single
        # variable-width value section per batch, after any metadata.
        base += np.where(codes == 2, b.M,
                         np.where(codes == 3, b.cw + self.q * b.pw, 0))
        widths = np.where(by_word == 0, b.fw,
                          np.where(by_word == 1, b.rw, b.vw * self.used))
        values = np.where(by_word == 0, self.symbols,
                          np.where(by_word == 1, self.ranks, self.ranks - 1))
        _put(out, base[batch] + b.offsets(widths), widths, values)
        if out[-1]:
            raise ArithmeticError("writer exceeded payload")
        return out[:-1].tobytes()


def _take(words, offsets, widths):
    """Independent read by slicing overlapping big-endian 64-bit windows."""
    if not offsets.size:
        return np.empty(0, np.int64)
    if widths.max() > 56:
        first = np.minimum(widths, 56)
        extra = widths - first
        return ((_take(words, offsets, first) << extra) |
                _take(words, offsets + first, extra))
    window = words[offsets >> 3]
    shift = (64 - (offsets & 7) - widths).astype(np.uint64)
    return (window >> shift).astype(np.int64) & ((1 << widths) - 1)


def _receive(b, data, layout):
    """Parse batch boundaries directly from bytes. No publisher state is used."""
    if layout not in LAYOUTS or not isinstance(data, bytes):
        raise ValueError("expected a known layout and a byte string")
    if not b.m.size or b.field == 'stock':
        if data:
            raise ValueError("unexpected bytes for empty message")
        return np.zeros_like(b.m)
    if len(data) > 16 * b.m.size:
        raise ValueError("oversized message")
    # The zero suffix permits unaligned machine reads only. The physical
    # length and padding are checked explicitly for every batch below.
    words = np.ndarray((len(data)+1,), dtype='>u8', buffer=data + bytes(8), strides=(1,))
    limit = len(data) * 8

    def integer(at, width):
        if at + width > limit:
            raise ValueError("truncated metadata")
        if not width:
            return 0
        return (int(words[at >> 3]) >> (64 - (at & 7) - width)) & ((1 << width)-1)

    chosen = np.empty_like(b.M)
    bases = np.empty_like(b.M)
    widths = np.zeros_like(b.m)
    marked = np.zeros(b.m.size, dtype=bool)
    cursor = 0
    specified = LAYOUTS.index(layout)
    for group, (left, right) in enumerate(zip(b.edges, b.edges[1:])):
        start, stop = int(left), int(right)
        M = stop - start
        if specified == 4:
            code = integer(cursor, 2)
            cursor += 2
        else:
            code = specified
        chosen[group] = code
        if code < 2:
            widths[start:stop] = (b.fw if code == 0 else b.rw)[start:stop]
        else:
            if code == 2:
                if cursor + M > limit:
                    raise ValueError("truncated bitmap")
                i, shift = divmod(cursor, 8)
                bitmap = np.unpackbits(np.frombuffer(data, dtype=np.uint8, offset=i,
                                                      count=(M+shift+7)//8))
                marked[start:stop] = bitmap[shift:shift+M]
                cursor += M
            else:
                count_width, pos_width = M.bit_length(), (M-1).bit_length()
                q = integer(cursor, count_width)
                cursor += count_width
                if q > M or cursor + q * pos_width > limit:
                    raise ValueError("invalid nondefault count or truncated positions")
                if q <= 12:
                    prev = -1
                    for _ in range(q):
                        pos = integer(cursor, pos_width)
                        cursor += pos_width
                        if pos <= prev or pos >= M:
                            raise ValueError("invalid index position")
                        marked[start+pos] = True
                        prev = pos
                else:
                    pos = _take(words, cursor + np.arange(q)*pos_width,
                                np.full(q, pos_width, np.int64))
                    cursor += q * pos_width
                    if pos[-1] >= M or np.any(pos[1:] <= pos[:-1]):
                        raise ValueError("invalid index positions")
                    marked[start + pos] = True
            widths[start:stop] = b.vw[start:stop] * marked[start:stop]
        bases[group] = cursor
        cursor += int(widths[start:stop].sum())
        if cursor > limit:
            raise ValueError("truncated value section")
        padding = -cursor % 8
        if integer(cursor, padding):
            raise ValueError("nonzero right padding")
        cursor += padding
    if cursor != limit:
        raise ValueError("trailing bytes")
    # Only now can the value sections be traversed in parallel. Their offsets
    # depend on the received bitmap/index and may differ on each day.
    prefix = _exclusive(widths)
    offset = prefix + (bases - prefix[b.edges[:-1]])[b.batch]
    raw = _take(words, offset, widths)
    by_word = chosen[b.batch]
    fixed = by_word == 0
    ranks = np.where(fixed, 0, raw + marked)
    symbols = unrank(b.field, b.m, ranks)
    symbols[fixed] = raw[fixed]
    if fixed.any() or specified == 4:
        # Reject unreachable literal codes and noncanonical adaptive selectors.
        if specified == 4:
            canonical = _Publisher(b, symbols).choice
            if not np.array_equal(chosen, canonical):
                raise ValueError("noncanonical adaptive layout")
        else:
            rank_info(b.field, b.m, symbols)
    return symbols


def encode(field, m, symbols, layout, days=None):
    return _Publisher(_Schedule(field, m, days), symbols).emit(layout)


def decode(field, m, data, layout, days=None):
    return _receive(_Schedule(field, m, days), data, layout)


def costs(field, m, symbols, days, verify=True):
    result = {}
    for mode, labels in (('whole', None), ('daily', days)):
        book = _Schedule(field, m, labels)
        writer = _Publisher(book, symbols)
        totals = {}
        for layout in LAYOUTS:
            price = int(((writer.bits(layout) + 7) // 8).sum())
            if verify:
                payload = writer.emit(layout)
                if len(payload) != price:
                    raise ArithmeticError("emitted length disagrees with cost")
                decoded = _receive(book, payload, layout)
                if not np.array_equal(decoded, writer.symbols):
                    raise ArithmeticError("received symbols disagree with transmitted report")
                if _Publisher(book, decoded).emit(layout) != payload:
                    raise ArithmeticError("re-encoding changed bytes")
            totals[layout] = price
        result[mode] = totals
    return result
