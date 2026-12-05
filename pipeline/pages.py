"""Static pages besides the country profiles: home, directory, map, indicators, about."""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

from .fmt import fmt

TEMPLATES = Path(__file__).resolve().parent.parent / "site" / "templates"
e = html.escape


def _page(chrome, meta, path: str, title: str, description: str, content: str, script: str = "",
          root: str | None = None) -> str:
    from .site import fill  # local import to avoid a cycle
    if root is None:
        root = "../" * path.count("/")
    parts = chrome(root, path, meta)
    tag = f'<script type="module" src="{root}assets/js/{script}"></script>' if script else ""
    return fill((TEMPLATES / "page.html").read_text(encoding="utf-8"), parts | {
        "root": root, "path": path, "title": e(title), "description": e(description),
        "content": content.replace("{{root}}", root), "script": tag,
    })


def _write(dist: Path, path: str, text: str) -> None:
    out = dist / path / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")


def render_pages(dist: Path, directory: list[dict], meta: dict, chrome, missing_flags) -> None:
    data = dist / "data"
    inds = json.loads((data / "indicators.json").read_text())
    agg = json.loads((data / "aggregates.json").read_text())
    years = f"{meta['years'][0]}–{meta['years'][1]}"
    _write(dist, "", _page(chrome, meta, "", "Postal Intelligence Portal",
                           f"Postal statistics for {meta['countries']} countries and territories, {years}: "
                           "letter post, parcels, express, networks, staff and finances.",
                           home(directory, meta, inds, agg)))
    _write(dist, "countries/", _page(chrome, meta, "countries/", "Countries · Postal Intelligence Portal",
                                     f"Postal sector profiles for {meta['countries']} countries and territories.",
                                     directory_content(directory, meta), "countries.js"))
    _write(dist, "map/", _page(chrome, meta, "map/", "World map · Postal Intelligence Portal",
                               "Map and ranking of postal indicators across countries, by year.",
                               MAP_CONTENT, "map.js"))
    _write(dist, "indicators/", _page(chrome, meta, "indicators/", "Indicators · Postal Intelligence Portal",
                                      f"The {len(inds)} postal indicators on this site, with units and coverage.",
                                      indicators_content(inds, meta)))
    not_found(dist, meta, chrome)
    seo_files(dist, directory, meta)
    _write(dist, "about/", _page(chrome, meta, "about/", "About the data · Postal Intelligence Portal",
                                 "Where the figures come from and how they are processed.", about_content(meta, inds)))


def not_found(dist: Path, meta: dict, chrome) -> None:
    """GitHub Pages serves 404.html at any missing path, so links must be absolute."""
    content = """<section class="hero"><h1>Page not found</h1>
<p class="sub">There is no page at this address. It may have moved, or the link may be mistyped.</p>
<div class="cta"><a href="{{root}}countries/">Browse countries</a><a class="alt" href="{{root}}">Home</a></div></section>"""
    page = _page(chrome, meta, "404.html", "Page not found · Postal Intelligence Portal",
                 "Page not found.", content, root="/")
    page = page.replace('<link rel="canonical" href="https://postalsector.com/404.html">', '<meta name="robots" content="noindex">')
    (dist / "404.html").write_text(page, encoding="utf-8")


def seo_files(dist: Path, directory: list[dict], meta: dict) -> None:
    base = f"https://{meta.get('domain', 'postalsector.com')}/"
    paths = ["", "countries/", "map/", "indicators/", "about/"] + [f"countries/{c['slug']}/" for c in directory]
    urls = "".join(f"<url><loc>{base}{p}</loc><lastmod>{meta['built'][:10]}</lastmod></url>" for p in paths)
    (dist / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                      f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    (dist / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}sitemap.xml\n")


def directory_content(directory: list[dict], meta: dict) -> str:
    static = "".join(f'<li><a href="{{{{root}}}}countries/{e(c["slug"])}/">{e(c["name"])}</a></li>'
                     for c in sorted(directory, key=lambda c: c["name"]))
    return f"""<section class="hero"><h1>Countries</h1><p class="sub" id="count">{meta['countries']} countries and territories</p></section>
<div class="toolbar"><input id="q" type="search" placeholder="Search a country or operator" aria-label="Search a country or operator">
<div class="seg" id="grp"></div><div class="seg" id="cur"></div></div>
<div class="tablewrap" id="list"><noscript><ul class="dir">{static}</ul></noscript></div>"""


MAP_CONTENT = """<section class="hero"><h1>World map</h1><p class="sub">Choose an indicator and a year. Click a country to open its profile.</p></section>
<div class="toolbar">
  <label class="seg"><span class="sr">Indicator</span><select id="ind" aria-label="Indicator"></select></label>
  <label class="seg"><select id="yr" aria-label="Year"></select></label>
  <div class="seg" id="cur"></div>
</div>
<div class="maplayout">
  <section class="panel"><h2 id="mtitle">Loading…</h2><p class="sub" id="msub"></p>
    <svg class="bigmap" id="map" role="img"></svg><div class="legend" id="legend"></div>
    <p class="note">Each class holds about a fifth of the reporting countries. Grey: not reported that year. Nothing is estimated.</p></section>
  <section class="panel"><h2>Ranking</h2>
    <select id="grp" aria-label="Filter the ranking by UPU group" style="font:inherit;font-size:16px;padding:8px 12px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--ink);min-height:44px;width:100%;margin:6px 0 10px"></select>
    <div class="ranked"><table id="rank"></table></div><p class="note" id="rnote"></p></section>
</div>
<div class="tip" id="tip" role="tooltip"></div>"""


def _cov_bars(cov: dict, total: int) -> str:
    ys = sorted(cov, key=int)
    bars = "".join(f'<i style="height:{max(1, round(cov[y] / total * 22))}px" title="{y}: {cov[y]}"></i>' for y in ys)
    return f'<span class="cov" aria-hidden="true">{bars}</span>'


def indicators_content(inds: list[dict], meta: dict) -> str:
    total, last = meta["countries"], str(meta["years"][1])
    rows, scope = [], None
    for i in sorted(inds, key=lambda i: i["sort_order"]):
        if i["source_scope"] != scope:
            scope = i["source_scope"]
            rows.append(f'<tr class="gh"><th colspan="5">{e(scope.capitalize())}</th></tr>')
        link = (f' <a href="{{{{root}}}}map/#i={e(i["number"])}">map</a>' if i["map_eligible"] == "yes" else "")
        tags = ", ".join(t for t, ok in (("key indicator", i["country_key"] == "yes"), ("ranked", i["rank_eligible"] == "yes")) if ok)
        rows.append(f'<tr><td>{e(i["number"])}</td><td>{e(i["display_name"])}<span class="flag">{e(i["scope"])}'
                    f'{" · " + tags if tags else ""}{link}</span></td><td>{e(i["unit"])}</td>'
                    f'<td class="n">{i["coverage"].get(last, 0)}</td><td class="hide-s">{_cov_bars(i["coverage"], total)}</td></tr>')
    return f"""<section class="hero"><h1>Indicators</h1>
<p class="sub">The {len(inds)} indicators on this site, as named in the UPU Postal Statistics workbook. Coverage shows how many of the {total} countries and territories reported each indicator in {last}, and the bars show {meta['years'][0]}–{last}.</p></section>
<div class="tablewrap"><table class="dirt inds"><thead><tr><th>No.</th><th>Indicator</th><th>Unit</th><th class="n">Reporting {last}</th><th class="hide-s">Coverage {meta['years'][0]}–{last}</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>"""


def about_content(meta: dict, inds: list[dict]) -> str:
    src = meta["source"]
    usd = meta["usd_per_sdr"]
    fallback = ", ".join(f"{y} ({d['rate']:g})" for y, d in sorted(usd.items()) if d["basis"] != "us") or "none"
    return f"""<section class="hero prose"><h1>About the data</h1>
<p class="sub">Every figure on this site comes from one workbook: <b>{e(src['label'])}</b>, dated {e(src['date'])}. Nothing is added from elsewhere.</p></section>
<div class="prose">
<h2>What is covered</h2>
<ul><li>{meta['countries']} countries and territories, {meta['years'][0]}–{meta['years'][1]}, {meta['observations']:,} reported values.</li>
<li>{len(inds)} indicators, listed on the <a href="{{{{root}}}}indicators/">indicators page</a>. Most describe the designated operator; the "Whole postal market" indicators cover all licensed operators.</li></ul>
<h2>Gaps and status codes</h2>
<p>A missing year stays missing. Nothing is estimated, interpolated or carried forward. Where the workbook marks a value as <i>no data</i> (ND) or <i>not applicable</i> (NA), the site shows that label. Notes attached to a value in the workbook are shown beside it.</p>
<h2>Change and trends</h2>
<p>Change compares a value with the previous year that has a value, which may be more than one year earlier: the page always says which year. Percentages change in percentage points. The volume trend chart shows the percentage change from each series' own value in the start year (2015 by default): a decline is negative and growth is positive. Green and red show the direction of change only, not whether it is good or bad.</p>
<h2>Currencies</h2>
<p>Financial values are reported in SDR (Special Drawing Rights). On country pages they can also be shown in local currency or US dollars:</p>
<ul><li><b>Local currency</b> = SDR × the country's exchange rate for the same year (indicator 1.5, national currency per SDR). With no rate that year, no local value is shown.</li>
<li><b>US dollars</b> = SDR × the United States' indicator 1.5 for the same year (US dollars per SDR). Where the United States reported no rate, the median rate of the other US-dollar administrations is used: {e(fallback)}.</li></ul>
<p>Ranks, maps and comparisons use SDR or US dollars, never local currencies. Because one US dollar rate applies to every country in a given year, the order of countries is the same in SDR and US dollars.</p>
<h2>Derived values</h2>
<p>Some values are calculated from reported ones and are labelled as derived: converted currency amounts; revenue by line of business (operating revenue × reported share); international exports, imports and net balance (only where every component is reported); and totals for groups of countries.</p>
<h2>Ranks and totals</h2>
<p>Ranks count only the countries that reported an indicator that year, largest first. Totals for regions, UPU groups and the world add up reporting countries only and say how many reported. They are not estimates for countries that did not report.</p>
<h2>Groups</h2>
<p>UPU groups come from the workbook's regional sheets. Regions, income groups and development stages come from its country table.</p>
<h2>Maps and flags</h2>
<p>Country outlines and flags are illustrations, not data. Small territories without an outline still appear in rankings.</p>
</div>"""


HOME_TILES = (("9.2", "Domestic letter-post items"), ("10.4", "Domestic parcels"), ("10.1", "Domestic express items"),
              ("4.1", "Permanent post offices"), ("3.1", "Postal staff"), ("5.1", "Operating revenue"))


def home(directory: list[dict], meta: dict, inds: list[dict], agg: dict) -> str:
    ind = {i["number"]: i for i in inds}
    world = agg["global"].get("World (reporting countries)", {})
    last = str(meta["years"][1])
    tiles = []
    for n, label in HOME_TILES:
        d = world.get(n, {}).get(last)
        if not d:
            continue
        val, note = d["value"], ""
        if ind[n]["unit"] == "SDR":
            # Paul asked for USD on the home page: SDR x the workbook's USD rate for that year (derived).
            val, note = val * meta["usd_per_sdr"][last]["rate"], " · converted from SDR (derived)"
        tiles.append(f'<div class="htile"><span>{e(label)}, {last}</span><strong>{e(fmt(ind[n], val, "USD"))}</strong>'
                     f'<span>Total of {d["n"]} reporting countries{note}</span></div>')
    return f"""<section class="hero"><h1>Postal Intelligence Portal</h1>
<p class="sub">Postal statistics for {meta['countries']} countries and territories, {meta['years'][0]}–{meta['years'][1]}: letter post, parcels, express, post office networks, staff and finances. Every figure comes from the UPU Postal Statistics workbook.</p>
<div class="cta"><a href="{{{{root}}}}countries/">Browse countries</a><a class="alt" href="{{{{root}}}}map/">Open the world map</a><a class="alt" href="{{{{root}}}}countries/morocco/">Example: Morocco</a></div></section>
<h2 style="margin-top:28px">World totals, {last}</h2>
<p class="sub">Sums of the countries that reported each indicator in {last}. They are not estimates for the whole world.</p>
<div class="hgrid">{''.join(tiles)}</div>"""
