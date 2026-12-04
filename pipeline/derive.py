"""Derived values. Every output here is labelled derived in the UI."""
from __future__ import annotations

PRODUCTS = {
    "letter": ("9.3", "9.4"),
    "parcels": ("10.5", "10.6"),
    "express": ("10.2", "10.3"),
}
REVENUE = "5.1"
REVENUE_LINES = {"letter": "6.1", "parcels": "6.2", "financial": "6.3", "other": "6.4"}


def flows(values: dict, years) -> dict[int, dict]:
    """Exports/imports/net per product; 'all' only when every component is reported."""
    out: dict[int, dict] = {}
    for y in years:
        row: dict[str, dict] = {}
        for p, (ex, im) in PRODUCTS.items():
            a, b = values.get(ex, {}).get(y), values.get(im, {}).get(y)
            if a is not None and b is not None:
                row[p] = {"ex": a, "im": b, "net": a - b}
        if len(row) == len(PRODUCTS):
            ex = sum(r["ex"] for r in row.values())
            im = sum(r["im"] for r in row.values())
            row["all"] = {"ex": ex, "im": im, "net": ex - im}
        if row:
            out[y] = row
    return out


def revenue_lines(revenue_by_currency: dict[str, dict[int, float]], values: dict) -> dict[str, dict]:
    """Amount per line of business = operating revenue x share / 100, for each currency."""
    out: dict[str, dict] = {}
    for cur, rev in revenue_by_currency.items():
        cur_out: dict[int, dict] = {}
        for y, total in rev.items():
            lines = {k: total * values[n][y] / 100 for k, n in REVENUE_LINES.items()
                     if values.get(n, {}).get(y) is not None}
            if lines:
                cur_out[y] = lines
        if cur_out:
            out[cur] = cur_out
    return out


def index_series(series: dict[int, float], start: int, end: int) -> tuple[int | None, dict[int, float]]:
    """Base = 100 at the first reported year >= start. Gaps stay gaps."""
    base = next((y for y in range(start, end + 1) if series.get(y)), None)
    if base is None:
        return None, {}
    return base, {y: series[y] / series[base] * 100 for y in range(base, end + 1) if y in series}
