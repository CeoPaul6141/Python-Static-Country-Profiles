# Postal Intelligence Portal

Source for [postalsector.com](https://postalsector.com): postal statistics for every UPU country, built from *UPU Postal Statistics 1999–2024, all countries, all data* (11.12.26), with a country definitions workbook (regions, operators, regulators) and World Bank GDP tables.

- `data/`: the three workbooks in `data/raw/` and the indicator register (v20.1)
- `pipeline/`: Python that turns them into static JSON in `dist/data/`
- `site/`: the static front end: templates, CSS, JS, self-hosted fonts and vendored flags and map outlines
- `docs/BRIEF.md`: the full project brief; `docs/reference/`: the agreed mockup

```bash
pip install -r requirements.txt
pytest -q pipeline/tests        # includes pinned Morocco values
python -m pipeline.build        # writes dist/ (data + pages) and dist/build-report.json
python -m http.server -d dist 8000   # preview at http://localhost:8000/countries/morocco/
npm ci && npx playwright test   # front-end smoke tests (needs the build)
```
