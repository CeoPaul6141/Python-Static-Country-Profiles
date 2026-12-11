"""Yearly Highlights: a country qualifies only with every input reported in all six years."""
from pipeline import highlights as h

YEARS = range(2019, 2025)


def full(v):
    return {y: v for y in YEARS}


def test_gap_in_any_year_drops_the_country():
    vals = {"5.1": full(100.0)}
    assert h.country_metrics(vals, 2024)["revenue"] == [100.0, 100.0]
    del vals["5.1"][2021]
    assert "revenue" not in h.country_metrics(vals, 2024)


def test_volume_uses_only_products_reported_every_year():
    vals = {"9.2": full(10.0), "10.4": full(5.0), "10.1": {2024: 99.0}, "3.1": full(2.0)}
    m = h.country_metrics(vals, 2024)
    assert m["volume"] == [15.0, 15.0, ["9.2", "10.4"]]
    assert m["productivity"] == [15.0, 15.0, 2.0, 2.0, ["9.2", "10.4"]]


def test_volume_needs_domestic_letters():
    assert "volume" not in h.country_metrics({"10.4": full(5.0)}, 2024)


def test_trade_needs_letter_post_and_keeps_components():
    m = h.country_metrics({"9.3": full(3.0), "10.5": full(1.0), "10.6": full(1.0)}, 2024)
    assert m["exports"] == [4.0, 4.0, ["9.3", "10.5"]]
    assert "imports" not in m


def test_highlights_files_written(dist):
    import json
    idx = json.loads((dist / "data" / "highlights" / "index.json").read_text())
    assert idx["years"][0] == 2004 and idx["years"][-1] == 2024
    d = json.loads((dist / "data" / "highlights" / "2024.json").read_text())
    assert set(d) == set(h.DEFINITIONS)
    assert any(r[0] == "MAR" for r in d["revenue"])


def test_gdp_metric_compares_national_currency_on_both_sides():
    rates = {2019: 2.0, 2024: 3.0}
    gdp = {2019: 1000.0, 2024: 1500.0}
    m = h.country_metrics({"5.1": full(100.0)}, 2024, gdp, rates)
    assert m["gdp"] == [200.0, 300.0, 1000.0, 1500.0]   # revenue LCU = 5.1 x 1.5; GDP as given
    assert "gdp" not in h.country_metrics({"5.1": full(100.0)}, 2024, gdp, None)
    assert "gdp" not in h.country_metrics({"5.1": full(100.0)}, 2024, {2024: 1500.0}, rates)


def test_gdp_metric_needs_revenue_every_year_but_gdp_and_rate_only_at_the_ends():
    vals = {"5.1": full(100.0)}
    del vals["5.1"][2021]
    assert "gdp" not in h.country_metrics(vals, 2024, {2019: 1.0, 2024: 2.0}, {2019: 1.0, 2024: 1.0})


def test_unlisted_unit_change_leaves_the_window_out():
    m = h.country_metrics({"5.1": full(100.0)}, 2024, {2019: 1000.0, 2024: 1100.0}, {2019: 1000.0, 2024: 1.0})
    assert "gdp" not in m and "x" in m["_gdp_skip"]


def test_reporting_break_is_flagged_not_removed():
    rev = full(100.0) | {2024: 1.0}
    m = h.country_metrics({"5.1": rev}, 2024, {2019: 1.0, 2024: 2.0}, {2019: 1.0, 2024: 1.0}, (2023, 2024))
    assert m["gdp"][:4] == [100.0, 1.0, 1.0, 2.0] and "reporting break" in m["gdp"][4]
    assert len(h.country_metrics({"5.1": rev}, 2024, {2019: 1.0, 2024: 2.0}, {2019: 1.0, 2024: 1.0}, (2017, 2018))["gdp"]) == 4


def test_revenue_vs_gdp_2024_panel(dist):
    """Paul's sanity checks (Dec 11): Iran about +33 pp, 13 countries above zero, 77 in the panel."""
    import json
    d = json.loads((dist / "data" / "highlights" / "2024.json").read_text())["gdp"]
    gap = {r[0]: (r[2] / r[1] - r[4] / r[3]) * 100 for r in d}
    assert len(gap) == 77 and sum(v > 0 for v in gap.values()) == 13
    assert round(gap["IRN"]) == 33
    flagged = {r[0] for r in d if len(r) > 5}
    assert flagged == {"UKR", "COM", "NAM", "LSO", "ETH"}
