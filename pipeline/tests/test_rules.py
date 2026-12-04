"""Rules from the brief: no gap filling, SDR for ranks, register keyed on the full code."""
import json

import pytest

from pipeline import aggregate, currency, derive
from pipeline.load import RawFact, Workbook, indicator_number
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


def test_financial_rankings_are_sdr(dist, mar):
    ranking = json.loads((dist / "data" / "rankings" / "5.1.json").read_text())
    row = next(x for x in ranking["2024"] if x[0] == "MAR")
    assert row[1] == pytest.approx(mar["series"]["5.1"]["sdr"]["2024"])


def test_unmatched_administration_fails():
    wb = Workbook([RawFact("G", "Atlantis", 2024, "1.1 Area of territory (km²)", 1, None, None, None)],
                  [{"country": "Morocco", "iso3": "MAR", "upu_member_name": "Morocco"}], {}, {}, None)
    reg = [{"source_indicator_code": "1.1 Area of territory (km²)", "number": "1.1"}]
    with pytest.raises(BuildError):
        normalise(wb, reg)


def test_weighted_average():
    assert aggregate.aggregate("weighted-average", {"A": 10, "B": 20}, {"A": 1, "B": 3}) == {"value": 17.5, "n": 2}
    assert aggregate.aggregate("latest", {"A": 1}) is None
