"""Read the three workbooks and the indicator register. No transformation here.

UPU Statistics: COUNTRY_FACTS (every fact) and DIM_INDICATOR. Country Definitions: DIM_COUNTRY,
OPERATOR_FACTS, REGULATOR_FACTS. World Bank Statistics: GDP growth and GDP in current LCU.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path

import openpyxl

from . import config


@dataclass
class RawFact:
    group: str
    administration: str
    year: int
    item: str
    value: object
    remark: object
    info: object
    ref: object


@dataclass
class Workbook:
    facts: list[RawFact]
    countries: list[dict]
    operators: dict[str, dict]
    regulators: dict[str, dict]
    short_names: dict[str, str] = field(default_factory=dict)   # DIM_INDICATOR 'Display', keyed by indicator code
    gdp: dict | None = None       # GDP growth %: {"name", "code", "values": {iso3: {year: value}}}; None if absent
    gdp_lcu: dict | None = None   # GDP, current LCU, same shape; None if absent


def indicator_number(code: str) -> str:
    """Leading token of a source_indicator_code, e.g. '4.10 Number of ...' -> '4.10'.

    Never use the register's indicator_number column: export turned 4.10 into 4.1.
    """
    return code.split(" ", 1)[0].strip()


def fix_mojibake(s: str) -> str:
    """Some workbook names are UTF-8 read as Windows-1252 ("AlgÃ©rie" for "Algérie").
    Re-decoding restores the workbook's own text; anything that does not round-trip is kept as is."""
    if not any(c in s for c in "ÃÂÄÅÈÉâ"):
        return s
    try:
        return s.encode("cp1252").decode("utf-8")
    except UnicodeError:
        return s


def load_registry(path: Path = config.REGISTRY_FILE) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r["status"].strip() == "published"]
    for r in rows:
        r["number"] = indicator_number(r["source_indicator_code"])
        r["sort_order"] = int(r["sort_order"])
    return rows


@dataclass
class Changeover:
    iso3: str
    old_currency: str
    new_currency: str
    old_per_new: float
    legal_date: str
    upu_switch_year: int | None   # first year UPU reports 1.5 in the new unit; None = find it in the data
    source_note: str


def load_changeovers(path: Path = config.CURRENCY_REGISTRY_FILE) -> dict[str, list[Changeover]]:
    """Currency changeover registry: iso3 -> changeovers, oldest first. Bad rows stop the build."""
    out: dict[str, list[Changeover]] = {}
    if not path.exists():
        return out
    with open(path, encoding="utf-8-sig", newline="") as fh:
        for n, r in enumerate(csv.DictReader(fh), start=2):
            try:
                c = Changeover(r["iso3"].strip(), r["old_currency"].strip(), r["new_currency"].strip(),
                               float(r["old_per_new"]), r["legal_date"].strip(),
                               int(r["upu_switch_year"]) if (r.get("upu_switch_year") or "").strip() else None,
                               (r.get("source_note") or "").strip())
            except (KeyError, ValueError) as e:
                raise ValueError(f"{path.name} line {n}: {e}") from e
            if len(c.iso3) != 3 or c.old_per_new <= 0 or len(c.legal_date) != 10:
                raise ValueError(f"{path.name} line {n}: check iso3, old_per_new and legal_date (YYYY-MM-DD)")
            out.setdefault(c.iso3, []).append(c)
    for cs in out.values():
        cs.sort(key=lambda c: c.legal_date)
    return out


def _rows(ws):
    it = ws.iter_rows(values_only=True)
    header = next(it)
    return header, it


def load_facts(ws) -> list[RawFact]:
    """COUNTRY_FACTS: Group, Administrations, Years, Items, Value, Remark, Info, Ref."""
    _, rows = _rows(ws)
    facts: list[RawFact] = []
    for r in rows:
        if r is None or len(r) < 5 or r[1] is None or r[3] is None:
            continue
        g, a, y, it, v = r[:5]
        rem, info, ref = (list(r[5:8]) + [None] * 3)[:3]
        facts.append(RawFact(str(g), str(a).strip(), int(y), str(it).strip(), v, rem, info, ref))
    return facts


def load_short_names(ws) -> dict[str, str]:
    hdr, rs = _rows(ws)
    cols = [str(h).strip() if h else "" for h in hdr]
    out: dict[str, str] = {}
    if "Indicator Code" in cols and "Display" in cols:
        ci, di = cols.index("Indicator Code"), cols.index("Display")
        for r in rs:
            if r and len(r) > max(ci, di) and r[ci] and r[di]:
                out[str(r[ci]).strip()] = str(r[di]).strip()
    return out


def facts_sheet(ws) -> dict[str, dict]:
    """OPERATOR_FACTS / REGULATOR_FACTS keyed by ISO-2."""
    _, rs = _rows(ws)
    out: dict[str, dict] = {}
    for r in rs:
        if r and r[1]:
            name = r[3]
            if isinstance(name, float) and name.is_integer():
                name = int(name)
            out[str(r[1]).strip()] = {"name": None if name is None else fix_mojibake(str(name).strip()), "type": r[4], "url": r[5],
                                      "numeric_name": isinstance(name, (int, float))}
    return out


def load_workbook(upu: Path = config.UPU_FILE, countries_file: Path = config.COUNTRY_FILE,
                  wb_file: Path = config.WB_FILE) -> Workbook:
    wb = openpyxl.load_workbook(upu, read_only=True, data_only=True)
    facts = load_facts(wb[config.FACTS_SHEET])
    short_names = load_short_names(wb[config.INDICATOR_SHEET]) if config.INDICATOR_SHEET in wb.sheetnames else {}
    wb.close()

    cd = openpyxl.load_workbook(countries_file, read_only=True, data_only=True)
    hdr, rows = _rows(cd["DIM_COUNTRY"])
    keys = ["country", "iso3", "iso2", "development_stage", "stage_code", "region", "income_group",
            "un_status", "price_level_index", "grouping", "upu_member_name", "currency"]
    countries = [dict(zip(keys, r[: len(keys)])) for r in rows if r and r[0]]
    operators = facts_sheet(cd["OPERATOR_FACTS"])
    regulators = facts_sheet(cd["REGULATOR_FACTS"])
    cd.close()

    gdp = gdp_lcu = None
    if wb_file.exists():
        w = openpyxl.load_workbook(wb_file, read_only=True, data_only=True)
        gdp = load_gdp(w[config.GDP_GROWTH_SHEET]) if config.GDP_GROWTH_SHEET in w.sheetnames else None
        gdp_lcu = load_gdp(w[config.GDP_LCU_SHEET]) if config.GDP_LCU_SHEET in w.sheetnames else None
        w.close()
    return Workbook(facts, countries, operators, regulators, short_names, gdp, gdp_lcu)


def load_gdp(ws) -> dict:
    """A World Bank sheet: one row per economy, year columns as text ('1960'...). Blank cells stay missing."""
    hdr, rows = _rows(ws)
    cols = [str(h).strip() if h is not None else "" for h in hdr]
    ci, ni, ii = cols.index("Country Code"), cols.index("Indicator Name"), cols.index("Indicator Code")
    years = {i: int(c) for i, c in enumerate(cols) if c.isdigit()}
    name = code = None
    values: dict[str, dict[int, float]] = {}
    for r in rows:
        if not r or not r[ci]:
            continue
        name, code = name or r[ni], code or r[ii]
        vals = {y: float(r[i]) for i, y in years.items() if i < len(r) and isinstance(r[i], (int, float))}
        values[str(r[ci]).strip()] = vals
    return {"name": str(name or "").strip(), "code": str(code or "").strip(), "values": values}
