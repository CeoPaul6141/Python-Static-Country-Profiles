"""Render the static site into dist/: assets, flags, map outlines and one HTML shell per country."""
from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path

from . import config, pages

SITE = config.ROOT / "site"
TEMPLATES = SITE / "templates"
VENDOR = SITE / "vendor"

# (label, path). Pages not built yet are shown in the navigation as disabled.
NAV = [("Global", ""), ("Countries", "countries/"), ("Map", "map/"), ("Highlights", "highlights/"),
       ("Customer needs", "customer-needs/"), ("Compare", "compare/"), ("Indicators", "indicators/"), ("About the data", "about/")]
BUILT = {"", "countries/", "map/", "highlights/", "customer-needs/", "indicators/", "about/"}


def _tpl(name: str) -> str:
    return (TEMPLATES / name).read_text(encoding="utf-8")


def fill(template: str, values: dict[str, str]) -> str:
    """Replace {{key}} placeholders. Values must already be HTML-safe."""
    out = re.sub(r"\{\{(\w+)\}\}", lambda m: values[m.group(1)] if m.group(1) in values else m.group(0), template)
    left = re.findall(r"\{\{\w+\}\}", out)
    if left:
        raise ValueError(f"Unfilled placeholders: {sorted(set(left))}")
    return out


def nav(root: str, active: str) -> str:
    items = []
    for label, path in NAV:
        if path in BUILT:
            cur = ' class="on" aria-current="page"' if path == active else ""
            items.append(f'<a href="{root}{path}"{cur}>{label}</a>')
        else:
            items.append(f'<a aria-disabled="true" title="Coming soon">{label}</a>')
    return "".join(items)


def chrome(root: str, active: str, meta: dict) -> dict[str, str]:
    years = f"{meta['years'][0]}–{meta['years'][1]}"
    common = {"root": root, "years": years}
    return {
        "header": fill(_tpl("_header.html"), common | {"nav": nav(root, active)}),
        "footer": fill(_tpl("_footer.html"), {
            "source": html.escape(meta["source"]["label"]),
            "source_date": html.escape(meta["source"]["date"]),
            "built": meta["built"][:10],
        }),
    }


def kicker(c: dict) -> str:
    region = c.get("region") or ""
    m = re.search(r"\((.*)\)$", region)
    group = (c.get("upu_group") or "").replace("Developing countries - ", "")
    parts = [c.get("iso2") or "", m.group(1) if m else region, f"UPU group: {group}" if group else ""]
    return " · ".join(html.escape(p) for p in parts if p)


def copy_assets(dist: Path, iso2s: set[str]) -> list[str]:
    shutil.copytree(SITE / "assets", dist / "assets", dirs_exist_ok=True)
    flags = dist / "assets" / "flags"
    flags.mkdir(parents=True, exist_ok=True)
    missing = []
    for iso2 in sorted(iso2s):
        src = VENDOR / "flag-icons" / "4x3" / f"{iso2.lower()}.svg"
        if src.exists():
            shutil.copy(src, flags / src.name)
        else:
            missing.append(iso2)
    shutil.copy(VENDOR / "world-110m-paths.json", dist / "data" / "map-paths.json")
    return missing


def render(dist: Path = config.DIST) -> dict:
    data = dist / "data"
    meta = json.loads((data / "meta.json").read_text())
    directory = json.loads((data / "countries.json").read_text())
    missing_flags = copy_assets(dist, {c["iso2"] for c in directory if c.get("iso2")})

    shell = _tpl("country.html")
    root = "../../"
    parts = chrome(root, "countries/", meta)
    for c in directory:
        name = html.escape(c["name"])
        page = fill(shell, parts | {
            "root": root, "iso3": html.escape(c["iso3"]), "slug": html.escape(c["slug"]), "name": name,
            "kicker": kicker(c),
            "flagimg": "" if (c.get("iso2") or "") in missing_flags or not c.get("iso2") else
                f'<img id="flag" src="{root}assets/flags/{html.escape(c["iso2"].lower())}.svg" alt="Flag of {name}" width="64" height="48">',
            "description": html.escape(
                f"{c['name']}: postal statistics {meta['years'][0]}–{meta['years'][1]}. Letter post, parcels, "
                "express, network, staff and finances, with trends, ranks and peer comparisons."),
        })
        out = dist / "countries" / c["slug"] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page, encoding="utf-8")

    pages.render_pages(dist, directory, meta, chrome, missing_flags)
    (dist / ".nojekyll").write_text("")
    return {"pages": len(directory), "missing_flags": missing_flags}
