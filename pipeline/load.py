"""Read the workbook and the indicator register. No transformation here."""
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
    stacked_rows: int | None
    sheet_rows: dict[str, int] = field(default_factory=dict)
    short_names: dict[str, str] = field(default_factory=dict)   # DIM_INDICATOR 'Display', keyed by indicator code
    gdp_growth: dict[str, dict[int, float]] = field(default_factory=dict)   # DIM_GDP_WB: ISO3 -> year -> real GDP growth %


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


def _rows(ws):
    it = ws.iter_rows(values_only=True)
    header = next(it)
    return header, it


def load_workbook(path: Path = config.SOURCE_FILE) -> Workbook:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    facts: list[RawFact] = []
    sheet_rows: dict[str, int] = {}
    for name in config.REGIONAL_SHEETS:
        _, rows = _rows(wb[name])
        n = 0
        for r in rows:
            if r is None or len(r) < 5 or r[1] is None or r[3] is None:
                continue
            g, a, y, it, v = r[:5]
            rem, info, ref = (list(r[5:8]) + [None] * 3)[:3]
            facts.append(RawFact(str(g), str(a).strip(), int(y), str(it).strip(), v, rem, info, ref))
            n += 1
        sheet_rows[name] = n

    stacked = wb[config.STACKED_SHEET].max_row - 1 if config.STACKED_SHEET in wb.sheetnames else None

    hdr, rows = _rows(wb["DIM_COUNTRY"])
    keys = ["country", "iso3", "iso2", "development_stage", "stage_code", "region", "income_group",
            "un_status", "price_level_index", "grouping", "upu_member_name", "currency"]
    countries = [dict(zip(keys, r[: len(keys)])) for r in rows if r and r[0]]

    def facts_sheet(name: str) -> dict[str, dict]:
        _, rs = _rows(wb[name])
        out: dict[str, dict] = {}
        for r in rs:
            if r and r[1]:
                name = r[3]
                if isinstance(name, float) and name.is_integer():
                    name = int(name)
                out[str(r[1]).strip()] = {"name": None if name is None else fix_mojibake(str(name).strip()), "type": r[4], "url": r[5],
                                          "numeric_name": isinstance(name, (int, float))}
        return out

    operators = facts_sheet("OPERATOR_FACTS")
    regulators = facts_sheet("REGULATOR_FACTS")
    short_names: dict[str, str] = {}
    if "DIM_INDICATOR" in wb.sheetnames:
        hdr, rs = _rows(wb["DIM_INDICATOR"])
        cols = [str(h).strip() if h else "" for h in hdr]
        if "Indicator Code" in cols and "Display" in cols:
            ci, di = cols.index("Indicator Code"), cols.index("Display")
            for r in rs:
                if r and len(r) > max(ci, di) and r[ci] and r[di]:
                    short_names[str(r[ci]).strip()] = str(r[di]).strip()
    gdp_growth = read_gdp(wb)
    wb.close()
    return Workbook(facts, countries, operators, regulators, stacked, sheet_rows, short_names, gdp_growth)


GDP_SHEET = "DIM_GDP_WB"
GDP_CODE = "NY.GDP.MKTP.KD.ZG"   # World Bank: GDP growth (annual %), as included in the workbook


def read_gdp(wb) -> dict[str, dict[int, float]]:
    """Annual real GDP growth (%) by ISO3 from the workbook's DIM_GDP_WB table, when present.

    Wide layout: Country Name, Country Code, Indicator Name, Indicator Code, then one column per year.
    Empty cells stay missing.
    """
    if GDP_SHEET not in wb.sheetnames:
        return {}
    hdr, rows = _rows(wb[GDP_SHEET])
    cols = [str(h).strip() if h is not None else "" for h in hdr]
    years = {i: int(c) for i, c in enumerate(cols) if c.isdigit()}
    code_i, ind_i = cols.index("Country Code"), cols.index("Indicator Code")
    out: dict[str, dict[int, float]] = {}
    for r in rows:
        if not r or len(r) <= ind_i or not r[code_i] or str(r[ind_i]).strip() != GDP_CODE:
            continue
        s = {y: float(r[i]) for i, y in years.items() if i < len(r) and isinstance(r[i], (int, float))}
        if s:
            out[str(r[code_i]).strip()] = s
    return out
