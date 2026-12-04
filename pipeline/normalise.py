"""Tidy the raw facts: map administrations to ISO-3, keep register indicators only."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field

from . import config
from .load import Workbook


class BuildError(Exception):
    pass


@dataclass
class Tidy:
    # values[iso3][number][year] = float
    values: dict = field(default_factory=lambda: defaultdict(lambda: defaultdict(dict)))
    status: dict = field(default_factory=lambda: defaultdict(lambda: defaultdict(dict)))
    remarks: dict = field(default_factory=lambda: defaultdict(lambda: defaultdict(dict)))
    group: dict = field(default_factory=dict)          # iso3 -> UPU group
    admin_name: dict = field(default_factory=dict)     # iso3 -> administration name
    dropped_items: Counter = field(default_factory=Counter)
    excluded_admins: Counter = field(default_factory=Counter)
    non_numeric: list = field(default_factory=list)


def admin_index(countries: list[dict]) -> dict[str, dict]:
    """Administration name -> DIM_COUNTRY row. Country column wins over UPU member name."""
    idx: dict[str, dict] = {}
    for c in countries:
        n = c.get("upu_member_name")
        if n and str(n).strip() not in idx:
            idx[str(n).strip()] = c
    for c in countries:
        idx[str(c["country"]).strip()] = c
    return idx


def normalise(wb: Workbook, registry: list[dict]) -> Tidy:
    codes = {r["source_indicator_code"]: r["number"] for r in registry}
    idx = admin_index(wb.countries)
    t = Tidy()
    unmatched: set[str] = set()
    for f in wb.facts:
        if f.administration in config.EXCLUDED_ADMINISTRATIONS:
            t.excluded_admins[f.administration] += 1
            continue
        row = idx.get(f.administration)
        if row is None or not row.get("iso3"):
            unmatched.add(f.administration)
            continue
        iso = str(row["iso3"]).strip()
        if iso in t.admin_name and t.admin_name[iso] != f.administration:
            raise BuildError(f"Two administrations map to {iso}: {t.admin_name[iso]!r} and {f.administration!r}")
        t.admin_name[iso] = f.administration
        t.group.setdefault(iso, f.group)
        num = codes.get(f.item)
        if num is None:
            t.dropped_items[f.item] += 1
            continue
        if f.value is not None:
            if isinstance(f.value, bool) or not isinstance(f.value, (int, float)):
                t.non_numeric.append((iso, num, f.year, f.value))
            else:
                t.values[iso][num][f.year] = float(f.value)
        if f.info and str(f.info).strip() in ("ND", "NA"):
            t.status[iso][num][f.year] = str(f.info).strip()
        if f.remark:
            t.remarks[iso][num][f.year] = str(f.remark).strip()
    if unmatched:
        raise BuildError(f"Unmatched administrations: {sorted(unmatched)}")
    return t
