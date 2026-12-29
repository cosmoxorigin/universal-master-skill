<p align="center">
  <img src="docs/images/hero-banner.png" alt="Universal Master Skill — 17 locales marketing, graphics, SEO/GEO, Pinterest CSV and automation skill" width="100%" />
</p>

<p align="center">
  <strong>Language:</strong> <a href="README.md">English</a> | <a href="README.hi.md">हिंदी</a> | <strong>Hinglish</strong>
</p>

<p align="center">
  <a href="https://github.com/cosmoxorigin/universal-master-skill/releases/latest"><img src="https://img.shields.io/badge/release-v1.2.0-C85A32?style=flat-square" alt="Release v1.2.0" /></a>
  <img src="https://img.shields.io/badge/locales-17%20built--in-132B2B?style=flat-square" alt="17 Built-in Locales" />
  <img src="https://img.shields.io/badge/scripts-12%20CLI%20tools-132B2B?style=flat-square" alt="12 CLI Tools" />
  <img src="https://img.shields.io/badge/tests-28%20passing-2E7D32?style=flat-square" alt="28 Tests Passing" />
</p>

AI agents ke liye modular cross-platform marketing, graphics, SEO, GEO/AEO (AI search), analytics, Pinterest bulk CSV, A/B testing aur automation skill — **17 built-in locales** par natively chalta hai (`en`, `hi`, `hinglish`, `mr`, `bn`, `ta`, `te`, `gu`, `pa`, `ur`, `ar`, `es`, `fr`, `de`, `pt`, `ja`, `ko`).

> **Latest Package:** [v1.2.0 Release](https://github.com/cosmoxorigin/universal-master-skill/releases/tag/v1.2.0) se `universal-master.skill` download karo.

---

## Is Skill Se Bane Real Graphics (Live Output Gallery)

Neeche ke chaaron visuals seedhe `scripts/render.py` (`--format both --engine browser`) se render hue hain — zero broken AI text:

| Hinglish Pinterest Pin (`1000×1500`) | Hindi Devanagari Pin (`1000×1500`) | Urdu RTL Dark Quote (`1080×1080`) | Spanish Comparison (`1200×1200`) |
| :---: | :---: | :---: | :---: |
| <img src="docs/images/sample-pinterest-en.png" alt="Hinglish Pinterest Checklist Pin" width="210" /> | <img src="docs/images/sample-pinterest-hi.png" alt="Hindi Devanagari Checklist Pin" width="210" /> | <img src="docs/images/sample-quote-ur-rtl.png" alt="Urdu RTL Dark Quote Graphic" width="210" /> | <img src="docs/images/sample-comparison-es.png" alt="Spanish LinkedIn Comparison Card" width="210" /> |

---

## Sabhi Supported Platforms & Kis Kaam Aate Hain

| Platform | Kis Kaam Aata Hai | Skill Kya Generate Karta Hai | Tool / Preset |
|---|---|---|---|
| **Pinterest** | Evergreen visual search traffic | Intent boards, fresh Pins, **8-col bulk CSV**, anti-spam spacing, NFC + `--bom` | `scripts/pinterest_csv.py`, `pinterest-pin` (`1000×1500`) |
| **Instagram** | Visual proof, carousels, DM leads | Carousels, Reel covers/hooks, safe-zone QA | `instagram-carousel`, `instagram-square`, `instagram-reel` |
| **Facebook** | Local trust & bookings | Page posts, local offer creatives, group-safe rules | `facebook-feed`, `facebook-landscape` |
| **LinkedIn** | B2B authority & meetings | Decision briefs, comparison cards, doc carousels | `linkedin-square`, `linkedin-portrait` |
| **YouTube** | Demos & tutorials | Titles, thumbnail briefs, first-15s hooks, chapters | `youtube-thumbnail` (`1280×720`) |
| **X, Reddit, Quora, Medium, GBP** | Discussions, local search & long articles | Rule-checked answers, affiliation disclosure, GBP updates | `references/playbooks.md`, `references/growth-ops.md` |
| **TikTok & Product Hunt** | Short video discovery & launches | 2s hooks, taglines, gallery plan, maker comment | `references/playbooks.md` |
| **Website SEO & GEO/AEO** | Google + AI Search (AI Overviews, Perplexity, ChatGPT/Claude) | HTML audit, `<html lang>` check, localized `[TODO]` check, schema & citation matrix | `scripts/content_qa.py`, `references/geo-aeo.md` |
| **Paid Ads, Email, CRO, Podcast** | Scalable growth & conversion | `breakeven_roas`, email sequences, A/B testing, clip repurposing | `scripts/growth.py`, `scripts/experiment.py` |

---

## Native 17-Locale Engine (`scripts/locales.py` + `assets/locales.json`)

- **Indic Scripts**: `hi` (Hindi), `mr` (Marathi), `bn` (Bengali), `ta` (Tamil), `te` (Telugu), `gu` (Gujarati), `pa` (Punjabi)
- **RTL Languages**: `ur` (Urdu), `ar` (Arabic) — true flipped RTL layout (`direction="rtl"`) + contrast-safe dark theme
- **Global Languages**: `en` (English), `hinglish` (Hinglish), `es` (Spanish), `fr` (French), `de` (German), `pt` (Portuguese), `ja` (Japanese), `ko` (Korean)

---

## Quick Start

```bash
python3 -B scripts/locales.py list
python3 -B scripts/growth.py assets/campaign.advanced.example.json
python3 -B scripts/campaign.py plan assets/story.example.json --out dist/queue.json --csv-out dist/queue.csv
python3 -B scripts/pinterest_csv.py assets/pinterest_pins.example.json --boards assets/pinterest_boards.example.json --bom --csv-out dist/pinterest_bulk.csv
python3 -B scripts/render.py --spec assets/render.example.json --brand assets/brand.example.json --preset pinterest-pin --locale hi --out-prefix dist/pin_01 --format both
python3 -B scripts/experiment.py sample-size --baseline 0.04 --mde-rel 0.25 --daily-traffic 200
python3 -B -m unittest discover -s tests -v
```

*(28/28 tests passing • 12 CLI scripts • Zero credentials stored • `approval: pending` safety gate)*
