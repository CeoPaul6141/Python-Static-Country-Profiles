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


def test_gdp_growth_compounds_five_years_and_needs_every_year():
    g = {2020: 10.0, 2021: 10.0, 2022: 0.0, 2023: 0.0, 2024: 0.0}
    assert round(h.gdp_growth(g, 2024), 6) == 21.0
    del g[2022]
    assert h.gdp_growth(g, 2024) is None


def test_gdp_metric_needs_revenue_and_gdp():
    gdp = {y: 2.0 for y in range(2020, 2025)}
    m = h.country_metrics({"5.1": full(100.0)}, 2024, gdp)
    assert m["gdp"][:2] == [100.0, 100.0] and round(m["gdp"][2], 3) == 10.408
    assert "gdp" not in h.country_metrics({"5.1": full(100.0)}, 2024, None)
