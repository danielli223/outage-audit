"""Single projection, deterministic cohort and audit. See inputs.md for units."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

DAY = 86_400_000
H8 = DAY // 3
STEP = DAY // 96
MAX = (1 << 63) - 1
MAX_ROWS = 1_500_000
MAX_KEY = 100_000
MAX_KEYS = 1_000
MAX_TICKS = 2_000_000
DIGEST = {
    (2023, "pilot"): "fc9f9413fd440d5e50ab477ec18cf8feafd083197785d63859f629379d051d6e",
    (2024, "study"): "efc99645fb2a7d55f5ce2f6f2b080c83282a95a412b1667a8b50d1ef32b09819",
}
COLUMNS = {
    "g": "IdeConjuntoUnidadeConsumidora", "agent": "SigAgente", "id": "NumCPFCNPJ",
    "s": "DatInicioInterrupcao", "e": "DatFimInterrupcao", "w": "NumUnidadeConsumidora",
    "order": "NumOrdemInterrupcao", "type": "DscTipoInterrupcao",
    "population": "NumConsumidorConjunto", "year": "NumAno",
    "motive": "IdeMotivoExpurgo", "alternate": "IdeMotivoInterrupcao",
}
TYPES = {"não programada": "unscheduled", "programada": "scheduled"}
MOTIVES = ("0", "3", "6", "other", "missing")
THREADS = ("OPENBLAS", "OMP", "MKL", "BLIS", "NUMEXPR")
BAD = ("missing_start", "missing_end", "out_of_year", "zero_duration", "reversed",
       "missing_weight", "zero_weight", "negative_weight", "invalid_duration",
       "invalid_date", "union")
STAGES = ("multirow", "vary_start", "vary_end", "vary_weight", "overlap",
          "equal_weight_different_ends", "same_start_split")
REPEATS = ("projection", "projection_extra", "same_order", "same_order_extra",
           "different_order", "different_order_extra", "unknown_order")


@dataclass
class Panel:
    groups: dict
    audit: dict
    key_ids: dict
    op_ids: dict
    private: Path
    year: int


def year_ms(year):
    return (date(year + 1, 1, 1) - date(year, 1, 1)).days * DAY


def mass(s, e, w):
    """Row first, excluded final. Inputs and all products are Python ints."""
    n = -(-e // STEP) + (-s // STEP)
    return (1, w, w * n, w * max(n - 32, 0), w * (e - s), w * max(e - s - H8, 0))


def measures():
    return dict.fromkeys(("rows", "w", "T", "P", "C", "E"), 0)


def count(cell, values):
    for key, value in zip(("rows", "w", "T", "P", "C", "E"), values):
        cell[key] += value


def invalid_cell():
    return dict.fromkeys(("rows", "usable_w", "calculable", "signed_ms", "absolute_ms",
                          "raw_signed_ms", "raw_absolute_ms", "unknown_weight",
                          "unknown_duration", "positive_ms"), 0)


def bad_row(cell, s, e, w):
    cell["rows"] += 1
    cell["usable_w"] += max(w or 0, 0)
    cell["unknown_weight"] += int(w is None)
    cell["unknown_duration"] += int(s is None or e is None)
    if None not in (s, e, w):
        cell["calculable"] += 1
        cell["raw_signed_ms"] += w * (e - s)
        cell["raw_absolute_ms"] += abs(w * (e - s))
        if w >= 0:
            cell["signed_ms"] += w * (e - s)
            cell["absolute_ms"] += w * abs(e - s)
            cell["positive_ms"] += w * max(e - s, 0)


def merge(dst, src):
    """Merge disjoint keys. No raw labels, IDs or population extrema in these sums."""
    for field, val in src.items():
        if isinstance(val, dict):
            merge(dst.setdefault(field, {}), val)
        elif field.startswith(("min_", "max_")):
            old = dst.get(field)
            combine = min if field.startswith("min_") else max
            dst[field] = val if old is None else old if val is None else combine(old, val)
        else:
            dst[field] = dst.get(field, 0) + val


def _base():
    return dict(keys=0, raw_rows=0, invalid={k: invalid_cell() for k in BAD},
                totals=measures(), type={k: measures() for k in ("scheduled", "unscheduled", "unknown")},
                motive={k: measures() for k in MOTIVES}, raw_type={}, raw_motive={},
                raw_motive_codes={}, motive_codes={},
                raw_clock={k: dict(min_ms=None, max_ms=None, subsecond=0, off_minute=0,
                                   off_grid=0) for k in ("s", "e")},
                missing={k: 0 for k in COLUMNS if k not in ("alternate", "g", "agent")},
                year_mismatch=0, id_affected=0, population_affected=0, eligible=0,
                empty_keys=0, invisible_keys=0, invisible=measures(),
                population=dict(missing=0, nonpositive=0, changing=0, row_exceeds=0,
                                ticks_exceed=0, T_exceed=0, T_overage=0,
                                keys_without_positive_total=0, keys_with_tick_excess=0,
                                valid_missing=measures(), valid_nonpositive=measures(),
                                valid_excess=measures()),
                clock=dict(subsecond=0, off_minute=0, off_grid=0, tail_rows=0,
                           january_end=0, later_end=0, min_start_ms=None, max_start_ms=None,
                           min_end_ms=None, max_end_ms=None, max_duration_ms=None,
                           tail_unit_ms=0, later_unit_ms=0),
                orders={"known": 0, "max_rows": 0,
                        **{k: dict(clusters=0, **measures()) for k in STAGES}},
                repeats={"classes": 0, "same_order_classes": 0, "different_order_classes": 0,
                         **{k: measures() for k in REPEATS}})


def _order_flags(members):
    triples = [(s, e, w) for s, e, w, _ in members]
    starts, ends, weights = (set(values) for values in zip(*triples))
    chronological = sorted(triples)
    # Some pair overlaps iff some consecutive pair in start order overlaps.
    overlap = any(y[0] < x[1] for x, y in zip(chronological, chronological[1:]))
    return dict(multirow=True, vary_start=len(starts) > 1, vary_end=len(ends) > 1,
                vary_weight=len(weights) > 1, overlap=overlap,
                equal_weight_different_ends=len({(w, e) for s, e, w in triples}) > len(weights),
                same_start_split=len({(s, e) for s, e, w in triples}) > len(starts))


def _classes(a, projections, orders, stages, kid):
    r = a["repeats"]
    for triple, names in projections.items():
        if len(names) < 2:
            continue
        values = mass(*triple)
        r["classes"] += 1
        known = Counter(name for name in names if name)
        r["same_order_classes"] += sum(n > 1 for n in known.values())
        r["different_order_classes"] += int(len(known) > 1)
        seen = set()
        for i, name in enumerate(names):
            count(r["projection"], values)
            if i:
                count(r["projection_extra"], values)
            if not name:
                continue
            if known[name] > 1:
                count(r["same_order"], values)
            if name in seen:
                count(r["same_order_extra"], values)
            if len(known) > 1:
                count(r["different_order"], values)
                if seen and name not in seen:
                    count(r["different_order_extra"], values)
            seen.add(name)

    o = a["orders"]
    o["known"] = len(orders)
    o["max_rows"] = max(map(len, orders.values()), default=0)
    for name, members in orders.items():
        if len(members) < 2:
            continue
        flags = _order_flags(members)
        for field, present in flags.items():
            if present:
                o[field]["clusters"] += 1
                for s, e, w, _ in members:
                    count(o[field], mass(s, e, w))
        stages.write(json.dumps(dict(key=kid, order=name, seq=[z[-1] for z in members],
                                    **flags), ensure_ascii=False) + "\n")


def _population(a, frame, populations):
    p = a["population"]
    p["changing"] = int(len(populations) > 1)
    limit = max(populations, default=0)
    p["keys_without_positive_total"] = int(limit <= 0)
    if len(frame) and limit > 0:
        s, e, w = (frame[k].to_numpy() for k in ("s", "e", "w"))
        n = int(e.max()) // STEP + 2
        if n > MAX_TICKS or len(w) * int(w.max()) > MAX:
            raise OverflowError("stock allocation or stock range")
        delta = np.zeros(n, dtype=np.int64)
        for vector, sign in ((s, 1), (e, -1)):
            np.add.at(delta, vector // STEP + (vector % STEP != 0), sign * w)
        x = delta.cumsum()
        if x.min() < 0 or x[-1] != 0 or sum(map(int, x)) != a["totals"]["T"]:
            raise ValueError("population audit stock reconciliation")
        above = x[x > limit]
        p["ticks_exceed"] = len(above)
        p["keys_with_tick_excess"] = int(bool(len(above)))
        p["T_exceed"] = sum(map(int, above))
        p["T_overage"] = p["T_exceed"] - len(above) * limit
    a["population_affected"] = int(any(p[k] for k in
                                      ("missing", "nonpositive", "row_exceeds", "ticks_exceed")))


def _inspect(table, year, stages, kid, invalid_log):
    a = _base()
    a.update(raw_rows=len(table), keys=1)
    stop = year_ms(year)
    records, populations, ids = [], set(), set()
    projections, orders = defaultdict(list), defaultdict(list)
    fields = ("s", "e", "w", "order", "seq", "type", "motive", "population", "year", "id")
    for s, e, w, order, seq, typ, motive, pop, yr, entity in zip(
            *(table[k].to_pylist() for k in fields)):
        order = (order or "").strip()
        typ = (typ or "").strip().casefold()
        t = TYPES.get(typ, "unknown")
        m = "missing" if motive is None else str(motive) if motive in (0, 3, 6) else "other"
        for k, v in (("order", order or None), ("type", typ or None), ("s", s), ("e", e),
                     ("w", w), ("population", pop), ("id", entity), ("year", yr), ("motive", motive)):
            a["missing"][k] += int(v is None)
        if entity is not None:
            ids.add(entity)
        a["year_mismatch"] += int(yr is not None and yr != year)
        code = "missing" if motive is None else str(motive)
        for side, stamp in (("s", s), ("e", e)):
            if stamp is None:
                continue
            clock = a["raw_clock"][side]
            if clock["min_ms"] is None or stamp < clock["min_ms"]:
                clock["min_ms"] = stamp
            if clock["max_ms"] is None or stamp > clock["max_ms"]:
                clock["max_ms"] = stamp
            clock["subsecond"] += int(bool(stamp % 1000))
            clock["off_minute"] += int(bool(stamp % 60_000))
            clock["off_grid"] += int(bool(stamp % STEP))
        for field, label in (("raw_type", t), ("raw_motive", m), ("raw_motive_codes", code)):
            a[field][label] = a[field].get(label, 0) + 1
        p = a["population"]
        if pop is not None:
            populations.add(pop)
        p["missing"] += int(pop is None)
        p["nonpositive"] += int(pop is not None and pop <= 0)
        p["row_exceeds"] += int(pop is not None and pop > 0 and w is not None and w > pop)
        flags = (s is None, e is None, s is not None and not 0 <= s < stop,
                 None not in (s, e) and e == s, None not in (s, e) and e < s,
                 w is None, w == 0, w is not None and w < 0)
        if any(flags):
            flags += (any((flags[0], flags[1], flags[3], flags[4])), any(flags[:5]), True)
            causes = [k for k, active in zip(BAD, flags) if active]
            for k in causes:
                bad_row(a["invalid"][k], s, e, w)
            invalid_log.write(json.dumps(dict(key=kid, seq=seq, causes=causes)) + "\n")
            continue
        if e > (MAX_TICKS - 2) * (STEP // 3):
            raise ValueError("tail exceeds five-minute memory guard")
        values = mass(s, e, w)
        for cell in (a["totals"], a["type"][t], a["motive"][m]):
            count(cell, values)
        if code not in a["motive_codes"]:
            a["motive_codes"][code] = measures()
        count(a["motive_codes"][code], values)
        if pop is None:
            count(p["valid_missing"], values)
        elif pop <= 0:
            count(p["valid_nonpositive"], values)
        elif w > pop:
            count(p["valid_excess"], values)
        if not values[2]:
            count(a["invisible"], values)
        if not order:
            count(a["repeats"]["unknown_order"], values)
        else:
            orders[order].append((s, e, w, seq))
        projections[s, e, w].append(order)
        records.append((s, e, w, order, seq, t, m, pop))
        c = a["clock"]
        c["subsecond"] += int(bool(s % 1000 or e % 1000))
        c["off_minute"] += int(bool(s % 60000 or e % 60000))
        c["off_grid"] += int(bool(s % STEP or e % STEP))
        c["tail_rows"] += int(e > stop)
        c["january_end"] += int(stop < e < stop + 31 * DAY)
        c["later_end"] += int(e >= stop + 31 * DAY)
        c["tail_unit_ms"] += w * max(e - stop, 0)
        c["later_unit_ms"] += w * max(e - stop - 31 * DAY, 0)
        for field, val in (("start_ms", s), ("end_ms", e), ("duration_ms", e - s)):
            if field != "duration_ms":
                old = c["min_" + field]
                c["min_" + field] = val if old is None else min(old, val)
            c["max_" + field] = max(c["max_" + field] or 0, val)

    frame = pd.DataFrame.from_records(records, columns=fields[:8], coerce_float=False)
    # Nullable integer population must never pass through float rounding.
    frame["population"] = pd.array([r[-1] for r in records], dtype="Int64")
    frame = frame.astype({"s": "int64", "e": "int64", "w": "int64", "seq": "int64",
                          "type": "category", "motive": "category"})
    if not frame.seq.is_monotonic_increasing or not frame.seq.is_unique:
        raise ValueError("source ordering")
    if len(frame) + a["invalid"]["union"]["rows"] != len(table):
        raise ValueError("key accounting")
    for cls in ("type", "motive", "motive_codes"):
        for field, total in a["totals"].items():
            if sum(value[field] for value in a[cls].values()) != total:
                raise ValueError("exhaustive class reconciliation")
    _classes(a, projections, orders, stages, kid)
    _population(a, frame, populations)
    a["eligible"] = int(a["totals"]["T"] > 0)
    a["empty_keys"] = int(frame.empty)
    a["invisible_keys"] = int(bool(len(frame)) and not a["eligible"])
    return frame, a, ids


def _stream(batches, year, mode, private, meta):
    import tempfile
    private = Path(private)
    private.mkdir(parents=True, mode=0o700, exist_ok=True)
    private = Path(tempfile.mkdtemp(prefix="input-", dir=private))
    samples = []
    selected = footprint = n = 0
    s = dict(missing_group=0, nonpositive_group=0, empty_agent=0, missing_id=0,
             selected_empty_agent=0, selected_missing_id=0, selected_rows=0,
             max_batch_bytes=0, max_batch_rows=0)
    rejects = defaultdict(lambda: defaultdict(invalid_cell))
    mismatch = Counter()
    for batch in batches:
        size = len(batch)
        if size > 32_768 or batch.nbytes > 64 * 1024**2:
            raise MemoryError("input batch exceeds bound")
        s["max_batch_rows"] = max(s["max_batch_rows"], size)
        s["max_batch_bytes"] = max(s["max_batch_bytes"], batch.nbytes)
        code = batch.column("g")
        g = code.fill_null(0).to_numpy()
        agent = pc.utf8_trim_whitespace(batch.column("agent").fill_null(""))
        missing = pc.equal(agent, "").to_numpy(zero_copy_only=False)
        keep = g > 0
        if mode == "pilot":
            keep &= g % 101 == 23
        elif mode == "study":
            keep &= (g % 13 == 7) & (g % 101 != 23)
        elif mode != "fixture":
            raise ValueError("unknown selection")
        s["selected_rows"] += int(keep.sum())
        s["missing_group"] += code.null_count
        s["nonpositive_group"] += int((g <= 0).sum()) - code.null_count
        s["empty_agent"] += int(missing.sum())
        s["missing_id"] += batch.column("id").null_count
        s["selected_empty_agent"] += int((keep & missing).sum())
        s["selected_missing_id"] += batch.column("id").filter(pa.array(keep)).null_count
        orphan = (g <= 0) | (keep & missing)
        if orphan.any():
            rows = (column.filter(pa.array(orphan)).to_pylist() for column in
                    (code, agent, batch.column("s"), batch.column("e"), batch.column("w")))
            for group, op, start, end, weight in zip(*rows):
                key = "missing_group" if group is None else "nonpositive_group" if group <= 0 else "empty_agent"
                bad_row(rejects[op][key], start, end, weight)
        keep &= ~missing
        selected += int(keep.sum())
        if selected > MAX_ROWS:
            raise MemoryError("selected panel guard")
        if keep.any():
            mask = pa.array(keep)
            cols = {name: (agent if name == "agent" else batch.column(name)).filter(mask)
                    for name in batch.schema.names}
            cols["seq"] = pa.array(np.flatnonzero(keep) + n, type=pa.int64())
            if "alternate" in cols:
                for primary, alt in zip(cols["motive"].to_pylist(), cols.pop("alternate").to_pylist()):
                    if primary != alt:
                        mismatch[f"{primary}/{alt}"] += 1
            sample = pa.record_batch(cols)
            footprint += sample.nbytes
            if footprint > 200 * 1024**2 or 3 * footprint + selected * 240 > 900 * 1024**2:
                raise MemoryError("projected materialization exceeds panel bound")
            samples.append(sample)
        n += size
    if n != meta["metadata_rows"] or selected + s["selected_empty_agent"] != s["selected_rows"]:
        raise ValueError("input count disagreement")
    s.update(scanned=n, selected_bytes=footprint, selected_attributable=selected,
             motive_disagreements=dict(mismatch), **meta)
    return _assemble(samples, year, mode, private, s, rejects)


def _assemble(samples, year, mode, private, scan, rejects):
    if samples:
        raw = pa.Table.from_batches(samples).combine_chunks()
        samples.clear()
        keys = raw.select(["g", "agent"]).to_pandas(use_threads=False)
        indices = keys.groupby(["g", "agent"], sort=False).indices
        del keys
    else:
        indices = {}
    if len(indices) > MAX_KEYS or sum(map(len, indices.values())) != scan["selected_attributable"]:
        raise ValueError("key count or grouping bound")
    selected = sorted((int(g), op) for g, op in indices)
    scan["keys_before_cap"] = len(selected)
    scan["operators_before_cap"] = len({op for _, op in selected})
    if mode == "pilot":
        selected = selected[:32]
    key_ids = {key: f"K{i:04}" for i, key in enumerate(selected, 1)}
    op_ids = {op: f"O{i:03}" for i, op in enumerate(sorted({k[1] for k in selected}), 1)}
    id_ops, op_ids_seen, agents_by_code = (defaultdict(set) for _ in range(3))
    missing, groups, audits = set(), {}, {}
    with (private / "stages.jsonl").open("x") as stages, (private / "invalid.jsonl").open("x") as invalid:
        for key, kid in key_ids.items():
            g, op = key
            positions = indices[key]
            if len(positions) > MAX_KEY:
                raise MemoryError("per-key materialization guard")
            rows = raw.take(pa.array(positions))
            frame, a, ids = _inspect(rows, year, stages, kid, invalid)
            agents_by_code[g].add(op)
            op_ids_seen[op].update(ids)
            for i in ids:
                id_ops[i].add(op)
            if a["missing"]["id"]:
                missing.add(op)
            groups[key] = frame
            audits[kid] = a
    multi = {op for op, ids in op_ids_seen.items() if len(ids) > 1}
    shared = {op for ops in id_ops.values() if len(ops) > 1 for op in ops}
    affected = shared | multi | missing
    identity = dict(operators=len(op_ids), distinct_ids=len(id_ops),
                    operators_with_missing_ids=len(missing),
                    operators_with_multiple_ids=len(multi),
                    ids_with_multiple_operators=sum(len(ops) > 1 for ops in id_ops.values()),
                    operators_sharing_ids=len(shared),
                    codes_with_multiple_operators=sum(len(ops) > 1 for ops in agents_by_code.values()),
                    affected_operators=sorted(op_ids[op] for op in affected))
    audit = _base()
    by_operator = {oid: _base() for oid in op_ids.values()}
    for (g, op), kid in key_ids.items():
        a = audits[kid]
        a["id_affected"] = int(op in affected)
        merge(audit, a)
        merge(by_operator[op_ids[op]], a)
        a["operator"] = op_ids[op]
    for op, oid in op_ids.items():
        by_operator[oid]["identity"] = dict(missing=op in missing, multiple=op in multi,
                                            shared=op in shared, distinct_ids=len(op_ids_seen[op]))
    if audit["raw_rows"] != audit["totals"]["rows"] + audit["invalid"]["union"]["rows"]:
        raise ValueError("panel valid and invalid totals")
    scan["outside_cap"] = scan["selected_attributable"] - audit["raw_rows"]
    if scan["outside_cap"] < 0 or (mode != "pilot" and scan["outside_cap"]):
        raise ValueError("panel cap or selector count")
    extras = {op: f"U{i:03}" for i, op in enumerate(sorted(set(rejects) - set(op_ids) - {""}), 1)}
    orphan = {op_ids.get(op, extras.get(op, "unassigned")): dict(rows) for op, rows in rejects.items()}
    unmatched = {}
    for rows in orphan.values():
        merge(unmatched, rows)
    for field, source in (("empty_agent", "selected_empty_agent"), ("missing_group", "missing_group"),
                          ("nonpositive_group", "nonpositive_group")):
        if unmatched.get(field, {}).get("rows", 0) != scan[source]:
            raise ValueError("unattributable row reconciliation")
    audit.update(year=year, mode=mode, scan=scan, identity=identity, by_key=audits,
                 by_operator=by_operator, unassignable=unmatched, unassignable_by_operator=orphan)
    if mode != "pilot" and (audit["missing"]["id"] + scan["selected_empty_agent"] <
                            scan["selected_missing_id"] or
                            audit["missing"]["id"] > scan["selected_missing_id"]):
        raise ValueError("ID accounting")
    mapping = dict(keys={kid: key for key, kid in key_ids.items()},
                   operators={op_ids[op]: sorted(ids) for op, ids in op_ids_seen.items()},
                   additional_operators=extras)
    with (private / "codes.json").open("x") as f:
        json.dump(mapping, f, ensure_ascii=False)
    with (private / "panel.json").open("x") as f:
        json.dump(audit, f, allow_nan=False)
    if mode != "fixture" and (audit["year_mismatch"] or audit["invalid"]["out_of_year"]["rows"]):
        raise ValueError("unexplained year disagreement, see private panel audit")
    return Panel(groups, audit, key_ids, op_ids, private, year)


def from_rows(raw, year, mode="fixture", private=None):
    """Small synthetic data only. seq is the zero-based positional input ordinal."""
    if private is None or len(raw) > 32_768:
        raise ValueError("fixture path or size")
    cols = {}
    for name in COLUMNS:
        if name == "alternate" and name not in raw:
            continue
        kind = pa.string() if name in ("agent", "order", "type") else pa.int64()
        src = raw[name] if name in raw else [None] * len(raw)
        if kind == pa.int64():
            for val in src:
                if pd.notna(val) and (int(val) != val or
                                     isinstance(val, (float, np.floating)) and abs(val) >= 2**53):
                    raise ValueError("ambiguous fixture integer")
        cols[name] = pa.array(src, type=kind, from_pandas=True)
    return _stream([pa.record_batch(cols)], year, mode, private, dict(metadata_rows=len(raw), fixture=True))


def load_panel(source, year, mode, private):
    """Read only the registered file, once for SHA-256 and once for the projection."""
    expected = DIGEST[year, mode]
    if not all(os.environ.get(name + "_NUM_THREADS") == "1" for name in THREADS) or \
            os.environ.get("VECLIB_MAXIMUM_THREADS") != "1":
        raise RuntimeError("set numerical library thread limits before import")
    pa.set_cpu_count(1)
    pa.set_io_thread_count(1)
    if pa.cpu_count() != 1 or pa.io_thread_count() != 1:
        raise RuntimeError("Arrow thread limits")
    with Path(source).open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != expected:
            raise ValueError(f"source checksum disagreement {digest}")
        stream.seek(0)
        f = pq.ParquetFile(stream, pre_buffer=False)
        schema = f.schema_arrow
        columns = dict(COLUMNS)
        if columns["motive"] not in schema.names:
            columns["motive"] = columns.pop("alternate")
        essential = {"g", "agent", "s", "e", "w"}
        absent, types = [], {}
        for name, col in list(columns.items()):
            typ = (pa.timestamp("ms") if name in ("s", "e") else pa.string()
                   if name in ("agent", "type", "order") else pa.int64())
            types[name] = typ
            if col not in schema.names:
                if name in essential:
                    raise ValueError(f"missing essential {col}")
                if name != "alternate":
                    absent.append(name)
                del columns[name]
            elif schema.field(col).type != typ:
                raise ValueError(f"unexpected type for {col}")
        origin = (date(year, 1, 1) - date(1970, 1, 1)).days * DAY

        def project():
            for batch in f.iter_batches(batch_size=32_768, columns=list(columns.values()), use_threads=False):
                out = {name: batch.column(col) for name, col in columns.items()}
                for field in absent:
                    out[field] = pa.nulls(len(batch), type=types[field])
                for field in ("s", "e"):
                    out[field] = pc.subtract_checked(out[field].cast(pa.int64()), origin)
                yield pa.record_batch(out)

        meta = dict(metadata_rows=f.metadata.num_rows, sha256=digest, columns=columns,
                    absent_controls=absent, arrow_cpu=pa.cpu_count(), arrow_io=pa.io_thread_count(),
                    pre_buffer=False, use_threads=False)
        return _stream(project(), year, mode, private, meta)
