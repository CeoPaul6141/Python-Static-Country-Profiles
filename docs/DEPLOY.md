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

Replace `data/raw/UPU_Statistics_1999-2024_all_countries_all_data_09.12.26.xlsx` (keep the file name, or update
`pipeline/config.py`) and push to `main`. The workflow rebuilds and republishes the site. If validation finds an
error the deploy stops and the live site stays as it was.
