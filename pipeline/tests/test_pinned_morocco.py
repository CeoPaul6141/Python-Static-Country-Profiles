"""Values pinned from the workbook and the agreed Morocco mockup (BRIEF section 7)."""
import json

import pytest

from pipeline import derive


def test_domestic_letters_2024(mar):
    assert mar["series"]["9.2"]["2024"] == 92191636
    assert mar["series"]["9.2"]["2023"] == 96564351


def test_change_vs_previous(mar):
    s = mar["series"]["9.2"]
    assert round((s["2024"] / s["2023"] - 1) * 100, 1) == -4.5


def test_operating_revenue_currencies(mar):
    rev = mar["series"]["5.1"]
    assert rev["sdr"]["2024"] == pytest.approx(484438496.364)
    assert rev["lcu"]["2024"] == pytest.approx(484438496.364 * 13.2, rel=1e-9)   # MAD 6.39bn
    assert rev["usd"]["2024"] == pytest.approx(484438496.364 * 1.33, rel=1e-9)   # USD 644.30m
    assert round(rev["lcu"]["2024"] / 1e9, 2) == 6.39


def test_usd_rate_fallback_2022(dist):
    meta = json.loads((dist / "data" / "meta.json").read_text())
    assert meta["usd_per_sdr"]["2022"]["basis"] == "usd-median"
    assert meta["usd_per_sdr"]["2022"]["rate"] == 1.33
    assert meta["usd_per_sdr"]["2024"] == {"rate": 1.33, "basis": "us"}


def test_rank_letters_2024(mar):
    assert mar["ranks"]["9.2"]["2024"] == {"rank": 41, "of": 126, "group_rank": 2, "group_of": 14}


def test_revenue_shares_2024(mar):
    shares = [mar["series"][n]["2024"] for n in ("6.1", "6.2", "6.3", "6.4")]
    assert shares == [10.4, 11.4, 74.2, 4]
    assert sum(shares) == pytest.approx(100.0)


def test_net_balance_2024(mar):
    assert mar["derived"]["flows"]["2024"]["all"] == {"ex": 3320881, "im": 2945457, "net": 375424}


def test_status_codes(mar):
    assert mar["status"]["4.9"]["2024"] == "NA"
    assert mar["status"]["4.9"]["2023"] == "ND"


def test_volume_index(mar):
    s = {int(y): v for y, v in mar["series"]["9.2"].items()}
    base, idx = derive.index_series(s, 2015, 2024)
    assert base == 2015 and round(idx[2024], 1) == 47.3


def test_operator_regulator_links(mar):
    assert mar["operator"] == {"name": "Poste Maroc", "url": "https://www.poste.ma"}
    # Workbook dated 05.12.26 lists the ministry as Morocco's postal regulator (was ANRT in 02.12.26).
    assert mar["regulator"] == {"name": "Ministère de l'Industrie et du Commerce", "url": "https://www.mcinet.gov.ma"}


def test_country_file_size(dist):
    assert (dist / "data" / "countries" / "MAR.json").stat().st_size < 150_000
