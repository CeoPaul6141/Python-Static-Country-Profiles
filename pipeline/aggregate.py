"""Ranks and group aggregates. Financial values always in SDR."""
from __future__ import annotations

from collections import defaultdict


def ranks(values_by_iso: dict[str, float], group_of: dict[str, str]) -> dict[str, dict]:
    """Rank by value descending among reporting countries; ties share the better rank."""
    ordered = sorted(values_by_iso.items(), key=lambda kv: (-kv[1], kv[0]))
    out: dict[str, dict] = {}

    def assign(items, key_rank, key_of):
        prev_v, prev_r = None, 0
        for i, (iso, v) in enumerate(items, 1):
            r = prev_r if v == prev_v else i
            out.setdefault(iso, {})[key_rank] = r
            out[iso][key_of] = len(items)
            prev_v, prev_r = v, r

    assign(ordered, "rank", "of")
    by_group = defaultdict(list)
    for iso, v in ordered:
        by_group[group_of.get(iso)].append((iso, v))
    for items in by_group.values():
        assign(items, "group_rank", "group_of")
    return out


def aggregate(method: str, values: dict[str, float], weights: dict[str, float] | None = None) -> dict | None:
    """Aggregate reporting countries only. Returns None when the method does not aggregate."""
    if not values:
        return None
    if method == "sum":
        return {"value": sum(values.values()), "n": len(values)}
    if method == "weighted-average":
        if not weights:
            return None
        pairs = [(v, weights[i]) for i, v in values.items() if weights.get(i)]
        w = sum(p[1] for p in pairs)
        if not pairs or w == 0:
            return None
        return {"value": sum(v * wt for v, wt in pairs) / w, "n": len(pairs)}
    return None


def main_region(region: str | None) -> str | None:
    """Continent part of a workbook region: 'Africa (Eastern Africa)' -> 'Africa'."""
    if not region:
        return None
    return region.split(" (", 1)[0].strip() or None
