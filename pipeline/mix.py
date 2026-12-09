"""Customer needs: each country's revenue mix (indicators 6.1-6.4) and its largest source.

Shares are used as reported: never rescaled to 100 and never filled. Labelled derived in the UI.
"""
from __future__ import annotations

from collections import defaultdict

LINES = ("6.1", "6.2", "6.3", "6.4")


def shares(values: dict, year: int) -> list[float | None]:
    """The four reported shares for one year, None where not reported."""
    return [values.get(n, {}).get(year) for n in LINES]


def dominant(sh: list[float | None]) -> int | None:
    """Index of the largest source, or None when it cannot be known.

    Known when all four shares are reported, or when one reported share is over 50%
    (no unreported line can then be larger). An exact tie for the top share gives None.
    """
    got = [(v, k) for k, v in enumerate(sh) if v is not None]
    if not got:
        return None
    top = max(v for v, _ in got)
    if len(got) < len(sh) and top <= 50:
        return None
    best = [k for v, k in got if v == top]
    return best[0] if len(best) == 1 and top > 0 else None


def average_mix(rows: list[list[float]]) -> dict | None:
    """Simple average of complete mixes: the typical country, each country counting once.

    Not revenue-weighted on purpose: a few very large posts entering or leaving the
    reporting set would otherwise swing the world mix by 30 points from one year to the next.
    """
    if not rows:
        return None
    return {"shares": [sum(s[k] for s in rows) / len(rows) for k in range(len(LINES))], "n": len(rows)}


def revenue_mix(values_by_iso: dict[str, dict], years, group_of) -> dict:
    """{'countries': {year: {iso: [s1..s4, dom]}}, 'groups': {group: {year: {shares, n}}}}."""
    countries: dict[str, dict] = {}
    groups: dict[str, dict] = defaultdict(dict)
    for y in years:
        row, rows_by = {}, defaultdict(list)
        for iso, vals in values_by_iso.items():
            sh = shares(vals, y)
            if all(v is None for v in sh):
                continue
            row[iso] = sh + [dominant(sh)]
            if all(v is not None for v in sh):
                rows_by["World"].append(sh)
                g = group_of(iso)
                if g:
                    rows_by[g].append(sh)
        if row:
            countries[str(y)] = dict(sorted(row.items()))
        for g, rows in rows_by.items():
            m = average_mix(rows)
            if m:
                groups[g][str(y)] = m
    return {"lines": list(LINES), "countries": countries, "groups": dict(groups)}
