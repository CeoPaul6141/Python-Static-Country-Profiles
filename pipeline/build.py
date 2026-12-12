"""python -m pipeline.build : workbook + register -> dist/data/*.json"""
from __future__ import annotations

import json
import re
import shutil
import sys
import time
import unicodedata
from collections import defaultdict

from . import aggregate as agg
from .aggregate import main_region
from . import config, currency, derive, highlights, mix
from .load import load_changeovers, load_registry, load_workbook
from .normalise import BuildError, normalise
from .site import render
from .validate import validate

YEARS = range(config.FIRST_YEAR, config.LAST_YEAR + 1)


def slugify(name: str) -> str:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def r(x: float) -> float | int:
    """Compact numbers: integers stay integers, others keep 3 decimals."""
    return int(x) if float(x).is_integer() else round(x, 3)


def ykeys(d: dict) -> dict:
    return {str(y): (r(v) if isinstance(v, (int, float)) else v) for y, v in sorted(d.items())}


KEY_FIGURES = ("1.2", "2.1", "9.2", "10.4", "10.1", "4.1", "3.1", "5.1")


def key_figures(vals: dict) -> dict:
    """Latest reported value and year for the directory's key columns (financials in SDR)."""
    out = {}
    for n in KEY_FIGURES:
        s = vals.get(n, {})
        if s:
            y = max(s)
            out[n] = [r(s[y]), y]
    return out


def safe_url(u) -> str | None:
    """Only web links: http(s) URLs pass, anything else (javascript:, mailto:, text) is dropped."""
    return u.strip() if isinstance(u, str) and u.strip().startswith(("https://", "http://")) and " " not in u.strip() else None


def build_model():
    registry = load_registry()
    wb = load_workbook()
    tidy = normalise(wb, registry)
    return registry, wb, tidy


def write(registry, wb, tidy, dist=config.DIST) -> dict:
    data = dist / "data"
    if data.exists():
        shutil.rmtree(data)
    for sub in ("countries", "map", "rankings", "highlights"):
        (data / sub).mkdir(parents=True, exist_ok=True)

    reg = {x["number"]: x for x in registry}
    fin = set(currency.financial_numbers(registry))
    usd = currency.usd_rates(tidy, wb.countries)
    eur = currency.eur_rates(tidy, wb.countries)
    eur_rate = {y: d["rate"] for y, d in eur.items()}
    dim = {str(c["iso3"]): c for c in wb.countries if c.get("iso3")}
    isos = sorted(i for i in tidy.values if i in dim)
    group_of = {i: tidy.group.get(i) for i in isos}

    # Ranks per indicator/year (financial values are SDR by construction).
    ranks = defaultdict(lambda: defaultdict(dict))   # iso -> num -> year -> rank
    rankings, maps = {}, {}
    for num, x in reg.items():
        by_year = defaultdict(dict)
        for iso in isos:
            for y, v in tidy.values[iso].get(num, {}).items():
                by_year[y][iso] = v
        usd_rate = {y: d["rate"] for y, d in usd.items()}
        if x["map_eligible"] == "yes":
            sdr_map = {str(y): {i: r(v) for i, v in sorted(d.items())} for y, d in sorted(by_year.items())}
            if num in fin:
                # Comparisons follow the SDR/USD switch. One USD rate per year for every
                # country, so the order of countries is identical in both currencies.
                maps[num] = {"sdr": sdr_map,
                             "usd": {str(y): {i: r(v * usd_rate[y]) for i, v in sorted(d.items())}
                                     for y, d in sorted(by_year.items()) if y in usd_rate},
                             "eur": {str(y): {i: r(v * eur_rate[y]) for i, v in sorted(d.items())}
                                     for y, d in sorted(by_year.items()) if y in eur_rate}}
            else:
                maps[num] = sdr_map
        if x["rank_eligible"] == "yes":
            out = {}
            for y, d in sorted(by_year.items()):
                rk = agg.ranks(d, group_of)
                for iso, info in rk.items():
                    ranks[iso][num][y] = info
                order = sorted(d, key=lambda i: rk[i]["rank"])
                if num in fin:   # [iso, sdr, rank, usd, eur]
                    out[str(y)] = [[iso, r(d[iso]), rk[iso]["rank"],
                                    r(d[iso] * usd_rate[y]) if y in usd_rate else None,
                                    r(d[iso] * eur_rate[y]) if y in eur_rate else None] for iso in order]
                else:            # [iso, value, rank]
                    out[str(y)] = [[iso, r(d[iso]), rk[iso]["rank"]] for iso in order]
            rankings[num] = out

    # Aggregates by UPU group, region, income group and globally.
    dims = {
        "upu_group": lambda i: group_of.get(i),
        "region": lambda i: dim[i].get("region"),
        "region_main": lambda i: main_region(dim[i].get("region")),
        "income_group": lambda i: dim[i].get("income_group"),
        "global": lambda i: "World (reporting countries)",
    }
    aggregates: dict = {k: defaultdict(dict) for k in dims}
    for num, x in reg.items():
        method = x["group_aggregation"].strip()
        if method not in ("sum", "weighted-average"):
            continue
        wnum = x["weight_indicator_number"].strip()
        wnum = wnum.split(" ", 1)[0] if wnum else ""
        for y in YEARS:
            vals = {i: tidy.values[i][num][y] for i in isos if y in tidy.values[i].get(num, {})}
            if not vals:
                continue
            weights = {i: tidy.values[i].get(wnum, {}).get(y) for i in vals} if wnum else None
            for dname, key in dims.items():
                buckets = defaultdict(dict)
                for i, v in vals.items():
                    if key(i):
                        buckets[key(i)][i] = v
                for b, bv in buckets.items():
                    res = agg.aggregate(method, bv, weights)
                    if res:
                        aggregates[dname][b].setdefault(num, {})[str(y)] = {"value": r(res["value"]), "n": res["n"]}

    money_kpis = {d[0] for d in derive.KPI_DEFS if d[4]}
    # Country files.
    directory, slugs, missing = [], set(), []
    for iso in isos:
        c = dim[iso]
        vals = tidy.values[iso]
        slug = slugify(str(c["country"]))
        if slug in slugs:
            slug = f"{slug}-{iso.lower()}"
        slugs.add(slug)
        iso2 = str(c.get("iso2") or "").strip()
        op, rg = wb.operators.get(iso2), wb.regulators.get(iso2)
        if not op:
            missing.append((iso, "operator row"))
        if not rg:
            missing.append((iso, "regulator row"))
        series = {}
        for num in sorted(vals, key=lambda n: reg[n]["sort_order"]):
            if num in fin:
                series[num] = {k: ykeys(v) for k, v in currency.currency_series(tidy, iso, num, usd).items()}
            else:
                series[num] = ykeys(vals[num])
        rev = currency.currency_series(tidy, iso, derive.REVENUE, usd)
        stat = tidy.status.get(iso, {})
        latest = max((y for n in vals for y in vals[n]), default=None)
        coverage = sum(1 for n in vals if latest in vals[n]) if latest else 0
        profile = {
            "iso3": iso, "iso2": iso2, "name": c["country"], "slug": slug,
            "administration": tidy.admin_name.get(iso), "currency": c.get("currency"),
            "region": c.get("region"), "upu_group": group_of.get(iso),
            "income_group": c.get("income_group"), "development_stage": c.get("development_stage"),
            "operator": {"name": op["name"], "url": safe_url(op["url"])} if op else None,
            "regulator": {"name": rg["name"], "url": safe_url(rg["url"])} if rg else None,
            "latest_year": latest,
            "series": series,
            "status": {n: ykeys(d) for n, d in tidy.status.get(iso, {}).items() if d},
            "remarks": {n: ykeys(d) for n, d in tidy.remarks.get(iso, {}).items() if d},
            "ranks": {n: {str(y): v for y, v in sorted(d.items())} for n, d in ranks[iso].items()},
            "derived": {
                "flows": {str(y): {p: {k: r(v) for k, v in d.items()} for p, d in row.items()}
                          for y, row in derive.flows(vals, YEARS).items()},
                "revenue_lines": {cur: {str(y): {k: r(v) for k, v in d.items()} for y, d in rows.items()}
                                  for cur, rows in derive.revenue_lines(rev, vals).items()},
                "kpis": {k: ({cur: ykeys(d) for cur, d in s.items()} if k in money_kpis else ykeys(s))
                         for k, s in derive.kpis(vals, stat, rev, YEARS).items()},
                "growth": {p: {"vol": ykeys(g["vol"]), "rev": {cur: ykeys(d) for cur, d in g["rev"].items()}}
                           for p, g in derive.growth_pairs(vals, stat, rev, YEARS).items()},
            },
        }
        dump(data / "countries" / f"{iso}.json", profile)
        directory.append({k: profile[k] for k in ("iso3", "iso2", "name", "slug", "region", "upu_group",
                                                   "income_group", "currency", "latest_year")}
                         | {"operator": op["name"] if op else None, "regulator": rg["name"] if rg else None,
                            "coverage": coverage, "key": key_figures(vals),
                            "has_flag": bool(iso2) and (config.ROOT / "site" / "vendor" / "flag-icons" / "4x3" / f"{iso2.lower()}.svg").exists()})

    dump(data / "countries.json", directory)
    coverage_by = {num: {str(y): sum(1 for i in isos if y in tidy.values[i].get(num, {})) for y in YEARS}
                   for num in reg}
    dump(data / "indicators.json", [{k: x[k] for k in (
        "number", "source_indicator_code", "display_name", "source_scope", "family", "scope", "unit",
        "display_format", "sort_order", "country_key", "country_section", "map_eligible", "rank_eligible",
        "group_aggregation", "additive_across_countries", "weight_indicator_number", "direction", "mail_class")}
        | {"short": wb.short_names.get(x["source_indicator_code"]) or x["display_name"],
           "coverage": coverage_by[x["number"]]} for x in registry])
    for num, d in maps.items():
        dump(data / "map" / f"{num}.json", d)
    for num, d in rankings.items():
        dump(data / "rankings" / f"{num}.json", d)
    dump(data / "kpis.json", [{"id": k, "label": lab, "unit": unit, "format": f, "money": m, "formula": fx}
                              for k, lab, unit, f, m, fx in derive.KPI_DEFS])
    dump(data / "aggregates.json", {k: dict(v) for k, v in aggregates.items()})
    # Customer needs page: revenue mix and largest source per country (derived from 6.1-6.4).
    rm = mix.revenue_mix({i: tidy.values[i] for i in isos}, YEARS, lambda i: main_region(dim[i].get("region")))
    rm["countries"] = {y: {i: [r(v) if v is not None else None for v in row[:4]] + [row[4]] for i, row in d.items()}
                       for y, d in rm["countries"].items()}
    rm["groups"] = {g: {y: {"shares": [round(v, 2) for v in m["shares"]], "n": m["n"]} for y, m in d.items()}
                    for g, d in rm["groups"].items()}
    # Keep the workbook's ND / NA codes for countries with no share reported that year.
    rm["status"] = {}
    for y in YEARS:
        st = {i: tidy.status[i]["6.1"][y] for i in isos
              if y in tidy.status.get(i, {}).get("6.1", {}) and i not in rm["countries"].get(str(y), {})}
        if st:
            rm["status"][str(y)] = st
    dump(data / "revenue-mix.json", rm)
    # Revenue vs GDP: both in national currency. 1.5 restated in today's unit, as the World Bank states GDP.
    lcu_rates, changeovers, skipped = {}, {}, []
    registry_rows = load_changeovers()
    for iso in sorted(set(registry_rows) - set(isos)):
        changeovers[iso] = [f"{c.old_currency}->{c.new_currency}: check, {iso} is not a site country" for c in registry_rows[iso]]
    for iso in isos:
        rates = tidy.values[iso].get(config.EXCHANGE_RATE, {})
        lcu_rates[iso], notes = currency.current_unit_rates(rates, registry_rows.get(iso, []))
        if notes:
            changeovers[iso] = notes
    hl = highlights.build(tidy.values, isos, config.FIRST_YEAR, config.LAST_YEAR,
                          (wb.gdp_lcu or {}).get("values"), lcu_rates, config.REPORTING_BREAKS,
                          config.UNIT_BREAK_FACTOR, skipped)
    for y, per in hl.items():
        dump(data / "highlights" / f"{y}.json",
             {k: [[x if isinstance(x, (str, list)) else r(x) for x in row] for row in rows] for k, rows in per.items()})
    dump(data / "highlights" / "index.json", {
        "span": highlights.SPAN, "years": sorted(hl),
        "definitions": highlights.DEFINITIONS, "gdp_available": bool(wb.gdp_lcu),
        "gdp_attribution": GDP_LCU_ATTRIBUTION if wb.gdp_lcu else None,
        "counts": {str(y): {k: len(v) for k, v in per.items()} for y, per in hl.items()}})
    meta = {
        "site": config.SITE_NAME, "domain": config.DOMAIN,
        "source": {"label": config.SOURCE_LABEL, "file": config.SOURCE_FILE.name, "date": config.SOURCE_DATE},
        "years": [config.FIRST_YEAR, config.LAST_YEAR],
        "countries": len(directory),
        "observations": sum(len(s) for i in isos for s in tidy.values[i].values()),
        "usd_per_sdr": {str(y): d for y, d in sorted(usd.items())},
        "eur_per_sdr": {str(y): d for y, d in sorted(eur.items())},
        "built": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    dump(data / "meta.json", meta)
    if wb.gdp:
        dump(data / "gdp-growth.json", gdp_growth(wb.gdp, set(isos)))
    (dist / "CNAME").write_text(config.DOMAIN + "\n")
    return {"meta": meta, "missing": missing, "changeovers": changeovers, "gdp_skipped": skipped}


GDP_LCU_ATTRIBUTION = "World Bank, GDP (current LCU), NY.GDP.MKTP.CN"


def gdp_growth(gdp: dict, isos: set[str]) -> dict:
    """GDP growth (annual %) from the World Bank workbook, for site countries and years only.
    Matched on ISO3; group rows (regions, income groups) have no match and are left out. No filling."""
    years = range(config.FIRST_YEAR, config.LAST_YEAR + 1)
    values = {iso: {str(y): round(v[y], 3) for y in years if y in v}
              for iso, v in sorted(gdp["values"].items()) if iso in isos}
    return {"name": gdp["name"], "code": gdp["code"], "sheet": config.GDP_GROWTH_SHEET, "unit": "%",
            "attribution": "World Bank (annual GDP growth, NY.GDP.MKTP.KD.ZG)",
            "years": [config.FIRST_YEAR, config.LAST_YEAR], "values": {k: v for k, v in values.items() if v}}


def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def main() -> int:
    t0 = time.time()
    try:
        registry, wb, tidy = build_model()
    except BuildError as e:
        print(f"BUILD ERROR: {e}", file=sys.stderr)
        return 1
    config.DIST.mkdir(exist_ok=True)
    result = write(registry, wb, tidy)
    site = render(config.DIST)
    rep = validate(wb, registry, tidy, result["missing"])
    rep.info["pages"] = site["pages"]
    rep.info["missing_flags"] = site["missing_flags"]
    rep.info["meta"] = result["meta"]
    rep.info["currency_changeovers"] = result["changeovers"]
    for iso, notes in result["changeovers"].items():
        rep.warnings += [f"Currency registry {iso}: {n}" for n in notes if ": check," in n]
    rep.info["revenue_vs_gdp_left_out"] = result["gdp_skipped"]
    dump(config.DIST / "build-report.json", rep.as_dict())
    m = result["meta"]
    print(f"{m['countries']} countries, {m['observations']:,} observations, {len(registry)} indicators "
          f"in {time.time() - t0:.0f}s")
    print(f"{rep.info['pages']} country pages; flags missing for: {rep.info['missing_flags'] or 'none'}")
    print(f"Dropped items: {rep.info['dropped_items']}")
    print(f"Excluded administrations: {rep.info['excluded_administrations']}")
    print(f"{len(rep.warnings)} warnings, {len(rep.review)} large year-on-year jumps to review, "
          f"{len(rep.info['missing_operator_or_regulator'])} missing operator/regulator rows, {len(rep.errors)} errors "
          "(details in dist/build-report.json)")
    for e in rep.errors:
        print("ERROR:", e, file=sys.stderr)
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())
