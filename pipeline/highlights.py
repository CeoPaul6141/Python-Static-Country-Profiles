"""Yearly Highlights: winners and losers over the five years to a selected year.

A country qualifies for a metric in year Y only when every input is reported in each
of the six years Y-5 .. Y. Nothing is filled: a gap in any year drops the country
from that metric for that year. Every value written here is derived and labelled so.
"""
from __future__ import annotations

SPAN = 5

# National Post volume: domestic service plus international dispatch, for letters, parcels
# and express. Receipts are left out so an item is counted once, by the country that posts it.
VOLUME = ("9.2", "9.3", "10.4", "10.5", "10.1", "10.2")
EXPORTS = ("9.3", "10.5", "10.2")   # international dispatch
IMPORTS = ("9.4", "10.6", "10.3")   # international receipt
OPERATORS, REVENUE, STAFF, RATE = "2.1", "5.1", "3.1", "1.5"

DEFINITIONS = {
    "competition": {"title": "Market competition", "inputs": [OPERATORS],
                    "measure": "Change in the number of licensed, authorised or declared operators (2.1)"},
    "revenue": {"title": "Revenue growth", "inputs": [REVENUE],
                "measure": "Percentage change in the National Post's operating revenue (5.1)"},
    "gdp": {"title": "Revenue growth vs GDP growth", "inputs": [REVENUE, RATE, "NY.GDP.MKTP.CN"],
            "measure": "Operating revenue growth (5.1) minus nominal GDP growth, both in national currency"},
    "volume": {"title": "National Post volume growth", "inputs": list(VOLUME),
               "measure": "Percentage change in items handled: domestic plus international dispatch, "
                          "letters (9.2, 9.3), parcels (10.4, 10.5) and express (10.1, 10.2)"},
    "productivity": {"title": "Productivity growth", "inputs": list(VOLUME) + [STAFF],
                     "measure": "Percentage change in items per member of staff: the volume above "
                                "divided by total staff (3.1)"},
    "exports": {"title": "Top exporters", "inputs": list(EXPORTS),
                "measure": "Items sent abroad: international dispatch of letters (9.3), parcels (10.5) and express (10.2)"},
    "imports": {"title": "Top importers", "inputs": list(IMPORTS),
                "measure": "Items received from abroad: international receipt of letters (9.4), parcels (10.6) and express (10.3)"},
}


def _complete(series: dict, years: range) -> bool:
    return all(series.get(y) is not None for y in years)


def _components(vals: dict, nums, years: range) -> list[str]:
    """Components reported in every year of the window, so the sum covers the same items each year."""
    return [n for n in nums if _complete(vals.get(n, {}), years)]


def _total(vals: dict, comps: list[str], y: int) -> float:
    return sum(vals[n][y] for n in comps)


def gdp_row(revenue: dict[int, float], rates: dict[int, float] | None, gdp: dict[int, float] | None,
            a: int, b: int, unit_break: float = 10.0) -> list[float] | str | None:
    """[revenue_lcu_a, revenue_lcu_b, gdp_a, gdp_b], all in national currency (current unit).

    Revenue in national currency = 5.1 (SDR) x 1.5 (national currency per SDR, restated in today's
    unit). None when a rate or GDP value is missing; a reason (str) when GDP converted to SDR moves
    by more than `unit_break` times, which means a currency unit change the rates do not account for.
    """
    if not rates or not gdp:
        return None
    ra, rb, ga, gb = rates.get(a), rates.get(b), gdp.get(a), gdp.get(b)
    if not (ra and rb and ga and gb) or ra <= 0 or rb <= 0 or ga <= 0 or gb <= 0:
        return None
    q = (gb / rb) / (ga / ra)
    if q > unit_break or q < 1 / unit_break:
        return f"GDP in SDR changes x{q:.3g} from {a} to {b}: likely an unlisted currency unit change"
    return [revenue[a] * ra, revenue[b] * rb, ga, gb]


def break_note(revenue: dict[int, float], brk: tuple[int, int], row: list[float]) -> str:
    """Short note for a likely reporting break in 5.1, quoting the two reported values. When revenue
    did not fall over the window, the note says the gap comes from GDP growth instead."""
    y0, y1 = brk
    note = (f"Likely UPU reporting break: operating revenue (5.1) reported as SDR {_short(revenue[y0])} in {y0} "
            f"and SDR {_short(revenue[y1])} in {y1}")
    if row[1] >= row[0]:
        note += ". Revenue did not fall over the period: the gap comes from nominal GDP growth"
    return note


def _short(v: float) -> str:
    for d, u in ((1e9, " bn"), (1e6, " m"), (1e3, " k")):
        if abs(v) >= d:
            return f"{v / d:.3g}{u}"
    return f"{v:.3g}"


def country_metrics(vals: dict, year: int, gdp: dict[int, float] | None = None,
                    rates: dict[int, float] | None = None, brk: tuple[int, int] | None = None,
                    unit_break: float = 10.0) -> dict[str, list]:
    """One country's highlight rows for `year`; a metric is absent when the country does not qualify.

    gdp is GDP in current LCU by year and rates the 1.5 rates restated in the same unit.
    Rows are [start, end] or [start, end, components]; gdp is [revenue_lcu_start, revenue_lcu_end,
    gdp_lcu_start, gdp_lcu_end] plus a note when a likely reporting break (brk) falls in the window;
    productivity is
    [volume_start, volume_end, staff_start, staff_end, components] so groups can be re-aggregated.
    """
    win = range(year - SPAN, year + 1)
    a, b = year - SPAN, year
    out: dict[str, list] = {}
    for key, num in (("competition", OPERATORS), ("revenue", REVENUE)):
        s = vals.get(num, {})
        if _complete(s, win):
            out[key] = [s[a], s[b]]
    if "revenue" in out:
        row = gdp_row(vals[REVENUE], rates, gdp, a, b, unit_break)
        if isinstance(row, list):
            if brk and a <= brk[0] and brk[1] <= b:
                row.append(break_note(vals[REVENUE], brk, row))
            out["gdp"] = row
        elif isinstance(row, str):
            out["_gdp_skip"] = row
    vol = _components(vals, VOLUME, win)
    if "9.2" in vol:   # domestic letters are the base of every volume total
        va, vb = _total(vals, vol, a), _total(vals, vol, b)
        if va > 0:
            out["volume"] = [va, vb, vol]
            staff = vals.get(STAFF, {})
            if _complete(staff, win) and staff[a] > 0 and staff[b] > 0:
                out["productivity"] = [va, vb, staff[a], staff[b], vol]
    for key, nums in (("exports", EXPORTS), ("imports", IMPORTS)):
        comps = _components(vals, nums, win)
        if comps and comps[0] == nums[0]:   # letter post must be among them
            out[key] = [_total(vals, comps, a), _total(vals, comps, b), comps]
    return out


def build(values: dict[str, dict], isos: list[str], first: int, last: int,
          gdp: dict[str, dict[int, float]] | None = None, rates: dict[str, dict[int, float]] | None = None,
          breaks: dict[str, tuple[int, int]] | None = None, unit_break: float = 10.0,
          skipped: list[str] | None = None) -> dict[int, dict]:
    """{year: {metric: [[iso, ...row], ...]}} for every year with a full five-year window.

    gdp: GDP in current LCU per country; rates: 1.5 in the same unit per country. Windows left out of
    the GDP comparison for a likely unit change are appended to `skipped`."""
    out: dict[int, dict] = {}
    for y in range(first + SPAN, last + 1):
        per: dict[str, list] = {k: [] for k in DEFINITIONS}
        for iso in isos:
            m = country_metrics(values[iso], y, (gdp or {}).get(iso), (rates or {}).get(iso),
                                (breaks or {}).get(iso), unit_break)
            why = m.pop("_gdp_skip", None)
            if why and skipped is not None:
                skipped.append(f"{iso} {y - SPAN}-{y}: {why}")
            for k, row in m.items():
                per[k].append([iso, *row])
        out[y] = per
    return out
