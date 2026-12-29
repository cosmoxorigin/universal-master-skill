# Campaign blueprints

Reusable multi-stage templates covering the 8 core marketing motions. Swap in the client's real Brand Kit ([brand-kit.md](brand-kit.md)), verified evidence and active channels — never run unrequested stages.

## 1. Full Launch
- **Goal**: Coordinate offer positioning, assets, distribution and measurement for a new product/service.
- **Roles**: Strategy → Research/Competitive Intel → Brand Creative Director → Copywriter → SEO/GEO → Paid Ads & Email → Social + Visualizer → Quality Judge.
- **Pipeline**:
  1. Lock Brand Kit, ICP, single conversion event, approved destinations and claims ledger.
  2. Run `growth.py` on existing baseline assets/CRM if available.
  3. Build 30-day calendar via `campaign.py plan` (`--csv-out` for Sheets/Notion).
  4. Render core graphics via `render.py` + `resize.py`, validate via `check.py --pixel-contrast`.
  5. Prepare launch email sequence, ad-to-page alignment sheet and Pinterest bulk CSV (`pinterest_csv.py`).
  6. Run Quality Judge pass; mark items `approved` only after human verification; export webhook payloads dry-run first.
- **Exit KPIs**: Qualified leads, revenue/ROAS, landing conversion rate, post-launch baseline diff.

## 2. Content Calendar (30-Day)
- **Goal**: Consistent search + social publishing from 1–4 verified source stories without duplicate cross-posting.
- **Roles**: Content Strategist → Keyword/Trend Researcher → Copywriter → Visualizer → Social Media Manager.
- **Pipeline**: Map 1 buyer intent per asset → draft channel-native hooks ([hooks.md](hooks.md)) → run `campaign.py plan` (auto-UTMs + spacing) → batch Pinterest Pins via `pinterest_csv.py` (≥7 days per URL) → render reusable templates (`render.py`).
- **Exit KPIs**: Publish cadence adherence, outbound sessions, saves/replies, qualified enquiries.

## 3. Social Media Blitz
- **Goal**: Short 7–14 day high-density push around one verified announcement, case or seasonal window.
- **Roles**: Social Media Manager → Copywriter → Visualizer → Video Marketing → Community Manager.
- **Pipeline**: Pick 1 core proof story → adapt distinct angles per platform (Pin checklist, IG carousel/Reel, LinkedIn brief, FB local post, X thread, YT Short) → generate variants (`render.py` + `resize.py --targets all-four`) → pre-draft reply/DM qualification scripts.
- **Exit KPIs**: Qualified enquiries/DMs, assisted wins, comment/save rate vs prior window.

## 4. SEO & GEO Audit
- **Goal**: Fix technical/indexation blockers first, then capture declining clicks and AI search citations.
- **Roles**: SEO Specialist → GEO/AEO Specialist → Content Editor → Data Analyst.
- **Pipeline**: `ingest.py --assets` → `growth.py` → fix `1-fix` blockers (`noindex`, HTTP errors, missing CTAs, placeholders) → rewrite declining-CTR titles/snippets → add extractable answer blocks, comparison tables and schema ([geo-aeo.md](geo-aeo.md)) → retest and store baseline for `--baseline` comparison.
- **Exit KPIs**: Click change, CTR change (pp), baseline click gap, organic qualified leads, observed AI citations.

## 5. Competitor Analysis
- **Goal**: Evidence-backed positioning and content gap map against 3–5 public competitors.
- **Roles**: Competitive Intel → Platform Research → Keyword Researcher → Strategy Planner.
- **Pipeline**: Collect dated public pages, pricing framing, ad libraries, social proof and SERP/AI citations → score coverage only on observed evidence → separate confirmed gaps from hypotheses → pick top 3 counter-angles to test first.
- **Exit KPIs**: Approved positioning adjustments + test assets queued.

## 6. Email Sequence
- **Goal**: Turn consented leads into qualified calls, demos or purchases without spam.
- **Roles**: Email Marketer → Copywriter → Funnel/CRO → Quality Judge.
- **Pipeline**: Define entry trigger, exclusion/suppression list and single goal → draft 4–6 concise emails (value → proof → objection handling → case/comparison → direct ask → clean breakup) → add plain-text fallback, opt-out check and UTM links → run one subject/CTA test via `experiment.py`.
- **Exit KPIs**: Deliverability/bounce, reply rate, qualified bookings, unsubscribe rate guardrail.

## 7. Brand Refresh
- **Goal**: Modernize identity, messaging and templates without breaking active campaigns or recognition.
- **Roles**: Brand Creative Director → Copywriter → Visualizer → Quality Judge.
- **Pipeline**: Audit existing assets & claims → lock updated Brand Kit JSON (palette, Devanagari/Latin typography, voice, banned claims) → verify contrast via `check.py` → re-render flagship templates (`checklist`, `comparison`, `quote`, `carousel-slide`) → stage rollout in phases.
- **Exit KPIs**: Contrast/legibility pass on all templates, consistent cross-channel adoption, zero expired claims.

## 8. Funnel Optimization (CRO)
- **Goal**: Lift conversion rate on an existing high-intent page before buying more traffic.
- **Roles**: Funnel/CRO Specialist → Data Analyst → Copywriter → Quality Judge.
- **Pipeline**: Check tracking/SRM first → map drop-off step (reach → landing → form/WhatsApp tap → qualified → won) → calculate sample size via `experiment.py sample-size` → isolate ONE major change (headline promise, proof placement, form friction or CTA clarity) → launch and evaluate via `experiment.py evaluate` with downstream quality guardrails.
- **Exit KPIs**: Qualified conversion rate, CPQL, close rate, zero SRM/guardrail breach.
