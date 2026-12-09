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
OPERATORS, REVENUE, STAFF = "2.1", "5.1", "3.1"

DEFINITIONS = {
    "competition": {"title": "Market competition", "inputs": [OPERATORS],
                    "measure": "Change in the number of licensed, authorised or declared operators (2.1)"},
    "revenue": {"title": "Revenue growth", "inputs": [REVENUE],
                "measure": "Percentage change in the National Post's operating revenue (5.1)"},
    "gdp": {"title": "Revenue growth vs GDP growth", "inputs": [REVENUE, "GDP"],
            "measure": "Operating revenue growth (5.1) minus real GDP growth (World Bank, NY.GDP.MKTP.KD.ZG, "
                       "from the workbook's DIM_GDP_WB table, five annual rates compounded)"},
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


def gdp_growth(annual: dict[int, float], year: int) -> float | None:
    """Real GDP growth (%) from Y-5 to Y, compounding the five annual rates Y-4..Y. None on any gap."""
    rates = [annual.get(y) for y in range(year - SPAN + 1, year + 1)]
    if any(g is None for g in rates):
        return None
    f = 1.0
    for g in rates:
        f *= 1 + g / 100
    return (f - 1) * 100


def country_metrics(vals: dict, year: int, gdp: dict[int, float] | None = None) -> dict[str, list]:
    """One country's highlight rows for `year`; a metric is absent when the country does not qualify.

    Rows are [start, end] or [start, end, components]; gdp is [revenue_start, revenue_end, gdp_growth_%];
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
    if "revenue" in out and gdp:
        g = gdp_growth(gdp, year)
        if g is not None:
            out["gdp"] = [*out["revenue"], g]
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
          gdp: dict[str, dict[int, float]] | None = None) -> dict[int, dict]:
    """{year: {metric: [[iso, ...row], ...]}} for every year with a full five-year window."""
    out: dict[int, dict] = {}
    for y in range(first + SPAN, last + 1):
        per: dict[str, list] = {k: [] for k in DEFINITIONS}
        for iso in isos:
            for k, row in country_metrics(values[iso], y, (gdp or {}).get(iso)).items():
                per[k].append([iso, *row])
        out[y] = per
    return out
