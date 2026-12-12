"""Checks. Errors stop the build; warnings go in the report for review. Nothing is corrected."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    review: list[str] = field(default_factory=list)   # large jumps: shown as reported, listed for a human look
    info: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {"errors": self.errors, "warnings": self.warnings, "review_jumps": self.review, "info": self.info}


def validate(wb, registry, tidy, flags_missing=()) -> Report:
    rep = Report()
    present = {f.item for f in wb.facts}
    missing = [r["source_indicator_code"] for r in registry if r["source_indicator_code"] not in present]
    if missing:
        rep.errors.append(f"Register codes not in workbook: {missing}")

    total = sum(wb.sheet_rows.values())
    rep.info["regional_rows"] = wb.sheet_rows
    if wb.stacked_rows is not None and wb.stacked_rows != total:
        rep.warnings.append(f"Regional sheets have {total} rows, COUNTRY_FACTS has {wb.stacked_rows}")
    if wb.gdp is None:
        rep.warnings.append("No DIM_GDP_WB sheet: GDP growth is not available")
    else:
        site = {i for i in tidy.values}
        matched = sorted(site & set(wb.gdp["values"]))
        rep.info["gdp_growth"] = {"code": wb.gdp["code"], "countries_matched": len(matched),
                                  "site_countries_without_gdp": sorted(site - set(wb.gdp["values"]))}
    rep.info["dropped_items"] = dict(tidy.dropped_items)
    rep.info["excluded_administrations"] = dict(tidy.excluded_admins)
    if tidy.non_numeric:
        rep.warnings.append(f"{len(tidy.non_numeric)} non-numeric values ignored, e.g. {tidy.non_numeric[:3]}")

    for iso, ind in tidy.values.items():
        # Revenue shares should sum to about 100.
        for y in set(ind.get("6.1", {})) & set(ind.get("6.2", {})) & set(ind.get("6.3", {})) & set(ind.get("6.4", {})):
            s = sum(ind[n][y] for n in ("6.1", "6.2", "6.3", "6.4"))
            if abs(s - 100) > 1:
                rep.warnings.append(f"{iso} {y}: revenue shares 6.1-6.4 sum to {s:.1f}")
        # Delivery coverage should sum to about 100.
        for y in set(ind.get("8.5", {})) & set(ind.get("8.6", {})) & set(ind.get("8.7", {})):
            s = ind["8.5"][y] + ind["8.6"][y] + ind["8.7"][y]
            if abs(s - 100) > 1:
                rep.warnings.append(f"{iso} {y}: delivery coverage 8.5+8.6+8.7 = {s:.1f}")
        # Large jumps, for review only.
        for num, ser in ind.items():
            ys = sorted(ser)
            for a, b in zip(ys, ys[1:]):
                va, vb = ser[a], ser[b]
                if va > 0 and vb > 0 and (vb / va > 3 or va / vb > 3) and max(va, vb) >= 100:
                    rep.review.append(f"{iso} {num}: {a} {va:g} -> {b} {vb:g} (x{max(vb / va, va / vb):.1f})")
    for kind, rows in (("operator", wb.operators), ("regulator", wb.regulators)):
        for iso2, row in rows.items():
            if row.get("numeric_name"):
                rep.warnings.append(f"{iso2}: {kind} name is stored as a number ({row['name']}) in the workbook; shown as is")
    rep.info["missing_operator_or_regulator"] = [f"{iso}: no {kind}" for iso, kind in flags_missing]
    return rep
