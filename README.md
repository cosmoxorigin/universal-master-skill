<p align="center">
  <img src="docs/images/hero-banner.png" alt="Universal Master Skill v2.0 Pro Suite — 17-locale self-learning marketing OS" width="100%" />
</p>

<p align="center">
  <strong>Language:</strong> <strong>English</strong> | <a href="README.hi.md">हिंदी</a> | <a href="README.hinglish.md">Hinglish</a>
</p>

<p align="center">
  <a href="https://github.com/cosmoxorigin/universal-master-skill/actions/workflows/ci.yml"><img src="https://github.com/cosmoxorigin/universal-master-skill/actions/workflows/ci.yml/badge.svg" alt="CI Status" /></a>
  <a href="https://github.com/cosmoxorigin/universal-master-skill/releases/latest"><img src="https://img.shields.io/badge/release-v2.0.0-C85A32?style=flat-square" alt="Release v2.0.0" /></a>
  <img src="https://img.shields.io/badge/locales-17%20built--in-132B2B?style=flat-square" alt="17 Built-in Locales" />
  <img src="https://img.shields.io/badge/CLI%20scripts-19%20tools-132B2B?style=flat-square" alt="19 CLI Tools" />
  <img src="https://img.shields.io/badge/tests-36%20passing-2E7D32?style=flat-square" alt="36 Tests Passing" />
  <img src="https://img.shields.io/badge/python-3.11%2B%20stdlib-3776AB?style=flat-square" alt="Python 3.11+ stdlib" />
</p>

**Universal Master Skill v2.0 Pro Suite** — an offline-first, self-learning, **17-locale** marketing, graphics, SEO/GEO, Pinterest intelligence, experimentation, and automation operating system for AI agents.

> **Latest Package:** Download ready-to-import `universal-master.skill` from the [v2.0.0 Release](https://github.com/cosmoxorigin/universal-master-skill/releases/tag/v2.0.0).

---

## Live Outputs Generated Directly by This Skill

### 1. Offline Interactive Executive HTML Dashboard (`scripts/um.py report`)
Self-contained client-ready BI dashboard (inline SVG charts, attributed vs assisted revenue, multi-run history sparkline, CEO Stop/Fix/Scale budget split, SEO/GEO tab, dark/light toggle, print-to-PDF):

<p align="center">
  <img src="docs/images/sample-dashboard.png" alt="Interactive Executive Growth Dashboard rendered by scripts/report.py" width="94%" />
</p>

### 2. Multi-Slide Carousel Deck + LinkedIn PDF & Visual Safe-Zone QA Overlay
Rendered with `scripts/um.py deck --pdf` and verified visually with `scripts/um.py check --overlay-out`:

| 4-Slide Carousel Contact Sheet (`render.py --deck`) | Visual Safe-Zone + Platform UI Overlay (`check.py --overlay-out`) |
| :---: | :---: |
| <img src="docs/images/sample-carousel-sheet.png" alt="4-Slide Carousel Contact Sheet" width="440" /> | <img src="docs/images/sample-overlay-qa.png" alt="Visual Safe-Zone and Block QA Overlay on Hindi Pin" width="320" /> |

### 3. Native Multilingual Graphics (`17 Locales` — Hinglish, Hindi, Urdu RTL, Spanish)

| Hinglish Pinterest Pin (`1000×1500`) | Hindi Devanagari Pin (`1000×1500`) | Urdu RTL Dark Quote (`1080×1080`) | Spanish Comparison (`1200×1200`) |
| :---: | :---: | :---: | :---: |
| <img src="docs/images/sample-pinterest-en.png" alt="Hinglish Pinterest Pin" width="205" /> | <img src="docs/images/sample-pinterest-hi.png" alt="Hindi Devanagari Pin" width="205" /> | <img src="docs/images/sample-quote-ur-rtl.png" alt="Urdu RTL Dark Quote" width="205" /> | <img src="docs/images/sample-comparison-es.png" alt="Spanish LinkedIn Comparison" width="205" /> |

---

## Self-Learning & End-to-End Architecture

```mermaid
flowchart LR
    P1["Pinterest Intel<br/>pin-intel keywords / niches / seasonal"] --> L1["Self-Learning Memory<br/>learner.py (Beta-Binomial + UCB1)"]
    L1 -->|"70% Exploit / 30% Explore"| C1["30-Day Calendar + UTMs<br/>campaign.py"]
    C1 --> P2["Pinterest 8-Col Bulk CSV<br/>pinterest_csv.py"]
    C1 --> R1["Carousel PDFs + SVG/PNG<br/>render.py + resize.py + check.py --overlay-out"]
    C1 --> W1["Make / n8n / Zapier Payloads<br/>export-webhooks (Approved Only)"]

    D1["Raw GSC / CRM CSVs"] --> I1["PII Stripper<br/>ingest.py"]
    I1 --> G1["Analytics Engine<br/>growth.py (ROAS, Assists, Diff)"]
    G1 --> L2["Brand-Isolated Run Ledger<br/>ledger.py (History & Expiry Alerts)"]
    G1 --> B1["CEO Budget Allocator<br/>budget.py (Stop / Fix / Scale)"]
    G1 --> E1["A/B Engine<br/>experiment.py (Fisher + SRM)"]
    G1 -->|"Observed Wins/Losses"| L1
    S1["Sitemap + HTML + JSON-LD"] --> S2["Deep SEO/GEO Auditor<br/>seo_audit.py"]
    G1 & B1 & L2 & S2 & E1 --> RP["Executive HTML Dashboard<br/>report.py (Offline + Print PDF)"]
```

---

## What's New in v2.0 Pro Suite

- **Pinterest Keyword Research & Trending Niche Finder (`um.py pin-intel`)**
  - Expands seed topics with optional `--live` public autocomplete + buyer-intent clustering (`planning_checklist`, `cost_budget`, `comparison`, `diy_howto`, `buying_ready`, `visual_inspiration`) and auto-builds 4–6 Pinterest Boards + Pin title drafts (zero fabricated search volumes).
  - Ranks candidate niches from dated trend observations (separating sustained uptrends from `spike_reversed` traps) and includes a **45–90 day Pinterest seasonal lead-time radar** (`IN` & `GLOBAL`).
- **Self-Learning Idea Memory (`um.py learn`)**
  - Brand-isolated JSONL memory (`Beta-Binomial` posterior win rates + `UCB1` exploration) learns from real observed saves, clicks, leads, wins and revenue across every `hook_pattern`, `template`, `niche`, and `channel`.
  - Automatically promotes winners, detects fatigued angles, retires losers, and generates the next **70% Exploit / 30% Explore** draft batch ready for `pinterest_csv.py`.
- **Unified CLI Command Center (`scripts/um.py`)**
  - One clean entrypoint (`um.py doctor | pin-intel | learn | ingest | audit | budget | ledger | seo | recycle | experiment | plan | webhooks | pin-csv | render | deck | resize | check | report | locales | validate | package`).
- **Multi-Slide Carousel + LinkedIn PDF Exporter & Visual Safe-Zone Overlay**
  - `um.py deck assets/deck.example.json --pdf` outputs individual slides, `contact_sheet.png`, and a multi-page LinkedIn `carousel_deck.pdf`.
  - `um.py check --overlay-out qa.png` draws safe-zone tints, platform UI dead zones (Instagram Reels/Stories, YouTube duration corner, Pinterest link bar), and green/red block bounding boxes.
- **Deep SEO, GEO/AEO & Sitemap Auditor (`um.py seo`)**
  - Audits `sitemap.xml` duplicates, stale `<lastmod>`, **`hreflang` reciprocity / self-reference / `x-default`**, **JSON-LD schema syntax & types**, AI-search extractability signals, **orphan pages**, dead internal links, and cannibalization clusters.
- **Brand-Isolated Run Ledger (`um.py ledger`) & CEO Budget Allocator (`um.py budget`)**
  - Tracks multi-run history, consecutive regressions, lingering `1-fix` blockers, and Brand Kit claim expiries — and computes margin-aware diminishing-returns Stop/Fix/Scale budgets while blocking scaling on partial CRM data.
- **Offline Interactive Executive HTML Dashboard (`um.py report`) & GitHub CI/Auto-Release**
  - `.github/workflows/ci.yml` tests Python 3.11 & 3.12 on Ubuntu + Windows on every push; `.github/workflows/release.yml` builds and publishes `.skill` archives on `v*` tags.

---

## Supported Platforms & 17 Built-In Locales

| Category | Platforms / Surfaces Covered |
|---|---|
| **Organic & Community (12)** | Pinterest, Instagram, Facebook, LinkedIn, YouTube, X (Twitter), Reddit, Quora, Google Business Profile, Medium, TikTok, Product Hunt |
| **Search, AI Search & Paid (6)** | Website Technical SEO, **GEO/AEO** (Google AI Overviews, Perplexity, ChatGPT/Claude Search), Google Keywords, Paid Ads (Google/Meta/TikTok), Email & Lifecycle, Podcast & Video |
| **Automation Bridges** | Pinterest 8-Col Bulk CSV, Google Sheets / Notion / Airtable CSV, Make / n8n / Zapier Approved-Only Webhook JSON (`dry_run: true`) |
| **17 Built-In Locales** | **Indic**: `hi`, `mr`, `bn`, `ta`, `te`, `gu`, `pa` • **RTL**: `ur`, `ar` • **Latin**: `en`, `hinglish`, `es`, `fr`, `de`, `pt` • **CJK**: `ja`, `ko` |

---

## Quick Start (Unified CLI)

```bash
# 0. Health check (Python, Pillow, headless browser, 17 locales, 10 presets, skill validator)
python3 -B scripts/um.py doctor

# 1. Pinterest keyword research (add --live for public autocomplete) & seasonal radar
python3 -B scripts/um.py pin-intel keywords --seed "home renovation quote" --locale hinglish --live --out dist/kw.json
python3 -B scripts/um.py pin-intel seasonal --month 7 --market IN
python3 -B scripts/um.py pin-intel niches assets/niches.example.json --as-of 2026-06-30 --locale hinglish --out dist/niches.json

# 2. Self-learning memory: ingest ideas -> learn from observed outcomes -> suggest 70/30 next batch
python3 -B scripts/um.py learn add-ideas --memory dist/demo.jsonl --brand demo --input dist/niches.json
python3 -B scripts/um.py learn learn --memory dist/demo.jsonl --brand demo --outcomes assets/outcomes.example.json --allow-synthetic
python3 -B scripts/um.py learn suggest --memory dist/demo.jsonl --count 5 --pins-out dist/next_pins.json

# 3. Full analytics -> CEO budget -> interactive offline HTML executive dashboard
python3 -B scripts/um.py audit assets/campaign.advanced.example.json > dist/growth.json
python3 -B scripts/um.py budget dist/growth.json --total-budget 10000 --out dist/budget.json
python3 -B scripts/um.py seo --sitemap assets/sitemap.example.xml --pages assets/geo_pages.example.json --as-of 2026-06-30 --out dist/seo.json
python3 -B scripts/um.py report --growth dist/growth.json --budget dist/budget.json --seo dist/seo.json --out dist/report.html

# 4. Carousel deck + LinkedIn PDF + visual safe-zone overlay QA
python3 -B scripts/um.py deck assets/deck.example.json --brand assets/brand.example.json --pdf --out-dir dist/deck
python3 -B scripts/um.py check --brief dist/deck/slide_01.brief.json --preset instagram-carousel --overlay-out dist/deck/qa.png dist/deck/slide_01.png

# 5. Run all 36 unit tests & build .skill archive
python3 -B -m unittest discover -s tests -v
python3 -B scripts/um.py package dist
```

*(On Windows, use `python` if `python3` is unavailable.)*

---

## Included Toolkit (19 Scripts)

| Script | Role |
|---|---|
| `scripts/um.py` | Unified Command Center CLI & `doctor` health diagnostic |
| `scripts/pinterest_intel.py` | Pinterest keyword expansion (`--live`), buyer-intent board clustering, seasonal radar & trending niche ranker |
| `scripts/learner.py` | Brand-isolated self-learning memory (Beta-Binomial + UCB1, fatigue/retirement detection, 70/30 batch suggester) |
| `scripts/pinterest_csv.py` | Official 8-column Pinterest bulk-upload CSV builder (UTC conversion, NFC, `--bom`, fresh-Pin spacing) |
| `scripts/campaign.py` | 30-day locale-aware calendar, auto-UTM builder, CSV & approved-only Make/n8n/Zapier webhook exporter |
| `scripts/render.py` | Brand-Kit SVG/PNG card & multi-slide carousel deck + LinkedIn PDF renderer (Indic/RTL/CJK) |
| `scripts/resize.py` | Safe multi-platform variant exporter (`contain` / focal `cover`, EXIF, SHA-256 manifest) |
| `scripts/check.py` | Read-only geometry/contrast QA (`--preset`, `--pixel-contrast`, `--overlay-out` visual safe-zone preview) |
| `scripts/ingest.py` | PII-safe CSV/TSV → JSON normalizer |
| `scripts/growth.py` | Campaign audit & analytics engine (ROAS, close rate, assists, margin payback, `--baseline` diffing) |
| `scripts/content_qa.py` | Static HTML SEO, `<html lang>` & multilingual placeholder checker |
| `scripts/seo_audit.py` | Deep `sitemap.xml`, `hreflang` reciprocity, JSON-LD schema, GEO signals, orphan & cannibalization auditor |
| `scripts/ledger.py` | Brand-isolated append-only JSONL run history & expiry/regression alert engine |
| `scripts/budget.py` | CEO Mode margin-aware Stop/Fix/Scale budget reallocator |
| `scripts/recycle.py` | Verified winner-recycling (3 cross-platform remixes) & remediation task queue |
| `scripts/experiment.py` | A/B `sample-size` planner & `evaluate` engine (z-test, Fisher's exact, Newcombe CI, SRM, guardrails) |
| `scripts/report.py` | Offline interactive HTML Executive Dashboard generator (SVG charts, dark/light, print PDF) |
| `scripts/locales.py` | 17-locale registry CLI (`list`, `info`, `detect`) |
| `scripts/validate_skill.py` | Frontmatter, link, AST, JSON/XML/SVG validator & `.skill` packager |

---

## Installation & Safety Guardrails

- **Import `.skill`**: Download `universal-master.skill` from [Releases](https://github.com/cosmoxorigin/universal-master-skill/releases) (root `universal-master/`).
- **From Source**: Clone as `universal-master` into your skills folder and run `python3 -B scripts/um.py doctor`.
- **Guardrails**: Zero fabricated search volumes or metrics; strict single-brand isolation across Brand Kits, Ledgers & Learning Memory; automatic PII stripping; `approval: pending` gate on every generated queue; zero stored credentials.
