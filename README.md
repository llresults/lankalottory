# Lottery results site (GitHub Pages)

1. Edit `data/site.json`: set `base_url` to `https://USERNAME.github.io/REPO` (or your custom domain), your site name and contact email.
2. Edit `data/lotteries.json` to list the lotteries you want. Put logos in `assets/logos/<slug>.png` (without a logo, a coloured badge is shown).
3. `data/draws/` already holds the real results of 12 and 13 Dec 2026 as a starting point. New draws are added by `scraper/scrape.py` (NLB: nlb.lk/results, DLB: dlb.lk home page). Check the first run in **Actions → logs** for lines starting with `skipped`.
4. Repo **Settings → Pages → Source: GitHub Actions**.
5. Push to `main`. The workflow builds and deploys, and runs again on its schedule.
6. Add results by hand when needed: `python scraper/scrape.py add govisetha 4521 2026-12-13 A 12 34 56 78`
7. Paste your ad code into `ads.html`. Submit `/sitemap.xml` in Google Search Console.

Preview locally: `python build.py` then `python -m http.server -d dist` (set `base_url` to `http://localhost:8000` first).

Logos: the first workflow run downloads each lottery logo from nlb.lk / dlb.lk into `assets/logos/` and commits it. Jaya Sampatha has no logo on the DLB home page, so add `assets/logos/jaya-sampatha.png` yourself (otherwise a coloured badge is shown). Any file you place there is kept and never overwritten.
