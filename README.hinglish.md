# Universal Master Skill (Hinglish)

**Language:** [English](README.md) | [हिंदी](README.hi.md) | **Hinglish**

AI agents ke liye modular cross-platform marketing, graphics, SEO, GEO/AEO (AI search), analytics, Pinterest bulk CSV, A/B testing aur automation skill — **full multilingual support** ke saath (English, Hindi, Hinglish, Indic scripts, RTL Urdu/Arabic aur global languages).

> **Latest Package:** [v1.0.0 Release](https://github.com/cosmoxorigin/universal-master-skill/releases/tag/v1.0.0) se `universal-master.skill` download karo.

---

## Sabhi Supported Platforms & Use

### Core Organic & Community Channels
| Platform | Kis Kaam Aata Hai | Skill Kya Generate Karta Hai | Tool / Preset | KPI |
|---|---|---|---|---|
| **Pinterest** | Evergreen visual search traffic | Intent boards, fresh Pins, titles (≤100), descriptions (≤500), **8-column bulk upload CSV**, anti-spam spacing | `scripts/pinterest_csv.py`, `pinterest-pin` (`1000×1500`) | Qualified visits & saves |
| **Instagram** | Visual proof, saveable guides, DM leads | Carousels, Reel covers/hooks, shot lists, captions, safe-zone QA | `instagram-carousel` (`1080×1350`), `instagram-reel` (`1080×1920`) | Qualified enquiries |
| **Facebook** | Local trust & appointments | Page posts, local offer creatives, group-safe rules, chat/form handoff | `facebook-feed` (`1080×1350`), `facebook-landscape` (`1200×630`) | Booked visits / calls |
| **LinkedIn** | B2B authority & meetings | Decision briefs, document carousels, proof visuals | `linkedin-square` (`1200×1200`), `linkedin-portrait` (`1080×1350`) | Qualified meetings |
| **YouTube** | Demos & search-led tutorials | Titles, thumbnail briefs, first-15s hooks, chapters | `youtube-thumbnail` (`1280×720`) | Demo requests |
| **X (Twitter)** | Crisp insights & threads | Standalone posts, concise threads, FAQ replies | `scripts/campaign.py` | Replies & clicks |
| **Reddit** | Community problem solving | Rule-checked direct answers + affiliation disclosure | `references/growth-ops.md` | Trust & discussion |
| **Quora** | High-intent buyer questions | Step-by-step answers + caveats & edge cases | `references/growth-ops.md` | Referral sessions |
| **Google Business Profile** | Local service discovery | Service updates, NAP/eligibility check, real-photo briefs | `references/playbooks.md` | Calls & booked estimates |
| **Medium** | Long-form explainers & case studies | Source-backed examples + matched CTAs | `references/playbooks.md` | Qualified readers |
| **TikTok** | Fast short-form discovery | 2s hooks, vertical scripts, caption briefs | 9:16 preset | Saves & clicks |
| **Product Hunt** | Product launch & feedback | Taglines, gallery plan, maker first comment | `references/playbooks.md` | Launch feedback & signups |

### Search, AI Search, Paid Ads & Automation
- **Website / Technical SEO**: `scripts/content_qa.py` + `scripts/growth.py` (HTML checks, `noindex`, canonical, `[TODO]` detection, CTR/click gap)
- **GEO / AEO (AI Search)**: Google AI Overviews, Perplexity, ChatGPT aur Claude search citations ke liye extractable structure (`references/geo-aeo.md`)
- **Google Keywords**: Intent clustering (`informational`, `comparison`, `transactional`, `local_service`)
- **Paid Ads (Google / Meta / TikTok)**: Margin-based `breakeven_roas`, stop-loss aur ad-to-page alignment
- **Email & Lifecycle**: 4–6 email sequences, subject/CTA tests, deliverability & opt-out checklist
- **Podcast & Video Repurposing**: 1 long episode/demo se 3–5 short clips
- **Automation Bridge**: Google Sheets/Notion CSV aur Make/n8n/Zapier approved-only webhook JSON (`dry_run: true`)

---

## Kaun Use Kar Sakta Hai?

- **Founders & Solo Makers**: 1 verified story se Product Hunt, LinkedIn, Pinterest, X, YouTube aur Email launch banao.
- **Agencies & Freelancers**: Har client ka alag Brand Kit (`assets/brand.example.json`), zero client data mix, `--baseline` diff reports.
- **Local Businesses** (Construction, Interior, Clinics, Consulting, IT/SaaS): Hindi, Hinglish, regional ya English mein sharp graphics aur local enquiry tracking.
- **SEO & GEO Consultants**: PII-safe CSV ingest (`ingest.py`), technical blocker fixes aur AI search optimization.
- **Growth Marketers**: ROAS, close rate, CPQL, multi-touch assists (no double-counting) aur proper A/B testing (`experiment.py`).
- **Content Creators**: Winning Pin/Reel/post ko 3 fresh remixes mein convert karo (`recycle.py`) aur exact-text SVG/PNG graphics render karo (`render.py`).

---

## Multilingual Support (`references/multilingual.md`)

- **Indic Scripts**: Hindi/Marathi (Devanagari), Bengali, Tamil, Telugu, Gujarati, Punjabi (Gurmukhi), Kannada, Malayalam — Unicode `NFC` normalization + extra line-height.
- **RTL Scripts**: Urdu, Arabic, Hebrew — SVG mein automatic `direction="rtl"` aur proper font stacks.
- **Global Scripts**: English, Hinglish, Spanish, French, German, Japanese, Korean (CJK font stacks).

---

## Quick Start

```bash
python3 -B scripts/growth.py assets/campaign.advanced.example.json
python3 -B scripts/campaign.py plan assets/story.example.json --out dist/queue.json --csv-out dist/queue.csv
python3 -B scripts/pinterest_csv.py assets/pinterest_pins.example.json --boards assets/pinterest_boards.example.json --csv-out dist/pinterest_bulk.csv
python3 -B scripts/render.py --spec assets/render.example.json --brand assets/brand.example.json --preset pinterest-pin --out-prefix dist/pin_01 --format both
python3 -B scripts/experiment.py sample-size --baseline 0.04 --mde-rel 0.25 --daily-traffic 200
python3 -B -m unittest discover -s tests -v
```

*(Windows par agar `python3` na mile to `python` use karo.)*

---

## Safety & Quality Rules
- **Zero fake metrics**: Missing values `null`/`unknown` rehti hain; unverified claims `[UNVERIFIED]` tag hoti hain.
- **Brand isolation**: Har brand ka separate Brand Kit.
- **PII protection**: `ingest.py` email, phone, name aur notes auto-strip karta hai.
- **Approval gate**: Sabhi generated items `approval: pending`, `state: draft` se start hote hain. Koi credentials store nahi hote.
