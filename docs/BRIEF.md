# Postal Intelligence Portal (postalsector.com): project brief for Claude Code

Build the **Postal Intelligence Portal**, a static postal insights website hosted on GitHub Pages at **postalsector.com**. Use the site name in the logo, page titles (`{Page} · Postal Intelligence Portal`), Open Graph `og:site_name` and the footer. The domain appears in small type under the name in the logo. A Python pipeline turns one UPU workbook into pre-aggregated JSON files, and a static front end renders country profiles, a world map and indicator views from those files.

The agreed design is the Morocco country profile mockup in `docs/reference/country-profile-mockup.html`. Open it in a browser before writing any front-end code: it is the visual and behavioural spec for the country page.

---

## 1. Non-negotiable rules

1. **One data source only.** Every figure comes from `UPU Statistics 1999-2024 all countries all data 02.12.26.xlsx`. The site must not cite, link to or mention any other data source. (Map outlines are shapes, not data; see §6.4.)
2. **The indicator register drives the site.** Display names, sections, units, formats, map and rank eligibility, and aggregation rules come from `indicator-registry_v20.1.csv`. Don't hard-code indicator names or sections in the front end.
3. **Comparable currencies for comparisons.** Country pages can display financial values in SDR, local currency or USD. Ranks, maps, peer comparisons and regional or global aggregates follow the visitor's currency switch, but **only SDR or USD**. When local currency is selected, comparisons fall back to SDR, with a note, because local currencies can't be compared across countries. The order of countries is identical in SDR and USD, because one USD rate per year applies to every country. Ranks are computed once.
4. **Derived values are labelled.** Anything computed rather than reported (converted currency amounts, revenue amounts by line, international totals and net balances, aggregates) is marked "derived" in the UI and explained in the About page.
5. **Gaps stay gaps.** Never interpolate, carry forward or estimate a missing value. Show "no data" or "not applicable" exactly as the workbook flags it.
6. **Static only.** No server, no database, no runtime API calls. Everything the browser needs is pre-built JSON plus static assets.

## 2. Inputs

### 2.1 Workbook sheets

| Sheet | Contents | Use |
|---|---|---|
| `COUNTRY_FACTS` (UPU workbook) | Every fact: `Group, Administrations, Years, Items, Value, Remark, Info, Ref.` (about 261,800 rows) | **Canonical facts.** The only facts sheet read (Paul, Dec 11): never read the regional sheets. |
| `DIM_INDICATOR` (UPU workbook) | Indicator code, number, name, display name, scope, type, unit, sort order | Short card titles; cross-check against the register |
| `DIM_COUNTRY` (Country Definitions) | Country, ISO-3, ISO-2, development stage, geographic region, income group, UN status, price level index, grouping, UPU member name, currency | Country metadata and mapping from `Administrations` to ISO codes |
| `OPERATOR_FACTS` (Country Definitions) | Designated operator name, type and website per ISO-2 | Country header ("Designated operator") |
| `REGULATOR_FACTS` (Country Definitions) | Regulator name, type and website per ISO-2 | Country header ("Regulator") |
| `DIM_GDPGRTH_WB(ZG)`, `DIM_GDP_WB(CN)` (WB Statistics) | World Bank GDP growth (annual %) and GDP in current LCU, per ISO-3 | GDP comparisons only; credit "World Bank" wherever shown |

Facts notes:
- `Items` holds the full indicator code, e.g. `9.2 Number of letter-post items, domestic service`. Join on this string, i.e. the register's `source_indicator_code`.
- `Info` holds status codes: `ND` = no data, `NA` = not applicable. Keep them per country, indicator and year.
- `Remark` holds footnotes, e.g. "Not including registered items". Keep them and show them next to the value.
- Years run from 1999 to 2024. Data is annual.
- Some `Items` values are not in the register (e.g. `ERR_CCPFEM[AN]`, `9.9b …`). Drop them, and log how many rows were dropped.
- `[DEPRECATED] - Serbia and Montenegro` has no `DIM_COUNTRY` match. Exclude it, and log it.
- Map each `Administrations` value to `DIM_COUNTRY.Country` first, then to `UPU Member Name`. Fail the build if any other name stays unmatched.
- Territories (e.g. American Samoa) have their own ISO codes. Treat each ISO-3 as its own profile.

### 2.2 Indicator register (v20)

The register has 77 published indicators. Key columns:

| Column | Meaning |
|---|---|
| `source_indicator_code` | Join key to the workbook's `Items`. **Always key on this column.** |
| `indicator_number` | **Unreliable:** spreadsheet export changed 4.10, 8.10, 9.10 and 12.10 into 4.1, 8.1, 9.1 and 12.1. Derive the number from the leading token of `source_indicator_code` instead. |
| `display_name`, `unit`, `display_format`, `sort_order` | UI labels and formatting |
| `source_scope`, `family`, `scope` | Source section (e.g. DELIVERY); designated operator or whole postal market |
| `country_key` = yes | Shown as a KPI tile on the country page |
| `country_section` | Tile group: `volumes`, `network`, `delivery`, `staff`, `revenue`, `whole-market`, `context` |
| `map_eligible`, `rank_eligible` | Whether the indicator can be mapped or ranked |
| `group_aggregation` | `sum`, `latest`, `weighted-average`, `none`: how to aggregate across countries |
| `weight_indicator_number` | Weight for weighted averages (e.g. 1.2 population). Resolve it with the same leading-token rule. |
| `additive_across_countries`, `direction`, `mail_class`, `currency_basis`, `validation_group` | Aggregation, traffic direction, mail class and validation hints |

Section labels and order on the country page: Mail volumes (`volumes`), Network (`network`), Access and delivery (`delivery`), Staff (`staff`), Revenue (`revenue`), Whole postal market (`whole-market`). The `context` indicators (population, area) go in the header strip, not in tiles. Exchange rate (1.5) has `country_key = no` but is also shown in the header strip.

## 3. Architecture

```
postalsector/
├── CLAUDE.md
├── docs/BRIEF.md                    (this file)
├── data/
│   ├── raw/UPU_Statistics_1999-2024_all_countries_all_data_02.12.26.xlsx
│   └── registry/indicator-registry_v20.1.csv
├── pipeline/                        Python package: workbook → JSON + HTML shells
│   ├── load.py   normalise.py   currency.py   derive.py   aggregate.py   validate.py   build.py
│   └── tests/
├── site/                            static front end (source)
│   ├── assets/ (css, js, fonts, map topology)
│   └── templates/ (country.html, index.html, map.html, …)
├── dist/                            build output, deployed to Pages (git-ignored)
└── .github/workflows/deploy.yml
```

- **Pipeline:** Python 3.12, `openpyxl` (read-only mode) or `pandas`, plus `pytest`. One command, `python -m pipeline.build`, reads `data/`, writes `dist/`, and exits non-zero on a validation failure.
- **Front end:** plain HTML, CSS and vanilla JavaScript modules. No framework, no bundler unless one clearly earns its place. Charts are hand-drawn SVG, as in the mockup. Fonts are self-hosted (Source Serif 4 and Inter, both OFL), so the site has no third-party requests.
- **Pages per country:** the pipeline writes one HTML shell per country at `/countries/{slug}/index.html`, with the right `<title>`, meta description and Open Graph tags. The shell loads `/data/countries/{ISO3}.json`. Slug = lower-case ASCII country name, e.g. `morocco`.
- **Deploy:** a GitHub Actions workflow runs the tests, builds `dist/` and deploys with `actions/deploy-pages`. Add `dist/CNAME` containing `postalsector.com`.

## 4. Data pipeline specification

1. **Load** `COUNTRY_FACTS` and `DIM_INDICATOR` from the UPU workbook, the dimension sheets from Country Definitions, the World Bank GDP sheets, the register and the currency changeover registry.
2. **Normalise** to a tidy table `(iso3, indicator_code, year, value, status, remark, ref, upu_group)`. `value` is a float or null. `status` is `reported`, `ND`, `NA` or null.
3. **Currency** (financial indicators are those with `unit == "SDR"`: 5.1–5.4 and 12.10):
   - **Local currency** = SDR value × that country's indicator **1.5** (national currency per SDR) for the **same year**. If 1.5 is missing for that year, the local value is null. Never borrow another year's rate.
   - **USD** = SDR value × the **United States of America's** indicator 1.5 for the same year (1.5 for the USA is US dollars per SDR). If the USA has no rate that year, use the **median 1.5 of the other administrations whose `DIM_COUNTRY.Currency` is USD** (Ecuador, El Salvador, Timor-Leste and others). For 2022 this gives 1.33. Write a `usd_rate_basis` of `us` or `usd-median` for each year.
   - Store the SDR, local and USD series for each financial indicator. The front end switches between them.
4. **Derive**, and mark each derived value `derived: true`:
   - Revenue amount by line of business = operating revenue (5.1) × share (6.1–6.4) ÷ 100, in each currency.
   - International exports = 9.3 + 10.5 + 10.2; imports = 9.4 + 10.6 + 10.3; net = exports − imports. These are computed only when **every** component is reported for that country and year. Compute the same per product (letter post, parcels, express).
5. **Rank** each `rank_eligible` indicator for each year, by value descending, among the countries that reported it. Rank globally and within the UPU group (`Group` column). Store `rank`, `of`, `group_rank` and `group_of`. Financial ranks are computed in SDR. They are identical in USD (one USD rate per year for every country), so they're valid whichever currency is displayed.
6. **Aggregate** by UPU group, by `DIM_COUNTRY` geographic region, by income group and globally, following `group_aggregation`:
   - `sum` uses reporting countries only, and stores the reporting count with the total.
   - `weighted-average` weights by the `weight_indicator_number` indicator for the same year.
   - `latest` and `none` are not aggregated.
   - Label totals "reporting countries only", never as world estimates.
7. **Change**: for every value, store the previous reported year and value. On the page, the change is a % for counts and amounts, percentage points for `%` units, and an absolute difference when the previous value is ≤ 0 or the value crosses zero.
8. **Validate**, failing the build on errors and logging warnings:
   - Every register code exists in the workbook.
   - No unmatched administrations, apart from the deprecated one.
   - Shares 6.1–6.4 sum to 100 ± 1 (warning only, with a list of offenders).
   - `validation_group` checks, e.g. `delivery-coverage` (8.5 + 8.6 + 8.7 ≈ 100) as warnings.
   - Large year-on-year jumps (more than ×3) are logged as warnings for review. Never correct them.
9. **Write** the JSON (§5) as minified UTF-8, plus the HTML shells.

## 5. JSON outputs (in `dist/data/`)

| File | Contents |
|---|---|
| `meta.json` | Source file name and date, year range, build time, country count, observation count, USD rate per year with its basis |
| `indicators.json` | The register subset the UI needs (code, number, display name, unit, format, section, flags, sort order) |
| `countries.json` | The directory: `iso3, iso2, name, slug, region, upu_group, income_group, currency, operator, regulator`, plus a coverage count for the latest year |
| `countries/{ISO3}.json` | One country profile (shape below) |
| `map/{indicator_number}.json` | `{year: {iso3: value}}` for one map-eligible indicator. For financial indicators: `{"sdr": {year: {iso3: v}}, "usd": {year: {iso3: v}}}` |
| `rankings/{indicator_number}.json` | `{year: [[iso3, value, rank], …]}`. Financial rows are `[iso3, sdr, rank, usd]`. |
| `aggregates.json` | Group, region, income and global aggregates per indicator and year, with reporting counts. Financial aggregates are stored in SDR; to show USD, multiply by `meta.usd_per_sdr[year].rate`. |

Shape of `countries/{ISO3}.json`:

```json
{
  "iso3": "MAR", "iso2": "MA", "name": "Morocco", "currency": "MAD",
  "region": "Africa (Northern Africa)", "upu_group": "Developing countries - Arab countries",
  "income_group": "Lower Middle Income", "development_stage": "Emerging Industrial Economy",
  "operator": "Poste Maroc", "regulator": "ANRT",
  "series": {
    "9.2": {"2023": 96564351, "2024": 92191636},
    "5.1": {"sdr": {"2024": 484438496.364}, "lcu": {"2024": 6394588152.0}, "usd": {"2024": 644303200.2}}
  },
  "status":  {"4.9": {"2024": "NA", "2023": "ND"}},
  "remarks": {"9.2": {"2006": "Not including newspapers or addressed advertising items"}},
  "ranks":   {"9.2": {"2024": {"rank": 41, "of": 128, "group_rank": 2, "group_of": 14}}},
  "derived": {"flows": {"2024": {"all": {"ex": 3320881, "im": 2945457}}}, "revenue_lines": {}}
}
```

Keep each country file under about 150 KB. The map files are fetched on demand.

## 6. Front end

### 6.1 Pages, scope for v1

| Page | v1 | Notes |
|---|---|---|
| Country profile `/countries/{slug}/` | Yes | As the mockup (§6.2) |
| Countries directory `/countries/` | Yes | Searchable list grouped by region or UPU group, with key figures and coverage |
| Map `/map/` | Yes | Choropleth for any map-eligible indicator and year, with a ranked table beside it |
| Indicators `/indicators/` | Yes | Register-driven catalogue: definition, unit, coverage by year |
| About the data `/about/` | Yes | Source, method, derived values, currency rules, status codes, caveats |
| Global overview `/` | Basic | Headline aggregates and links. A fuller design comes later. |
| Compare | No (v2) | Placeholder link only. Design to be agreed. |

### 6.2 Country profile (match the mockup)

1. Header: airmail-striped top bar, navy navigation, breadcrumb, "ISO2 · sub-region · UPU group" kicker, **flag + country name** (§6.5), chips (designated operator, regulator, income group, development stage, currency). The operator and regulator chips are **links** to their websites (§6.5).
2. Context strip: population, area, exchange rate (local per SDR), indicators reported in the selected year (n of 77).
3. Sticky control bar: **Year** (2024 back to 2015, defaulting to the latest year with data), **Currency** (SDR · local · USD), **Section** filter.
4. KPI tiles per section: label, year chip (turns amber when the value is older than the selected year), value, unit, change versus the previous reported year with that year shown, and a 2015–2024 sparkline with gaps. Clicking a tile maps that indicator in the Position panel.
5. **Volume trend, indexed (base = 100)**: one line each for Letter post, Parcels and Express. Controls:
   - **Start year slider**, running from the first year in which this country has data for any of the three products up to the selected year minus 1. The end is the selected year.
   - **Scope**: Domestic (9.2, 10.4, 10.1) or All flows (domestic + international dispatch + receipt: 9.2+9.3+9.4, 10.4+10.5+10.6, 10.1+10.2+10.3). All flows is summed only when every component is reported that year.
   - **Scale**: Log (the default, because indexed series can grow by more than 100×) or Linear.
   - Each line is divided by its own value in the start year × 100. If a product has no value in the start year, its base is its first reported year after that, shown as "(base YYYY)" in the legend. Missing years break the line, and isolated points are drawn as dots. Never bridge or fill gaps. A dashed reference line marks 100. The legend shows each line's latest index value, and the tooltip shows the index and the raw volume.
6. Financial results: grouped bars for operating revenue and expenditure, with an operating result line, in the selected currency.
7. Position: rank (#n of N reporting), rank in the UPU group, world choropleth (5 quantile classes, grey for not reported, the country outlined in red), and peer bars for the UPU group. For money, these follow the currency switch: SDR or USD as selected. When local currency is selected, they show SDR, with a note.
8. Revenue by line of business: table of share, pp change and derived amount (selected currency), plus 100% stacked columns for 2015–2024.
9. International flows: product filter (All, Letter post, Parcels, Express), KPIs for exports, imports and net, a diverging chart (exports up, imports down, net line), and a per-product table.
10. All indicators: filterable table of all 77 indicators for the selected year, showing the previous value and year, the change, ND/NA flags and remarks.
11. Footer: source line naming the workbook only.

Support deep links: `/countries/morocco/#y2022` or similar can preselect the year. Remember the currency choice in `localStorage`.

### 6.3 Design system (from the mockup)

- Colours (light): paper `#f6f2ea`, card `#fffdf8`, ink and navy `#14213d`, muted `#5d6577`, rule `#e3dccd`, airmail red `#c8372d`. Section accents: volumes red `#c8372d`, network navy `#1f3c78`, delivery teal `#18808a`, staff purple `#6a4c93`, revenue gold `#b07a12`, whole market slate `#4a5568`. Change colours: up `#1d7a4f`, down `#b8322a`.
- Dark theme: the same palette on navy `#0e1424`, with the values in the mockup's `light-dark()` pairs. Follow `prefers-color-scheme`.
- Type: Source Serif 4 (600/700) for titles and figures; Inter (400/500/600) for text; tabular numbers.
- The airmail stripe and postmark logo are the identity. Keep them. Logo lock-up: the postmark mark, then "Postal Intelligence Portal" in Source Serif 4 700, with "postalsector.com" beneath it in small Inter.
- Responsive: tiles in 2 columns under 600 px, navigation scrolls sideways, panels stack under 900 px. Nothing may widen a 360 px screen.
- Accessibility: WCAG AA contrast, keyboard-focusable tiles and controls, a visible focus ring, `aria-label`s on charts, and a data table available for every chart.
- Green and red show **direction only** for now, not good or bad. A per-indicator polarity may be added to the register later.

### 6.4 Map

- Shapes: Natural Earth 1:110m outlines (public domain), via the `world-atlas@2` `countries-110m.json` TopoJSON. Join on ISO 3166 numeric codes, mapped from ISO-3, and vendor the file into `site/assets/`. Paul has agreed that no attribution line is shown.
- Pre-project the outlines at build time to SVG paths (Natural Earth I projection, Antarctica removed), as `docs/reference/mockup-map.py` does, so no mapping library is needed at runtime.
- Small territories with no polygon are listed in the ranked table even when they don't appear on the map.

### 6.5 Flags and operator and regulator links

- **Flags:** use the open-source `flag-icons` set (MIT licence, SVG, 4:3), pinned to an exact version. Copy the SVG for each ISO-2 into `dist/assets/flags/{iso2}.svg` at build time. Don't hotlink the `DIM_COUNTRY` flag URLs (they point to an external CDN, and the site makes no third-party requests). Show the flag left of the country name, at about 0.82em high, with a 1px rule and a soft shadow, and `alt="Flag of {name}"`. Use it at a smaller size in the directory and in peer lists. If an ISO-2 has no flag file, show no image, and log it in the build summary.
- **Links:** take `website_url` from `OPERATOR_FACTS` and `REGULATOR_FACTS`, joined on ISO-2. Render a chip as `<a href target="_blank" rel="noopener">` with a small external-link icon, but only when the URL starts with `https://`. Otherwise render a plain chip. 159 of 166 operators and 161 of 168 regulators have a URL. Some countries have no row at all: then omit that chip. These are links to the organisations, not data sources: never present them as a source for figures.
- Validation: warn on missing or non-https URLs. Optionally add a manual `python -m pipeline.check_links` that reports dead links. It is never run in CI.

### 6.6 Number formatting (`display_format`)

| Format | Rule | Example |
|---|---|---|
| `compact-integer` | ≥ 1bn → `x.xxbn`, ≥ 1m → `x.xxm`, ≥ 100k → `xxx.xk`, else a full integer with thousands separators | 92.19m · 9,908 |
| `compact-amount` | Currency code + compact | SDR 484.44m · MAD 6.39bn |
| `percent-1dp` | One decimal + `%` | 75.4% |
| `decimal-2dp` | ≥ 100 → integer with separators, else 2 dp | 3,843 · 3.49 |
| `decimal-3dp` | 3 dp | 13.200 |
| `ordinal-J+n` | `J+` + value | J+3 |

Population is stored in millions: multiply by 1,000,000 before formatting.

## 7. Testing and acceptance

Pipeline tests (`pytest`) must pin these Morocco values from the workbook:

| Check | Expected |
|---|---|
| 9.2 domestic letter-post items, 2024 | 92,191,636 |
| 9.2 change 2024 vs 2023 | −4.5% |
| 5.1 operating revenue 2024 | SDR 484,438,496.364 → MAD 6.39bn (rate 13.20) → USD 644.30m (USA rate 1.33) |
| USD rate basis, 2022 | `usd-median`, 1.33 |
| 9.2 rank, 2024 | #41 of 126; #2 of 14 in the UPU Arab countries group |
| Revenue shares 2024 (6.1–6.4) | 10.4 / 11.4 / 74.2 / 4.0, summing to 100.0 |
| International net balance, all products, 2024 | +375,424 |
| Volume index, letter post, domestic, 2015 = 100, value for 2024 | 47.3 (92,191,636 ÷ 195,075,044 × 100) |
| 4.9 status, 2024 | NA |

Also test: unmatched administrations fail the build; missing values are never filled; financial map and ranking files carry SDR and USD, with an identical country order.

Front-end tests: a Playwright smoke test that opens Morocco, switches the year and currency, clicks a tile, and checks that the map updates. It must find no console errors, and nothing may overflow at 360 px. Aim for a Lighthouse score of 90 or more for performance and accessibility on the country page.

**Done for v1** means all pages in §6.1 marked v1 are built for every country, the tests pass, and the site deploys from `main` to postalsector.com over HTTPS.

## 8. Deployment and domain

1. Repository on GitHub. Pages source: GitHub Actions.
2. The workflow (on push to `main`, plus a manual trigger) sets up Python, installs the requirements, runs the tests, runs `python -m pipeline.build`, and uploads `dist/` with `actions/upload-pages-artifact`, then `actions/deploy-pages`.
3. The custom domain `postalsector.com` is set in the repository's Pages settings, and `dist/CNAME` is written by the build.
4. DNS at the registrar (Paul does this): apex `A` records for GitHub Pages and a `www` `CNAME` to `<github-user>.github.io`. Check the current IP addresses in GitHub's Pages documentation when setting this up. Then tick "Enforce HTTPS".
5. The workbook is about 18 MB, which is fine to commit (under GitHub's 100 MB limit).

## 9. Milestones

1. Pipeline: load, normalise, validate, write the per-country JSON, plus tests (§7). Print a summary report.
2. Country profile page matching the mockup, for every country.
3. Directory, map, indicators and about pages.
4. Global overview (basic), deploy workflow, domain.
5. Polish: performance, accessibility, the 360 px check, SEO metadata, sitemap.xml.

## 10. Updating the data

A new UPU release means: replace the file in `data/raw/`, update the source name and date in one config constant, run the pipeline, review the validation warnings, and commit. Nothing in the front end should need to change. If the register changes, the site follows it.

## 11. Open items (not blocking v1)

- Good/bad colouring by indicator polarity (needs a register column).
- Design of the Compare page and the fuller Global overview.

## Reference files (`docs/reference/`)

| File | What it is |
|---|---|
| `country-profile-mockup.html` | **The agreed design** (with flag and linked chips). Self-contained, with real Morocco data. Open it in a browser. |
| `mockup-template.html` | The same page before data was inlined: readable CSS and JS to port |
| `mockup-gen.py`, `mockup-map.py` | The throwaway scripts that built the mockup's data and map paths. Use them for reference only (they have hard-coded paths). |
| `indicator-registry_v20.1.csv` | The register: copy it to `data/registry/` |
| `UPU_Statistics_1999-2024_all_countries_all_data_02.12.26.xlsx` | The workbook: copy it to `data/raw/` |
| `style-reference-*.png` | The style references that inspired the mockup |
