# Postal Intelligence Portal

Source for [postalsector.com](https://postalsector.com): postal statistics for every UPU country, built from one workbook, *UPU Postal Statistics 1999–2024, all countries, all data* (02.12.26).

- `data/`: the workbook and the indicator register (v20)
- `pipeline/`: Python that turns them into static JSON in `dist/data/`
- `site/`: the static front end (milestone 2)
- `docs/BRIEF.md`: the full project brief; `docs/reference/`: the agreed mockup

```bash
pip install -r requirements.txt
pytest -q pipeline/tests        # includes pinned Morocco values
python -m pipeline.build        # writes dist/ and dist/build-report.json
```
