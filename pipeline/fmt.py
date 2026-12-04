"""Number formatting shared by the static pages. Mirrors site/assets/js/common.js."""
from __future__ import annotations


def comp(x: float) -> str:
    a = abs(x)
    if a >= 1e9:
        return f"{x / 1e9:.2f}bn"
    if a >= 1e6:
        return f"{x / 1e6:.2f}m"
    if a >= 1e5:
        return f"{x / 1e3:.1f}k"
    if float(x).is_integer() or a >= 100:
        return f"{round(x):,}"
    return f"{x:.2f}"


def fmt(ind: dict, x: float | None, label: str = "SDR") -> str:
    if x is None:
        return "—"
    f, unit = ind["display_format"], ind["unit"]
    if unit.startswith("millions"):
        return comp(x * 1e6)
    if f == "compact-amount":
        return (f"{label} " if unit == "SDR" else "") + comp(x)
    if f == "percent-1dp":
        return f"{x:.1f}%"
    if f == "decimal-2dp":
        return f"{round(x):,}" if abs(x) >= 100 else f"{x:.2f}"
    if f == "decimal-3dp":
        return f"{x:.3f}"
    if f == "ordinal-J+n":
        return f"J+{int(x)}"
    return comp(x)
