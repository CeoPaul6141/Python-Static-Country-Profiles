# Publishing at postalsector.com

The site deploys from `main` with `.github/workflows/deploy.yml`. Every push to `main` runs the tests,
builds `dist/` and publishes it to GitHub Pages. `dist/CNAME` contains `postalsector.com`.

## One-time setup (repository owner)

1. **Settings → Pages → Build and deployment → Source: GitHub Actions.**
2. Optional but recommended: verify the domain under your GitHub profile
   **Settings → Pages → Add a domain** (GitHub gives you a TXT record to add at your DNS provider).
3. **Settings → Pages → Custom domain:** enter `postalsector.com` and save. Do this before changing DNS.
4. At your DNS provider for postalsector.com:

   | Type | Name | Value |
   |------|------|-------|
   | A | @ | 185.199.108.153 |
   | A | @ | 185.199.109.153 |
   | A | @ | 185.199.110.153 |
   | A | @ | 185.199.111.153 |
   | AAAA | @ | 2606:50c0:8000::153 |
   | AAAA | @ | 2606:50c0:8001::153 |
   | AAAA | @ | 2606:50c0:8002::153 |
   | AAAA | @ | 2606:50c0:8003::153 |
   | CNAME | www | ceopaul6141.github.io |

   Remove any other A, AAAA or CNAME records for `@` and `www` (for example a registrar's parking page).
5. Wait for DNS (minutes to 24 hours), then tick **Enforce HTTPS** in Settings → Pages.
6. **Actions → Deploy to GitHub Pages → Run workflow** (or push to `main`) to publish.

Source for the records: GitHub Docs, "Managing a custom domain for your GitHub Pages site".

## Updating the data

Replace a workbook in `data/raw/` (keep the file name, or update `UPU_FILE`, `COUNTRY_FILE` or `WB_FILE` in
`pipeline/config.py`) and push to `main`. Only `COUNTRY_FACTS` and `DIM_INDICATOR` are read from the UPU workbook. Currency conversion rates live in
`data/registry/currency-changeovers_v1.csv`; after an update, check `dist/build-report.json` for "Currency registry" warnings. The workflow rebuilds and republishes the site. If validation finds an
error the deploy stops and the live site stays as it was.
