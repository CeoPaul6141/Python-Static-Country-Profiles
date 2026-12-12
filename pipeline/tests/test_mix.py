"""Customer needs page: largest revenue source, from shares as reported (never filled)."""
from pipeline import mix


def test_dominant_needs_all_four_or_a_majority():
    assert mix.dominant([40.0, 30.0, 20.0, 10.0]) == 0
    assert mix.dominant([20.0, 45.0, None, 10.0]) is None   # an unreported line could be larger
    assert mix.dominant([20.0, 55.0, None, None]) == 1      # a majority cannot be beaten
    assert mix.dominant([None, None, None, None]) is None
    assert mix.dominant([40.0, 40.0, 10.0, 10.0]) is None   # exact tie: not known


def test_average_mix_counts_each_country_once():
    m = mix.average_mix([[60.0, 20.0, 10.0, 10.0], [20.0, 60.0, 10.0, 10.0]])
    assert m == {"shares": [40.0, 40.0, 10.0, 10.0], "n": 2}


def test_revenue_mix_keeps_gaps():
    vals = {"AAA": {"6.1": {2020: 70.0, 2021: 55.0}, "6.2": {2020: 30.0}},
            "BBB": {"6.1": {2021: 10.0}, "6.2": {2021: 60.0}, "6.3": {2021: 20.0}, "6.4": {2021: 10.0}}}
    out = mix.revenue_mix(vals, [2020, 2021], lambda i: "Africa")
    assert out["countries"]["2020"] == {"AAA": [70.0, 30.0, None, None, 0]}
    assert out["countries"]["2021"]["AAA"] == [55.0, None, None, None, 0]   # over 50% is a majority
    assert out["countries"]["2021"]["BBB"][4] == 1
    assert "2020" not in out["groups"].get("World", {})          # no complete mix in 2020
    assert out["groups"]["World"]["2021"]["n"] == 1


def test_built_mix_file(model):
    import json
    from pipeline import config
    p = config.DIST / "data" / "revenue-mix.json"
    if not p.exists():
        return
    d = json.loads(p.read_text())
    assert d["lines"] == ["6.1", "6.2", "6.3", "6.4"]
    assert all(len(r) == 5 for y in d["countries"].values() for r in y.values())
