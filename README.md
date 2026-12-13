# Dose Compatibility Guide (`arsytyi/dose-guide`)

Static 4-language (`en`, `uk`, `ru`, `es`) official website, organization contact pages, and supplement/medication compatibility guide for **Dose** (`app.dose.reminder`), hosted on GitHub Pages at `https://getdoseapp.com/`.

## Structure
- `data/interactions.json` — verbatim catalog copied from `arsytyi/Dose` (`assets/interactions.json`).
- `src/style.css`, `src/app.js`, `src/assets/` — Material 3 Expressive tonal styles (Light & Dark), progressive enhancement (theme toggle + directory filter), and optimized visual assets.
- `build.py` — zero-dependency Python 3 generator that builds `docs/` (4 localized landing/directory pages + 1 page per substance × 4 languages, `sitemap.xml`, `robots.txt`, `.nojekyll`).
- `verify.py` — automated audit checking HTML count, internal links/assets, `hreflang`, JSON-LD, `sitemap.xml`, verbatim catalog texts, and forbidden strings.
- `docs/` — generated static site served by GitHub Pages (`main` branch, `/docs` folder).

## Updating when Dose catalog grows (`v0.20–v0.23+`)
1. Copy the updated `assets/interactions.json` into `data/interactions.json`.
2. Rebuild and verify:
   ```bash
   python3 build.py
   python3 verify.py
   ```
3. Commit and push to `main` — GitHub Pages updates automatically.
