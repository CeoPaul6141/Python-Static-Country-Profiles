# CLAUDE.md: Postal Intelligence Portal (postalsector.com)

The Postal Intelligence Portal, a static postal statistics website for GitHub Pages at postalsector.com. A Python pipeline turns one UPU workbook into JSON, and a vanilla JS front end renders it. The full spec is in `docs/BRIEF.md`; read it before starting any milestone.

## Hard rules
- The only data source is `data/raw/UPU_Statistics_1999-2024_all_countries_all_data_09.12.26.xlsx`. Never add, cite or mention another data source in code, copy or the UI. One exception (Paul, Dec 9): the workbook's DIM_GDP_WB sheet holds World Bank GDP growth (NY.GDP.MKTP.KD.ZG); credit "World Bank" wherever those figures are shown (use `attribution` from `data/gdp-growth.json`).
- `data/registry/indicator-registry_v20.1.csv` drives labels, sections, formats and aggregation. Join on `source_indicator_code`. Never use `indicator_number`, which was mangled by export (4.10→4.1 etc.).
- Ranks, maps, peer and aggregate comparisons follow the currency switch, but only SDR or USD (country order is identical in both). With local currency selected, comparisons fall back to SDR. Local currency is for country pages only.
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
