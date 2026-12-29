# Universal Master Skill

**Language:** **English** | [हिंदी](README.hi.md) | [Hinglish](README.hinglish.md)

Modular cross-platform marketing, graphics, SEO, GEO/AEO (AI search), analytics, Pinterest bulk CSV, A/B experimentation, and automation skill for AI agents — with built-in **multilingual support** (English, Hindi, Hinglish, Indic scripts, RTL Arabic/Urdu, and global languages).

> **Latest Package:** Download ready-to-import `universal-master.skill` from the [v1.0.0 Release](https://github.com/cosmoxorigin/universal-master-skill/releases/tag/v1.0.0).

---

## Supported Platforms & Surfaces

Every platform below has dedicated execution guidance (`references/playbooks.md`, `references/channels.md`, `references/growth-ops.md`), research query templates, and — where applicable — local canvas presets, CSV exporters, or QA scripts.

### Core Organic & Community Channels
| Platform | Best Use | What This Skill Generates | Local Tool / Preset | Primary Outcome |
|---|---|---|---|---|
| **Pinterest** | Evergreen visual search & planning traffic | Intent board taxonomy, fresh Pin angles, titles (≤100 chars), descriptions (≤500 chars), alt text, **official 8-column bulk-upload CSV**, anti-spam URL spacing | `scripts/pinterest_csv.py`, `scripts/render.py`, `pinterest-pin` (`1000×1500`) | Qualified outbound visits & saves |
| **Instagram** | Visual proof, saveable guides, DM enquiries | Carousels, Reel covers/hooks, shot lists, captions, enquiry prompts, safe-zone QA | `instagram-carousel` (`1080×1350`), `instagram-square` (`1080×1080`), `instagram-story` / `instagram-reel` (`1080×1920`) | Qualified enquiries |
| **Facebook** | Local trust, community proof, appointments | Page posts, local offer creatives, group-safe participation rules, chat/form handoff | `facebook-feed` (`1080×1350`), `facebook-landscape` (`1200×630`) | Booked visits / calls |
| **LinkedIn** | B2B authority, founder positioning, deals | Decision briefs, document carousels, proof visuals, objection-handling posts | `linkedin-square` (`1200×1200`), `linkedin-portrait` (`1080×1350`) | Qualified meetings |
| **YouTube** | Search-led demos & tutorials | Search titles, thumbnail briefs, first-15s hooks, walkthrough structure, chapter plan | `youtube-thumbnail` (`1280×720`) | Demo requests / views |
| **X (Twitter)** | Crisp insights & primary-source threads | Standalone takes, concise threads, FAQ replies | `scripts/campaign.py` | Relevant replies & clicks |
| **Reddit** | Problem-solving in niche communities | Rule-checked direct answers with transparent affiliation disclosure | `references/growth-ops.md` (research matrix) | Useful discussion & trust |
| **Quora** | High-intent buyer questions | Direct answers with steps, caveats & edge cases | `references/growth-ops.md` | Referral sessions |
| **Google Business Profile** | Local service intent & map discovery | Service updates, eligibility/NAP checks, real-photo briefs | `references/playbooks.md` | Calls & booked estimates |
| **Medium** | Long-form explainers & earned references | Worked examples, source-backed articles, matched CTAs | `references/playbooks.md` | Qualified readers |
| **TikTok** | Fast short-form discovery & proof | 2s hooks, vertical scripts, caption briefs, trend research queries | `instagram-reel` working 9:16 preset | Saves, replies & clicks |
| **Product Hunt** | Product launches & early-adopter feedback | Taglines, gallery plans, maker first comment, objection handling | `references/playbooks.md` | Launch feedback & signups |

### Search, AI Search, Paid Ads & Lifecycle Surfaces
| Surface | Best Use | What This Skill Generates | Local Tool |
|---|---|---|---|
| **Website / Technical SEO** | Organic traffic & conversion pages | Static HTML audit (`title`, `description`, `H1`, `canonical`, `noindex`, `alt`, placeholder links, `[TODO]` detection), CTR/click-gap prioritization, cannibalization checks | `scripts/content_qa.py`, `scripts/growth.py` |
| **GEO / AEO (AI Search)** | Citations in **Google AI Overviews, Perplexity, ChatGPT Search, Claude Search** | 6-point AI-readiness audit, direct-answer blocks, comparison tables, JSON-LD schema recommendations, citation opportunity matrix | `references/geo-aeo.md` |
| **Google Keywords** | Buyer-intent clustering | Intent buckets (`informational`, `comparison`, `transactional`, `local_service`), measured vs proposed term separation | `references/growth-ops.md` |
| **Paid Ads (Google Ads, Meta Ads, TikTok Ads)** | Scalable acquisition with margin guardrails | Campaign/angle structure, ad-to-page alignment, `breakeven_roas` (`100 / gross_margin_pct`), stop-loss & sample-size rules | `scripts/growth.py`, `scripts/experiment.py` |
| **Email & Lifecycle** | Welcome, nurture, win-back & booking flows | 4–6 email sequences, subject/CTA tests, deliverability & suppression checklists | `references/campaign-blueprints.md` |
| **Podcast & Video Repurposing** | Turning 1 long asset into multi-channel reach | Episode outlines, Q&A, show notes, 3–5 clip timestamps for Reels/Shorts/TikTok/LinkedIn | `references/playbooks.md` |

### Automation & Distribution Bridges
- **Google Sheets / Notion / Airtable**: CSV export from `scripts/campaign.py plan --csv-out`.
- **Make / n8n / Zapier**: Idempotent, approval-gated JSON webhook payloads via `scripts/campaign.py export-webhooks` (`dry_run: true` by default; zero external HTTP calls made by the skill itself).

---

## Kis Ke Liye & Kis Kaam Aa Sakta Hai? (Who Can Use It)

- **Founders & Solo Makers**: Launch products across Product Hunt, LinkedIn, X, Pinterest, Email, and YouTube using one verified source story instead of rewriting from scratch.
- **Digital Marketing Agencies & Freelancers**: Manage **separate Brand Kits** per client (palette, Devanagari/Latin fonts, claims ledger, approved URLs, accounts) with zero cross-client leakage, automated QA, and baseline-diff client reports.
- **Local Businesses & Service Providers** (Construction, Interior, Clinics, Consultants, B2B IT/SaaS): Convert verified site photos/offers into Hindi, Hinglish, or English carousels, quote-comparison Pins, Google Business Profile updates, and WhatsApp/form-tracked campaigns.
- **SEO & GEO Consultants**: Ingest raw GSC/CRM CSV exports safely (PII stripped automatically), prioritize declining CTR/visibility blockers, optimize pages for Google AI Overviews/Perplexity citations, and prove results with `--baseline` diffs.
- **Growth & Performance Marketers**: Track ROAS, close rate, CPQL, gross-margin payback, and **multi-touch assists** without double-counting revenue — and validate A/B tests properly with Fisher's exact fallback, Wilson/Newcombe CIs, SRM checks, and quality guardrails.
- **Content Creators**: Turn one winning Pin, Reel, or post into 3 fresh cross-platform remixes (`scripts/recycle.py`) and render crisp Hindi/English SVG + PNG graphics with zero misspelled AI text (`scripts/render.py`).

---

## Included Automation Toolkit (`scripts/`)

All scripts run locally with **Python 3 standard library** (Pillow optional only for raster image inspection/resizing; local headless Edge/Chrome optional for exact Devanagari PNG rasterization).

| Script | Purpose |
|---|---|
| `scripts/ingest.py` | Safe CSV/TSV → JSON normalizer (auto-strips PII columns like email, phone, name, notes; keeps blanks null) |
| `scripts/growth.py` | Campaign audit & analytics engine (SEO deltas, trend signals, CPQL, ROAS, close rate, margin payback, multi-touch assists, `--baseline` diffing) |
| `scripts/content_qa.py` | Static HTML SEO & copy QA engine (imported by `growth.py`) |
| `scripts/recycle.py` | Converts verified `growth.py` winners into 3 fresh cross-platform remixes + remediation/trend tasks |
| `scripts/experiment.py` | A/B test `sample-size` planner & `evaluate` engine (z-test, Fisher's exact fallback, Newcombe CI, SRM check, guardrails) |
| `scripts/campaign.py` | 30-day timezone-aware calendar, deterministic auto-UTM builder, execution queue CSV/JSON & approved-only webhook payload exporter |
| `scripts/pinterest_csv.py` | Official 8-column Pinterest bulk-upload CSV builder (title/desc limits, board validation, UTC conversion, fresh-Pin spacing guard) |
| `scripts/render.py` | Brand-Kit driven editable SVG + exact-text PNG renderer (`checklist`, `comparison`, `quote`, `carousel-slide`) with Unicode NFC & Devanagari shaping |
| `scripts/resize.py` | Safe multi-platform image variant exporter (`contain` pad / focal-point `cover` crop, EXIF orientation, SHA-256 manifest) |
| `scripts/check.py` | Read-only graphics QA (`--preset`, geometry, safe-zone insets, NFC copy checks, duplicate hash detection, `--pixel-contrast`) |
| `scripts/validate_skill.py` | Validates frontmatter, links, Python AST, JSON/SVG assets, orphans, and builds clean `.skill` zip archives (`--package`) |

---

## Quick Start

```bash
# 1. Inspect bundled synthetic campaign & run full analytics
python3 -B scripts/growth.py assets/campaign.advanced.example.json

# 2. Generate a 30-day multi-channel plan + Sheets/Notion CSV
python3 -B scripts/campaign.py plan assets/story.example.json \
  --out dist/queue.json --csv-out dist/queue.csv

# 3. Export Pinterest bulk-upload CSV with board & spacing checks
python3 -B scripts/pinterest_csv.py assets/pinterest_pins.example.json \
  --boards assets/pinterest_boards.example.json \
  --campaign home_quote_checklist_q3 \
  --csv-out dist/pinterest_bulk.csv

# 4. Render a Brand-Kit Pin (editable SVG + .brief.json + PNG)
python3 -B scripts/render.py \
  --spec assets/render.example.json \
  --brand assets/brand.example.json \
  --preset pinterest-pin \
  --out-prefix dist/pin_01 --format both

# 5. Validate layout, safe zones & actual pixel contrast
python3 -B scripts/check.py \
  --brief dist/pin_01.brief.json \
  --preset pinterest-pin \
  --pixel-contrast dist/pin_01.png

# 6. Plan or evaluate an A/B experiment
python3 -B scripts/experiment.py sample-size --baseline 0.04 --mde-rel 0.25 --daily-traffic 200
python3 -B scripts/experiment.py evaluate --control-n 3000 --control-c 120 --variant-n 3000 --variant-c 175

# 7. Run all 23 unit tests & validate skill structure
python3 -B -m unittest discover -s tests -v
python3 -B scripts/validate_skill.py --package dist
```

*(On Windows, substitute `python` if `python3` is unavailable.)*

---

## 8 Built-In Campaign Blueprints

See `references/campaign-blueprints.md`:
1. **Full Launch**
2. **30-Day Content Calendar**
3. **Social Media Blitz**
4. **SEO & GEO Audit**
5. **Competitor Analysis**
6. **Email Sequence**
7. **Brand Refresh**
8. **Funnel Optimization (CRO)**

---

## Installation

- **From Release**: Download `universal-master.skill` from [Releases](https://github.com/cosmoxorigin/universal-master-skill/releases) and import it into your agent/skill runner (archive root is `universal-master/`).
- **From Source**: Clone this repository and rename/symlink the folder as `universal-master` inside your skills directory, then run `python3 -B scripts/validate_skill.py`.

---

## Built-In Safety & Quality Guardrails

- **No fabricated metrics**: Missing data stays `null`/`unknown`; unverified claims are tagged `[UNVERIFIED]`; synthetic examples carry `_synthetic: true` and are never mixed with live client data.
- **Brand isolation**: Separate Brand Kits (`assets/brand.example.json`) prevent leaking testimonials, logos, claims, or accounts across clients.
- **PII protection**: `ingest.py` strips emails, phones, names, tokens, and notes by default; `campaign.py` blocks PII-like query parameters from UTM URLs.
- **Approval-gated automation**: Every generated queue item starts as `approval: pending`, `state: draft`; `export-webhooks` only exports explicitly approved items with idempotency keys and `dry_run: true` by default.
- **No stored credentials or silent publishing**: The skill never stores API keys or executes live posts/ad spend on its own.

---

## Repository Structure

```text
universal-master-skill/
├── SKILL.md                   # Core routing & guardrails (44 lines)
├── agents/openai.yaml         # Optional Codex/ChatGPT display metadata
├── assets/                    # Presets, Brand Kit, Story, Pin & Campaign JSON examples
├── references/                # 16 modular playbooks, blueprints, GEO/AEO, hooks & ops docs
├── scripts/                   # 11 stdlib/Pillow CLI tools & packager
└── tests/test_skill.py        # 23 automated unit & integration tests
```
