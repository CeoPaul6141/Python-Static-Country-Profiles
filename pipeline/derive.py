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


# ---------------------------------------------------------------------------
# Key performance indicators (country page "KPIs" section). All derived.
# A volume total needs every component reported for that year; a component the
# workbook marks NA (not applicable, e.g. no express service) counts as none.
# Nothing is filled in: a missing component means no KPI for that year.

LETTERS = ("9.2", "9.3")                        # domestic + international dispatch
PARCELS_EXPRESS = ("10.4", "10.5", "10.1", "10.2")
ALL_ITEMS = LETTERS + PARCELS_EXPRESS
POST_OFFICES, STAFF, POPULATION = "4.1", "3.1", "1.2"   # 1.2 is in millions
RESULT, LOCKERS = "5.3", "4.12"
GROWTH_YEARS = 5

# id, label, unit shown under the value, display format, follows currency, formula
KPI_DEFS = (
    ("k.rev_po", "Revenue per post office", "per post office", "compact-amount", True,
     "Operating revenue (5.1) ÷ permanent post offices (4.1)"),
    ("k.rev_emp", "Revenue per employee", "per employee", "compact-amount", True,
     "Operating revenue (5.1) ÷ total staff (3.1)"),
    ("k.vol_po", "Items per post office", "items per post office", "compact-integer", False,
     "Letters, parcels and express items, domestic plus international dispatch (9.2, 9.3, 10.1, 10.2, 10.4, 10.5) "
     "÷ permanent post offices (4.1)"),
    ("k.vol_emp", "Items per employee", "items per employee", "compact-integer", False,
     "Letters, parcels and express items, domestic plus international dispatch (9.2, 9.3, 10.1, 10.2, 10.4, 10.5) "
     "÷ total staff (3.1)"),
    ("k.rev_inh", "Revenue per inhabitant", "per inhabitant", "compact-amount", True,
     "Operating revenue (5.1) ÷ population (1.2)"),
    ("k.pe_inh", "Parcels and express per inhabitant", "items per inhabitant", "decimal-2dp", False,
     "Parcels and express items, domestic plus international dispatch (10.1, 10.2, 10.4, 10.5) ÷ population (1.2)"),
    ("k.margin", "Operating margin", "of operating revenue", "percent-1dp", False,
     "Operating result (5.3) ÷ operating revenue (5.1)"),
    ("k.rev_letter", "Revenue per letter-post item", "per item", "compact-amount", True,
     "Operating revenue (5.1) × letter-post share (6.1) ÷ letter-post items, domestic plus international dispatch (9.2, 9.3)"),
    ("k.rev_parcel", "Revenue per parcel or express item", "per item", "compact-amount", True,
     "Operating revenue (5.1) × parcels and logistics share (6.2) ÷ parcels and express items, "
     "domestic plus international dispatch (10.1, 10.2, 10.4, 10.5)"),
    ("k.lockers", "Parcel lockers per 100,000 inhabitants", "lockers per 100,000 inhabitants", "decimal-2dp", False,
     "Automated parcel lockers (4.12) ÷ population (1.2) × 100,000"),
)


def item_total(values: dict, status: dict, codes, y: int) -> float | None:
    """Sum of the components for year y; None unless each is reported or marked NA."""
    total, seen = 0.0, False
    for c in codes:
        x = values.get(c, {}).get(y)
        if x is not None:
            total, seen = total + x, True
        elif status.get(c, {}).get(y) != "NA":
            return None
    return total if seen else None


def _ratio(a: float | None, b: float | None, scale: float = 1.0) -> float | None:
    return a / b * scale if a is not None and b else None


def kpis(values: dict, status: dict, revenue_by_currency: dict[str, dict[int, float]], years) -> dict:
    """KPI series: {id: {year: value}} or, for money, {id: {currency: {year: value}}}."""
    pop = {y: x * 1e6 for y, x in values.get(POPULATION, {}).items() if x}
    po, staff = values.get(POST_OFFICES, {}), values.get(STAFF, {})
    items = {y: item_total(values, status, ALL_ITEMS, y) for y in years}
    letters = {y: item_total(values, status, LETTERS, y) for y in years}
    pe = {y: item_total(values, status, PARCELS_EXPRESS, y) for y in years}
    sdr = revenue_by_currency.get("sdr", {})
    share = lambda c, y: values.get(c, {}).get(y)

    def plain(f) -> dict[int, float]:
        return {y: x for y in years if (x := f(y)) is not None}

    def money(f) -> dict[str, dict[int, float]]:
        out = {cur: {y: x for y in years if (x := f(rev, y)) is not None} for cur, rev in revenue_by_currency.items()}
        return {cur: s for cur, s in out.items() if s}

    out = {
        "k.rev_po": money(lambda rev, y: _ratio(rev.get(y), po.get(y))),
        "k.rev_emp": money(lambda rev, y: _ratio(rev.get(y), staff.get(y))),
        "k.vol_po": plain(lambda y: _ratio(items[y], po.get(y))),
        "k.vol_emp": plain(lambda y: _ratio(items[y], staff.get(y))),
        "k.rev_inh": money(lambda rev, y: _ratio(rev.get(y), pop.get(y))),
        "k.pe_inh": plain(lambda y: _ratio(pe[y], pop.get(y))),
        "k.margin": plain(lambda y: _ratio(values.get(RESULT, {}).get(y), sdr.get(y) if (sdr.get(y) or 0) > 0 else None, 100)),
        "k.rev_letter": money(lambda rev, y: _ratio(rev.get(y) * share("6.1", y) / 100
                                                   if rev.get(y) is not None and share("6.1", y) is not None else None,
                                                   letters[y])),
        "k.rev_parcel": money(lambda rev, y: _ratio(rev.get(y) * share("6.2", y) / 100
                                                   if rev.get(y) is not None and share("6.2", y) is not None else None,
                                                   pe[y])),
        "k.lockers": plain(lambda y: _ratio(values.get(LOCKERS, {}).get(y), pop.get(y), 1e5)),
    }
    return {k: v for k, v in out.items() if v}


def growth(series: dict[int, float], y: int, span: int = GROWTH_YEARS) -> float | None:
    """Percent change from exactly `span` years earlier. Both years must be reported and the base positive."""
    a, b = series.get(y - span), series.get(y)
    return (b / a - 1) * 100 if a is not None and b is not None and a > 0 else None


def growth_pairs(values: dict, status: dict, revenue_by_currency: dict[str, dict[int, float]], years) -> dict:
    """Five-year revenue growth vs volume growth for letters and for parcels+express.

    {product: {"vol": {year: pct}, "rev": {currency: {year: pct}}}}. Revenue per product =
    operating revenue x reported share (6.1 letters, 6.2 parcels and logistics)."""
    out = {}
    for key, codes, share in (("letters", LETTERS, "6.1"), ("parcels_express", PARCELS_EXPRESS, "6.2")):
        vol = {y: x for y in years if (x := item_total(values, status, codes, y)) is not None}
        vg = {y: g for y in years if (g := growth(vol, y)) is not None}
        rg = {}
        for cur, rev in revenue_by_currency.items():
            amt = {y: rev[y] * values[share][y] / 100 for y in years
                   if rev.get(y) is not None and values.get(share, {}).get(y) is not None}
            g = {y: x for y in years if (x := growth(amt, y)) is not None}
            if g:
                rg[cur] = g
        if vg or rg:
            out[key] = {"vol": vg, "rev": rg}
    return out
