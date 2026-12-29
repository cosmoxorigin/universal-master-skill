# Pro workflows (v2.0 suite)

Use the unified CLI [um.py](../scripts/um.py) (`python3 -B scripts/um.py <command> ...`) to run every local tool from one entrypoint. Run `python3 -B scripts/um.py doctor` first to verify Python, Pillow, headless browser shaping, locales, presets and skill integrity.

## 1. Carousel decks, LinkedIn PDFs & visual safe-zone QA
- Render a multi-slide deck (`slide_01..slide_N`, stitched `contact_sheet.png`, and LinkedIn document `carousel_deck.pdf`):
  ```bash
  python3 -B scripts/um.py deck assets/deck.example.json \
    --brand assets/brand.example.json --pdf --out-dir dist/deck
  ```
- Inspect safe margins, platform UI dead zones (Reels, Stories, YouTube duration corner, Pinterest link bar) and content block bounding boxes visually:
  ```bash
  python3 -B scripts/um.py check --brief dist/deck/slide_01.brief.json \
    --preset instagram-carousel --pixel-contrast \
    --overlay-out dist/deck/slide_01_qa.png dist/deck/slide_01.png
  ```

## 2. Deep SEO, GEO/AEO, sitemap & internal-link audit (`scripts/seo_audit.py`)
```bash
python3 -B scripts/um.py seo \
  --sitemap assets/sitemap.example.xml \
  --pages assets/geo_pages.example.json \
  --as-of 2026-06-30 --stale-days 180 --out dist/seo_out.json
```
- Also supports `--html-dir DIR --base-url https://site.com`.
- Audits sitemap duplicates, stale `<lastmod>`, **`hreflang` reciprocity / self-reference / `x-default`**, **JSON-LD schema syntax & types**, GEO extractability signals (question headings, tables, lists, concise answers, author/date provenance), **orphan pages**, dead internal links, and intent/H1 **cannibalization clusters**.

## 3. Persistent brand-isolated run ledger (`scripts/ledger.py`)
Keep one JSONL ledger per brand — mixing brands raises an isolation error. `_synthetic: true` records are blocked unless `--allow-synthetic` is passed explicitly.
```bash
python3 -B scripts/um.py ledger record --ledger state/acme.jsonl --type growth --input dist/growth.json
python3 -B scripts/um.py ledger history --ledger state/acme.jsonl
python3 -B scripts/um.py ledger alerts --ledger state/acme.jsonl --brand-kit state/acme_brand.json --as-of 2026-06-30
```
Detects consecutive revenue declines, consecutive CPQL rises, lingering `1-fix` asset blockers across runs, and expired or due-soon Brand Kit claims.

## 4. CEO Mode budget reallocator (`scripts/budget.py`)
```bash
python3 -B scripts/um.py budget dist/growth.json --total-budget 10000 --reserve-pct 0.15 --max-share 0.65 --out dist/budget.json
```
- Classifies each channel as `SCALE`, `FIX`, `STOP`, `TEST_ORGANIC`, `MONITOR` or `HOLD_DATA`.
- Strictly blocks scaling when `partial: true`, `unknown_qualification > 0` or `wins < min_wins`.
- Allocates deployable budget across `SCALE` channels via diminishing-returns `sqrt` efficiency weighting capped at `--max-share`, reconciling exact Decimal totals (`scale_allocated + experiment_reserve + unallocated_hold == total_budget`).

## 5. Offline interactive HTML Executive Dashboard (`scripts/report.py`)
```bash
python3 -B scripts/um.py report \
  --growth dist/growth.json --budget dist/budget.json \
  --recycle dist/recycle.json --seo dist/seo_out.json \
  --history dist/history.json --alerts dist/alerts.json \
  --locale en --out dist/executive_report.html
```
Produces a single self-contained, XSS-escaped, offline HTML report with dark/light toggle, print-to-PDF layout, inline SVG channel/assist/history charts, KPI cards, CEO Stop/Fix/Scale badges, and SEO/GEO/A-B tabs (`--locale en|hi|hinglish`).
