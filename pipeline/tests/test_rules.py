"""Rules from the brief: no gap filling, SDR for ranks, register keyed on the full code."""
import json

import pytest

from pipeline import aggregate, currency, derive
from pipeline.load import RawFact, Workbook, indicator_number, load_changeovers
from pipeline.normalise import BuildError, normalise


def test_indicator_number_from_code_not_mangled_column():
    assert indicator_number("4.10 Number of permanent post offices connected") == "4.10"
    assert indicator_number("12.10 End-of-year assets") == "12.10"


def test_register_numbers_are_unique(model):
    registry, _, _ = model
    nums = [r["number"] for r in registry]
    assert len(nums) == len(set(nums)) == 77
    assert {"4.10", "8.10", "9.10", "12.10"} <= set(nums)


def test_gaps_stay_gaps(mar):
    # Morocco reported no domestic letters for 2008-2014: nothing may appear there.
    s = mar["series"]["9.2"]
    assert not any(str(y) in s for y in range(2008, 2015))


def test_conversion_needs_same_year_rate():
    assert currency.convert({2020: 10.0, 2021: 10.0}, {2020: 2.0}) == {2020: 20.0}


def test_flows_need_every_component():
    vals = {"9.3": {2020: 1}, "9.4": {2020: 1}, "10.5": {2020: 1}, "10.6": {2020: 1}, "10.2": {2020: 1}}
    out = derive.flows(vals, [2020])
    assert "all" not in out[2020] and "express" not in out[2020]


def test_ranks_ties_and_groups():
    rk = aggregate.ranks({"A": 5, "B": 5, "C": 1}, {"A": "g1", "B": "g2", "C": "g1"})
    assert rk["A"]["rank"] == rk["B"]["rank"] == 1 and rk["C"]["rank"] == 3
    assert rk["C"]["group_rank"] == 2 and rk["C"]["group_of"] == 2


def test_financial_rankings_carry_sdr_and_usd(dist, mar):
    ranking = json.loads((dist / "data" / "rankings" / "5.1.json").read_text())
    row = next(x for x in ranking["2024"] if x[0] == "MAR")
    assert row[1] == pytest.approx(mar["series"]["5.1"]["sdr"]["2024"])
    assert row[3] == pytest.approx(mar["series"]["5.1"]["usd"]["2024"], rel=1e-6)
    # Same order in both currencies: one USD rate per year for every country.
    usd = [x[3] for x in ranking["2024"]]
    assert usd == sorted(usd, reverse=True)


def test_financial_map_has_all_comparison_currencies(dist):
    m = json.loads((dist / "data" / "map" / "5.1.json").read_text())
    assert set(m) == {"sdr", "usd", "eur"}
    assert m["eur"]["2024"]["MAR"] == pytest.approx(m["sdr"]["2024"]["MAR"] * 1.23, rel=1e-6)
    assert "2000" not in m["eur"] and "2001" in m["eur"]
    assert m["usd"]["2024"]["MAR"] == pytest.approx(m["sdr"]["2024"]["MAR"] * 1.33, rel=1e-6)
    plain = json.loads((dist / "data" / "map" / "9.2.json").read_text())
    assert plain["2024"]["MAR"] == 92191636


def test_unmatched_administration_fails():
    wb = Workbook([RawFact("G", "Atlantis", 2024, "1.1 Area of territory (km²)", 1, None, None, None)],
                  [{"country": "Morocco", "iso3": "MAR", "upu_member_name": "Morocco"}], {}, {})
    reg = [{"source_indicator_code": "1.1 Area of territory (km²)", "number": "1.1"}]
    with pytest.raises(BuildError):
        normalise(wb, reg)


def test_weighted_average():
    assert aggregate.aggregate("weighted-average", {"A": 10, "B": 20}, {"A": 1, "B": 3}) == {"value": 17.5, "n": 2}
    assert aggregate.aggregate("latest", {"A": 1}) is None


def test_mojibake_names_are_repaired():
    from pipeline.load import fix_mojibake
    assert fix_mojibake("AlgÃ©rie Poste") == "Algérie Poste"
    assert fix_mojibake("Poșta Română") == "Poșta Română"


def test_map_has_no_date_line_streaks():
    import json
    from pipeline import config
    d = json.loads((config.ROOT / "site" / "vendor" / "world-110m-paths.json").read_text())
    for iso, p in d["paths"].items():
        for ring in p.split("M")[1:]:
            xs = [float(s.split(",")[0]) for s in ring.rstrip("Z").split("L")]
            assert all(abs(a - b) < 150 for a, b in zip(xs, xs[1:] + xs[:1])), iso


def test_eur_rate_needs_agreement():
    from types import SimpleNamespace
    from pipeline.currency import eur_rates
    cs = [{"iso3": f"E{i}", "currency": "EUR"} for i in range(7)]
    vals = {f"E{i}": {"1.5": {2000: [1.4, 1.4, 1.4, 1.4, 1.401, 55.1, 18.8][i], 1999: [1.4, 1.4, 1.4, 2600.0, 55.1, 18.8, 9.0][i]}}
            for i in range(7)}
    r = eur_rates(SimpleNamespace(values=vals), cs)
    assert r[2000]["rate"] == 1.4 and r[2000]["n"] == 5 and 1999 not in r


def test_main_region_and_its_aggregates(dist):
    assert aggregate.main_region("Africa (Eastern Africa)") == "Africa"
    assert aggregate.main_region("Europe") == "Europe"
    assert aggregate.main_region(None) is None
    agg = json.loads((dist / "data" / "aggregates.json").read_text())
    subs = [v for k, v in agg["region"].items() if k.startswith("Africa (")]
    y = "2022"
    total = sum(s["5.1"][y]["value"] for s in subs if y in s.get("5.1", {}))
    assert agg["region_main"]["Africa"]["5.1"][y]["value"] == pytest.approx(total, rel=1e-6)


def test_gdp_growth_from_world_bank_workbook(model, dist):
    """The World Bank sheets load by ISO3, keep site countries and years only, and never fill gaps."""
    _, wb, _ = model
    assert wb.gdp and wb.gdp["code"] == "NY.GDP.MKTP.KD.ZG"
    assert wb.gdp_lcu and wb.gdp_lcu["code"] == "NY.GDP.MKTP.CN"
    g = json.loads((dist / "data" / "gdp-growth.json").read_text())
    countries = {c["iso3"] for c in json.loads((dist / "data" / "countries.json").read_text())}
    assert g["sheet"] == "DIM_GDPGRTH_WB(ZG)" and "World Bank" in g["attribution"] and set(g["values"]) <= countries
    assert "AFE" not in g["values"] and "MAR" in g["values"]
    assert all(1999 <= int(y) <= 2024 for v in g["values"].values() for y in v)
    raw = wb.gdp["values"]["MAR"]
    assert g["values"]["MAR"] == {str(y): round(v, 3) for y, v in raw.items() if 1999 <= y <= 2024}


def test_facts_come_from_country_facts_only(model):
    _, wb, _ = model
    assert len(wb.facts) == 261846 and all(f.group and f.group != "None" for f in wb.facts[:1000])


def test_croatia_rates_restated_in_euro():
    hrv = load_changeovers()["HRV"]
    assert hrv[0].old_per_new == 7.5345 and hrv[0].new_currency == "EUR"
    rates = {2021: 9.06, 2022: 9.4, 2023: 1.23, 2024: 1.23}
    out, notes = currency.current_unit_rates(rates, hrv)
    assert out[2022] == pytest.approx(9.4 / 7.5345) and out[2023] == 1.23 and "applied" in notes[0]


def test_currency_registry_matches_the_data(model):
    """Every registry row: the recorded UPU switch year is where the 1.5 data change unit."""
    _, _, tidy = model
    for iso, rows in load_changeovers().items():
        assert iso in tidy.values, iso
        for c in rows:
            assert c.source_note and c.old_currency != c.new_currency
            _, notes = currency.current_unit_rates(tidy.values[iso]["1.5"], [c])
            assert "applied" in notes[0], (iso, notes)


def test_changeover_year_follows_the_data_not_the_law():
    rates = {2011: 0.835, 2012: 0.816, 2013: 1.117, 2014: 1.193}   # Latvia: UPU reports euro from 2013
    assert currency.changeover_year(rates, 0.702804, 2014) == 2013
    assert currency.changeover_year({2019: 1.0, 2020: 1.1}, 1000, 2020) is None


def test_kpi_volume_needs_every_component_or_na():
    vals = {"9.2": {2020: 10}, "9.3": {2020: 2}}
    assert derive.item_total(vals, {}, derive.LETTERS, 2020) == 12
    assert derive.item_total({"9.2": {2020: 10}}, {}, derive.LETTERS, 2020) is None
    assert derive.item_total({"9.2": {2020: 10}}, {"9.3": {2020: "NA"}}, derive.LETTERS, 2020) == 10
    assert derive.item_total({"9.2": {2020: 10}}, {"9.3": {2020: "ND"}}, derive.LETTERS, 2020) is None


def test_growth_needs_both_ends():
    assert derive.growth({2019: 100, 2024: 150}, 2024) == pytest.approx(50)
    assert derive.growth({2018: 100, 2024: 150}, 2024) is None


def test_morocco_kpis(mar):
    k, s = mar["derived"]["kpis"], mar["series"]
    rev = s["5.1"]["sdr"]["2024"]
    assert k["k.rev_po"]["sdr"]["2024"] == pytest.approx(rev / s["4.1"]["2024"], rel=1e-6)
    assert k["k.rev_emp"]["usd"]["2024"] == pytest.approx(s["5.1"]["usd"]["2024"] / s["3.1"]["2024"], rel=1e-6)
    items = sum(s[n]["2024"] for n in ("9.2", "9.3", "10.1", "10.2", "10.4", "10.5"))
    assert k["k.vol_po"]["2024"] == pytest.approx(items / s["4.1"]["2024"], rel=1e-6)
    # No KPI where a component is missing: Morocco has no domestic letters for 2008-2014.
    assert not any(str(y) in k["k.vol_po"] for y in range(2008, 2015))
    g = mar["derived"]["growth"]["letters"]
    assert g["vol"]["2024"] == pytest.approx(((s["9.2"]["2024"] + s["9.3"]["2024"]) /
                                              (s["9.2"]["2019"] + s["9.3"]["2019"]) - 1) * 100, rel=1e-4)
