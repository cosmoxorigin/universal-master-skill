<p align="center">
  <img src="docs/images/hero-banner.png" alt="Universal Master Skill v2.0 Pro Suite — 17 locales self-learning marketing OS" width="100%" />
</p>

<p align="center">
  <strong>Language:</strong> <a href="README.md">English</a> | <a href="README.hi.md">हिंदी</a> | <strong>Hinglish</strong>
</p>

<p align="center">
  <a href="https://github.com/cosmoxorigin/universal-master-skill/actions/workflows/ci.yml"><img src="https://github.com/cosmoxorigin/universal-master-skill/actions/workflows/ci.yml/badge.svg" alt="CI Status" /></a>
  <a href="https://github.com/cosmoxorigin/universal-master-skill/releases/latest"><img src="https://img.shields.io/badge/release-v2.0.0-C85A32?style=flat-square" alt="Release v2.0.0" /></a>
  <img src="https://img.shields.io/badge/locales-17%20built--in-132B2B?style=flat-square" alt="17 Built-in Locales" />
  <img src="https://img.shields.io/badge/scripts-19%20CLI%20tools-132B2B?style=flat-square" alt="19 CLI Tools" />
  <img src="https://img.shields.io/badge/tests-36%20passing-2E7D32?style=flat-square" alt="36 Tests Passing" />
</p>

**Universal Master Skill v2.0 Pro Suite** — AI agents ke liye **17 built-in languages**, **Pinterest keyword & trending niche finder**, **self-learning UCB1 memory**, **offline HTML Executive Dashboard**, **Carousel + LinkedIn PDF renderer**, **SEO/GEO sitemap auditor**, aur **CEO Budget Reallocator** ka poora local-first toolkit.

> **Latest Package:** [v2.0.0 Release](https://github.com/cosmoxorigin/universal-master-skill/releases/tag/v2.0.0) se `universal-master.skill` download karo.

---

## Is Skill Ke Real Rendered Outputs

<p align="center">
  <img src="docs/images/sample-dashboard.png" alt="Executive Growth HTML Dashboard" width="94%" />
</p>

| 4-Slide Carousel Contact Sheet (`um.py deck --pdf`) | Visual Safe-Zone QA Overlay (`um.py check --overlay-out`) |
| :---: | :---: |
| <img src="docs/images/sample-carousel-sheet.png" alt="Carousel Contact Sheet" width="430" /> | <img src="docs/images/sample-overlay-qa.png" alt="Visual Safe-Zone QA Overlay" width="310" /> |

| Hinglish Pin (`1000×1500`) | Hindi Pin (`1000×1500`) | Urdu RTL Quote (`1080×1080`) | Spanish Comparison (`1200×1200`) |
| :---: | :---: | :---: | :---: |
| <img src="docs/images/sample-pinterest-en.png" alt="Hinglish Pin" width="200" /> | <img src="docs/images/sample-pinterest-hi.png" alt="Hindi Pin" width="200" /> | <img src="docs/images/sample-quote-ur-rtl.png" alt="Urdu RTL Quote" width="200" /> | <img src="docs/images/sample-comparison-es.png" alt="Spanish Comparison" width="200" /> |

---

## v2.0 Pro Mein Kya-Kya Naya Hai?

1. **Pinterest Keyword Research & Trending Niche Finder (`um.py pin-intel`)** — Optional `--live` public autocomplete, 6 buyer-intent buckets, auto board architecture, **45–90 day seasonal publish radar (`IN` / `GLOBAL`)**, aur trending niche ranker (real uptrend vs `spike_reversed` filter).
2. **Self-Learning Memory (`um.py learn`)** — Har brand ki alag JSONL memory mein ideas aur real outcomes (saves, clicks, leads, wins) se Beta-Binomial + UCB1 khud seekhta hai, winners promote karta hai, fatigued/losing hooks retire karta hai, aur next **70% Exploit / 30% Explore** Pinterest batch generate karta hai.
3. **Unified CLI (`um.py`) + Offline Executive HTML Dashboard (`um.py report`)** — Ek command center + client-ready HTML/PDF BI report (SVG charts, dark/light toggle, Hinglish/Hindi/English UI).
4. **Carousel + LinkedIn PDF Deck & Visual Safe-Zone QA** — `um.py deck --pdf` aur `um.py check --overlay-out`.
5. **Deep SEO/GEO & Sitemap Auditor (`um.py seo`)** — `sitemap.xml`, `hreflang` reciprocity, JSON-LD schema syntax/types, GEO signals, orphan pages & cannibalization clusters.
6. **Run Ledger (`um.py ledger`) & CEO Budget Allocator (`um.py budget`)** — Multi-run history, claim-expiry alerts, aur margin-based Stop/Fix/Scale budget split (partial data block ke saath).

---

## Quick Start

```bash
python3 -B scripts/um.py doctor
python3 -B scripts/um.py pin-intel keywords --seed "home renovation quote" --locale hinglish --live
python3 -B scripts/um.py pin-intel seasonal --month 7 --market IN
python3 -B scripts/um.py pin-intel niches assets/niches.example.json --as-of 2026-06-30 --locale hinglish --out dist/niches.json
python3 -B scripts/um.py learn add-ideas --memory dist/demo.jsonl --brand demo --input dist/niches.json
python3 -B scripts/um.py learn learn --memory dist/demo.jsonl --brand demo --outcomes assets/outcomes.example.json --allow-synthetic
python3 -B scripts/um.py learn suggest --memory dist/demo.jsonl --count 5 --pins-out dist/next_pins.json
python3 -B scripts/um.py audit assets/campaign.advanced.example.json > dist/growth.json
python3 -B scripts/um.py budget dist/growth.json --total-budget 10000 --out dist/budget.json
python3 -B scripts/um.py report --growth dist/growth.json --budget dist/budget.json --locale hinglish --out dist/report.html
python3 -B -m unittest discover -s tests -v
```
