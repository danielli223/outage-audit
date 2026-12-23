"""One-factor deletions from the same valid rows. See inputs.md for definitions."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
import json

import numpy as np

from panel import DAY, MAX_TICKS, count, mass, measures, merge


@dataclass
class Prepared:
    panel: object
    names: tuple
    audit: dict
    masks: dict

    def apply(self, key, variant):
        """Identity signals unchanged input. Never modify a borrowed frame."""
        if variant not in self.names:
            raise KeyError(variant)
        original = self.panel.groups[key]
        keep = self.masks[key].get(variant)
        return original if keep is None else original.loc[keep].reset_index(drop=True)


def _selection(panel, year):
    """Choose common weeks and the heaviest (operator, order) over all keys."""
    last_end = max((int(f.e.max()) for f in panel.groups.values() if len(f)), default=0)
    ndays = (last_end + DAY - 1) // DAY
    if ndays > (MAX_TICKS + 287) // 288:
        raise MemoryError("calendar materialization")
    # Partial endpoint days plus difference array for intervening full days.
    day = [0] * ndays
    delta = [0] * (ndays + 1)
    best = None
    grouped = defaultdict(list)
    for key in panel.groups:
        grouped[key[1]].append(key)
    for op, keys in grouped.items():
        if sum(len(panel.groups[k]) for k in keys) > 400_000:
            raise MemoryError("operator order-map bound")
        clusters = Counter()
        for key in keys:
            frame = panel.groups[key]
            for s, e, w, order in zip(frame.s, frame.e, frame.w, frame.order):
                if order:
                    clusters[order] += (e - s) * w
                a, b = s // DAY, (e - 1) // DAY
                if a == b:
                    day[a] += w * (e - s)
                else:
                    day[a] += w * ((a + 1) * DAY - s)
                    day[b] += w * (e - b * DAY)
                    delta[a + 1] += w * DAY
                    delta[b] -= w * DAY
        if clusters:
            candidate = min((-amt, op, label) for label, amt in clusters.items())
            if best is None or candidate < best:
                best = candidate

    active = 0
    for i in range(ndays):
        active += delta[i]
        day[i] += active
    if active != 0 or sum(day) != panel.audit["totals"]["C"]:
        raise ArithmeticError("calendar exposure does not reconcile")
    scores = [sum(day[i:i + 7]) for i in range(ndays)]
    ranked = sorted(range(ndays), key=lambda i: (-scores[i], i))
    weeks = []
    for i in ranked:
        if all(abs(i - j) >= 7 for j in weeks):
            weeks.append(i)
            if len(weeks) == 3:
                break
    with (panel.private / "calendar.json").open("x") as f:
        json.dump(dict(daily_C=day, ranked_start_days=ranked, selected=weeks,
                       cluster=best), f)
    start = date(year, 1, 1)
    windows = [dict(start=(start + timedelta(days=i)).isoformat(),
                    end_exclusive=(start + timedelta(days=i + 7)).isoformat(),
                    day=i, clipped_C=scores[i], whole=measures()) for i in weeks]
    return windows, best


def _masks(frame, audit, op, invalid_op, cluster, windows):
    """True denotes a deletion. All masks index the unperturbed frame."""
    n = len(frame)
    drop = {}
    for name, active in (("clean_id", audit["id_affected"]),
                         ("clean_rows", audit["invalid"]["union"]["rows"]),
                         ("clean_dates", audit["invalid"]["invalid_date"]["rows"]),
                         ("clean_population", audit["population_affected"]),
                         ("drop_invalid_operator", op == invalid_op)):
        if active:
            drop[name] = np.ones(n, dtype=bool)
    if not n:
        return drop, [], None
    s, e, seq = (frame[name].to_numpy() for name in ("s", "e", "seq"))
    if (seq[1:] <= seq[:-1]).any():
        raise ValueError("source-order tie breaking requires sorted unique ordinals")
    names = frame.order.to_numpy()
    projection = ["s", "e", "w"]
    drop["collapse"] = frame.duplicated(projection).to_numpy()
    drop["collapse_order"] = frame.duplicated(projection + ["order"]).to_numpy() & (names != "")
    drop["unscheduled"] = (frame.type != "unscheduled").to_numpy()
    drop["motive0"] = (frame.motive != "0").to_numpy()
    drop["no3"] = (frame.motive == "3").to_numpy()
    drop["no6"] = (frame.motive == "6").to_numpy()

    end_by_order = {}
    several_ends = set()
    order_mass = Counter()
    values, heaviest, longest = [], None, None
    for i, (a, b, v, label, j) in enumerate(zip(frame.s, frame.e, frame.w, frame.order, frame.seq)):
        row = mass(a, b, v)
        values.append(row)
        tie = (a, b, v, j, i)
        heavy = (-row[4], *tie)
        long = (a - b, *tie)
        if heaviest is None or heavy < heaviest:
            heaviest = heavy
        if longest is None or long < longest:
            longest = long
        if label:
            order_mass[label] += row[4]
            if end_by_order.setdefault(label, b) != b:
                several_ends.add(label)
    for name, choice in (("drop_heaviest", heaviest), ("drop_longest", longest)):
        drop[name] = np.zeros(n, dtype=bool)
        drop[name][choice[-1]] = True
    drop["single_end"] = frame.order.isin(several_ends).to_numpy()
    winner = min(order_mass, key=lambda k: (-order_mass[k], k), default=None)
    if winner is not None:
        drop["drop_order"] = names == winner
    if cluster is not None and op == cluster[1]:
        drop["drop_cluster"] = names == cluster[2]
    union = np.zeros(n, dtype=bool)
    for i, window in enumerate(windows):
        a = window["day"] * DAY
        b = a + 7 * DAY
        selected = (s < b) & (e > a)
        if i == 0:
            drop["peak_week"] = selected
        union |= selected
        for j in np.flatnonzero(selected):
            count(window["whole"], values[j])
    drop["peak_three"] = union
    return drop, values, winner


def prepare(panel, year):
    if year != panel.year:
        raise ValueError("year mismatch")
    windows, cluster = _selection(panel, year)
    invalid = {op: panel.audit["by_operator"][oid]["invalid"]["invalid_duration"]["rows"]
               for op, oid in panel.op_ids.items()}
    invalid_op = min((op for op in invalid if invalid[op]), key=lambda op: (-invalid[op], op),
                     default=None)
    names = ("clean_id", "clean_rows", "clean_dates")
    if invalid_op is not None:
        names += ("drop_invalid_operator",)
    names += ("collapse", "collapse_order", "unscheduled", "motive0", "no3", "no6",
              "single_end", "clean_population", "drop_heaviest", "drop_longest", "drop_order",
              "drop_cluster", "peak_week", "peak_three")
    masks = {}
    audit = dict(windows=windows, candidates=(max((int(f.e.max()) for f in panel.groups.values()
                                                  if len(f)), default=0) + DAY - 1) // DAY,
                 invalid_operator=panel.op_ids.get(invalid_op),
                 invalid_operator_count=invalid.get(invalid_op, 0),
                 cluster_operator=None if cluster is None else panel.op_ids[cluster[1]],
                 no_known_order=[], removed={k: measures() for k in names}, by_key={})
    with (panel.private / "deletions.jsonl").open("x") as stream:
        for key, frame in panel.groups.items():
            kid = panel.key_ids[key]
            local = panel.audit["by_key"][kid]
            drop, values, winner = _masks(frame, local, key[1], invalid_op, cluster, windows)
            if winner is None:
                audit["no_known_order"].append(kid)
            kept = masks[key] = {}
            lost = audit["by_key"][kid] = {}
            for name, mask in drop.items():
                if not mask.any():
                    continue
                kept[name] = ~mask
                removed = lost[name] = measures()
                for j in np.flatnonzero(mask):
                    count(removed, values[j])
                merge(audit["removed"][name], removed)
                stream.write(json.dumps(dict(key=kid, variant=name,
                                             seq=frame.seq.to_numpy()[mask].tolist())) + "\n")
    totals = audit["removed"]
    if totals["drop_cluster"]["C"] != (0 if cluster is None else -cluster[0]):
        raise ArithmeticError("cluster deletion")
    for name, expected in (("collapse", panel.audit["repeats"]["projection_extra"]),
                           ("collapse_order", panel.audit["repeats"]["same_order_extra"]),
                           ("single_end", panel.audit["orders"]["vary_end"]),
                           ("no3", panel.audit["motive"]["3"]),
                           ("no6", panel.audit["motive"]["6"]),
                           ("peak_week", windows[0]["whole"] if windows else measures())):
        if any(expected[m] != totals[name][m] for m in measures()):
            raise ArithmeticError("removed class disagreement: " + name)
    for name, kept in (("unscheduled", panel.audit["type"]["unscheduled"]),
                       ("motive0", panel.audit["motive"]["0"])):
        if any(kept[m] + totals[name][m] != panel.audit["totals"][m] for m in measures()):
            raise ArithmeticError("retained class disagreement: " + name)
    for window in windows:
        start = window["day"] * DAY
        stop = start + 7 * DAY
        clipped = 0
        for frame in panel.groups.values():
            s, e, w = (frame[k].to_numpy() for k in ("s", "e", "w"))
            indices = np.flatnonzero((e > start) & (s < stop))
            clipped += sum(int(w[j]) * (min(int(e[j]), stop) - max(int(s[j]), start))
                           for j in indices)
        if clipped != window["clipped_C"]:
            raise ArithmeticError("clipped common exposure reconciliation")
    for name, chosen in (("peak_week", windows[:1]), ("peak_three", windows)):
        if not (sum(w["clipped_C"] for w in chosen) <= totals[name]["C"]
                <= sum(w["whole"]["C"] for w in chosen)):
            raise ArithmeticError("peak intersection mass")
    with (panel.private / "treatments.json").open("x") as f:
        json.dump(audit, f, allow_nan=False)
    return Prepared(panel, names, audit, masks)
