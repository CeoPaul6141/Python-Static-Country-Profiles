# CLAUDE.md: Postal Intelligence Portal (postalsector.com)

The Postal Intelligence Portal, a static postal statistics website for GitHub Pages at postalsector.com. A Python pipeline turns one UPU workbook into JSON, and a vanilla JS front end renders it. The full spec is in `docs/BRIEF.md`; read it before starting any milestone.

## Hard rules
- Data sources (Paul, Dec 11) are the three workbooks in `data/raw/`, joined on ISO-3: the UPU workbook (read `COUNTRY_FACTS` and `DIM_INDICATOR` only, never the regional sheets), Country Definitions (DIM_COUNTRY, OPERATOR_FACTS, REGULATOR_FACTS) and WB Statistics (GDP growth NY.GDP.MKTP.KD.ZG, GDP current LCU NY.GDP.MKTP.CN). Never add, cite or mention another data source in code, copy or the UI. Credit "World Bank" wherever GDP figures are shown.
- `data/registry/indicator-registry_v20.1.csv` drives labels, sections, formats and aggregation. Join on `source_indicator_code`. Never use `indicator_number`, which was mangled by export (4.10→4.1 etc.).
- Ranks, maps, peer and aggregate comparisons follow the currency switch, but only SDR or USD (country order is identical in both). With local currency selected, comparisons fall back to SDR. Local currency is for country pages only.
- `data/registry/currency-changeovers_v1.csv` holds the fixed conversion rates (euro adoptions, redenominations) used to put UPU 1.5 in today's currency unit for national-currency comparisons with World Bank GDP. Paul audits it; keep rates out of the code. The build warns when a row does not match the 1.5 data.
- Never interpolate or fill missing values. Keep the workbook's ND and NA status codes.
- Label every derived value in the UI.
- Static output only: no server, no runtime third-party requests (self-host fonts and the map topology).

## Design
- `docs/reference/country-profile-mockup.html` is the agreed country page. Match its layout, colours, type and behaviour. Port CSS and JS from `docs/reference/mockup-template.html`.
- Light and dark themes, responsive down to 360 px, WCAG AA.

## Commands
- `python -m pipeline.build`: build `dist/` from `data/` (fails on validation errors)
- `pytest pipeline/tests`: pipeline tests, including the pinned Morocco values in BRIEF §7
- `python -m http.server -d dist 8000`: preview
- `npx playwright test`: front-end smoke tests

## Conventions
- Python 3.12, type hints, small pure functions. Keep pipeline steps separate: load → normalise → currency → derive → aggregate → validate → write.
- Front end: ES modules, no framework. Charts are hand-written SVG drawn at real pixel size with ResizeObserver.
- Treat workbook text (remarks, names) as text: escape it before inserting it into HTML.
- When the workbook or register is updated, re-run the pipeline and review the warnings. The front end should need no change.
