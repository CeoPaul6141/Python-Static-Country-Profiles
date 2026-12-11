"""SDR -> local currency and USD, using only rates from the workbook (indicator 1.5)."""
from __future__ import annotations

from math import log
from statistics import median

from . import config


def financial_numbers(registry: list[dict]) -> list[str]:
    return [r["number"] for r in registry if r["unit"].strip() == "SDR"]


def usd_rates(tidy, countries: list[dict]) -> dict[int, dict]:
    """USD per SDR by year: the USA's 1.5; if missing, median 1.5 of other USD administrations."""
    usd_isos = {str(c["iso3"]) for c in countries if c.get("currency") == "USD" and c.get("iso3")}
    years = set()
    for iso in usd_isos:
        years |= set(tidy.values.get(iso, {}).get(config.EXCHANGE_RATE, {}))
    out: dict[int, dict] = {}
    for y in sorted(years):
        us = tidy.values.get(config.USA_ISO3, {}).get(config.EXCHANGE_RATE, {}).get(y)
        if us is not None:
            out[y] = {"rate": us, "basis": "us"}
            continue
        others = [tidy.values[i][config.EXCHANGE_RATE][y] for i in usd_isos
                  if i != config.USA_ISO3 and y in tidy.values.get(i, {}).get(config.EXCHANGE_RATE, {})]
        if others:
            out[y] = {"rate": median(others), "basis": "usd-median", "n": len(others)}
    return out


EUR_MIN_AGREE = 5


def eur_rates(tidy, countries: list[dict]) -> dict[int, dict]:
    """EUR per SDR by year, from the workbook's own 1.5 rates of euro administrations.

    DIM_COUNTRY gives today's currency, so early years mix in pre-euro rates (lira, drachma...).
    A year gets a EUR rate only when at least EUR_MIN_AGREE euro administrations report the same
    rate (within 0.5%) and that group is the largest; the rate is the median of that group.
    """
    eur_isos = {str(c["iso3"]) for c in countries if c.get("currency") == "EUR" and c.get("iso3")}
    by_year: dict[int, list[float]] = {}
    for iso in eur_isos:
        for y, v in tidy.values.get(iso, {}).get(config.EXCHANGE_RATE, {}).items():
            if v and v > 0:
                by_year.setdefault(y, []).append(v)
    out: dict[int, dict] = {}
    for y, vals in sorted(by_year.items()):
        best: list[float] = []
        for v in vals:
            grp = [w for w in vals if abs(w / v - 1) <= 0.005]
            if len(grp) > len(best):
                best = grp
        if len(best) >= EUR_MIN_AGREE:
            out[y] = {"rate": median(best), "basis": "eur-agree", "n": len(best), "of": len(vals)}
    return out


def convert(series: dict[int, float], rates: dict[int, float]) -> dict[int, float]:
    """Same-year conversion only. A year without a rate has no converted value."""
    return {y: v * rates[y] for y, v in series.items() if rates.get(y) is not None}


def currency_series(tidy, iso: str, number: str, usd: dict[int, dict]) -> dict[str, dict[int, float]]:
    sdr = tidy.values.get(iso, {}).get(number, {})
    lcu_rate = tidy.values.get(iso, {}).get(config.EXCHANGE_RATE, {})
    return {
        "sdr": dict(sdr),
        "lcu": convert(sdr, lcu_rate),
        "usd": convert(sdr, {y: d["rate"] for y, d in usd.items()}),
    }


def changeover_year(rates: dict[int, float], factor: float, legal_year: int,
                    search: int = config.CHANGEOVER_SEARCH) -> int | None:
    """First year UPU reports 1.5 in the new unit: the consecutive reported pair near the legal
    year whose rate ratio is closest to the conversion factor (and closer to it than to 1)."""
    ys = sorted(y for y, v in rates.items() if v and v > 0)
    best: tuple[float, int] | None = None
    for a, b in zip(ys, ys[1:]):
        if abs(b - legal_year) > search:
            continue
        q = rates[a] / rates[b]
        d = abs(log(q / factor))
        if d < abs(log(q)) and (best is None or d < best[0]):
            best = (d, b)
    return best[1] if best else None


def current_unit_rates(rates: dict[int, float], changeovers: list[tuple[float, int]]) -> tuple[dict[int, float], list[str]]:
    """1.5 restated in today's currency unit (national currency per SDR), as the World Bank states GDP.

    Rates before each changeover found in the data are divided by its fixed conversion factor.
    Returns the rates and a note per changeover ('switch found in YYYY' or 'not found')."""
    out = dict(rates)
    notes: list[str] = []
    for factor, legal in changeovers:
        y0 = changeover_year(rates, factor, legal)
        if y0 is None:
            notes.append(f"changeover {legal} (x{factor:g}) not found in 1.5")
            continue
        notes.append(f"changeover {legal} (x{factor:g}): 1.5 switches in {y0}")
        out = {y: (v / factor if y < y0 else v) for y, v in out.items()}
    return out, notes
