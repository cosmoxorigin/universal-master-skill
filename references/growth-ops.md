# Growth operations, paid media, lifecycle & platform research

Compact execution reference covering specialist domains outside core SEO/graphics: Paid Ads, Google Keywords, Email, Funnel/CRO, Affiliate, PR/Outreach, Crisis Comms, Podcast, Competitive Intel and 13-platform research.

## Paid ads & PPC (Meta, Google Ads, TikTok)
- **Prerequisite**: Approved budget cap, dates, conversion event, tracking check and margin-based `breakeven_roas` (`100 / gross_margin_pct`, calculated by [growth.py](../scripts/growth.py)).
- **Google Ads (Search/PMax)**: Split high-intent exact/phrase terms from discovery; attach negative keywords early; match ad headline directly to landing H1 and CTA; report search term waste before scaling.
- **Meta / TikTok Ads**: Test distinct **angles** (proof, mistake, comparison, local offer) rather than tiny color tweaks; rotate fatigued creatives when CTR drops and frequency rises; keep prospecting and retargeting budgets separated.
- **Ad-to-page alignment check**: Message match (hook ↔ H1), visual match, offer match, mobile load/CTA clarity, UTM consistency (`utm_medium=paid`).
- **Pause rules**: Define stop-loss spend and minimum conversion sample up front (`experiment.py sample-size`). Never declare winners off partial CRM data.

## Google Keywords & intent clustering
- Cluster queries by **buyer intent** (`informational`, `comparison`, `transactional`, `local_service`), never just raw keywords.
- Map each cluster to **one primary destination URL** (prevents cannibalization — cross-checked by `content_qa.py` `shared_intent`).
- Label every keyword **measured** (from authorized GSC/Ads export) or **proposed** (unverified hypothesis — never invent search volume).

## Email marketing & lifecycle
- Obtain verifiable consent before mailing; maintain suppression/unsubscribe lists and separate transactional from promotional sends.
- Core sequences:
  - **Welcome (3–5 emails)**: Deliver promised asset → quick win → common mistake → proof/case → soft CTA.
  - **Nurture**: 1 practical insight per email with 1 primary link and plain-text readability.
  - **Win-back / breakup**: Reconfirm relevance or suppress inactive subscribers cleanly.
- Measure deliverability, bounce, reply, qualified bookings and unsubscribe rate — opens alone are noisy.

## Funnel & CRO audit
- Break funnel strictly into stages: `Impressions → Clicks/Sessions → Micro-intent (CTA/WhatsApp tap) → Qualified Lead → Won Deal`.
- Fix the **largest verified bottleneck** first using one isolated change per test (`experiment.py`):
  - High impressions, low CTR → rewrite title/thumbnail/hook promise.
  - High visits, low CTA taps → clarify above-the-fold answer, offer and proof.
  - High taps, low qualified leads → tighten qualification prompt/service area/budget expectation.
  - High qualified, low wins → inspect follow-up speed, scope clarity and objection handling.

## Affiliate, PR/outreach, podcast & crisis comms
- **Affiliate**: Set commission strictly from contribution margin (`gross_profit`), define refund/attribution window, require affiliate disclosure and track per-partner UTMs/codes.
- **PR & outreach**: Pitch one verifiable original insight, dataset or local story tailored to a specific beat — never blast generic templates. Disclose sponsorships/affiliations.
- **Podcast**: Lock 1 clear listener takeaway, guest proof, structured questions, show notes with tracked destination and 3–5 short clip timestamps for YouTube Shorts/Reels/LinkedIn.
- **Crisis comms**: Freeze scheduled promo posts immediately → gather verified facts only (no speculation) → issue concise holding statement naming known scope, current action and next update time → designate 1 owner for replies and escalate legal/regulatory issues to humans.

## Competitive intelligence
- Compare 3–5 public competitors strictly on dated, cited evidence: positioning promise, target buyer, offer/pricing structure, proof types, organic topics, active public ad angles and conversion path.
- Never fabricate competitor revenue, traffic or private metrics; mark estimates `[UNVERIFIED]`.

## 13-platform research query matrix
Use when live web/platform research is authorized (always record source URL + check date):

| Platform | Public research query templates | Signal to extract |
|---|---|---|
| **Pinterest** | `[topic] site:pinterest.com`, `[topic] pinterest trends` | Saveable formats, board names, seasonal lead time, title keywords |
| **Instagram** | `[topic] instagram carousel ideas`, `[topic] reels hook` | Slide count, opening hook, visual style, CTA keyword |
| **Facebook** | `[topic] [city] facebook`, `[topic] facebook ad library` | Local proof framing, active offer angles, recurring objections |
| **LinkedIn** | `[topic] site:linkedin.com/posts`, `[topic] linkedin carousel` | B2B framing, debate angles, buyer roles commenting |
| **YouTube** | `[topic] walkthrough youtube`, `[topic] tutorial thumbnail` | Search titles, thumbnail promise, chapter structure, gaps |
| **X (Twitter)** | `[topic] thread`, `[topic] lessons learned` | Crisp contrarian takes, primary threads, FAQ replies |
| **Reddit** | `[topic] site:reddit.com`, `[topic] mistakes reddit` | Unfiltered buyer wording, pain points, failed alternatives |
| **Quora** | `[topic] site:quora.com`, `how to [topic] quora` | Exact beginner/comparison questions, misconceptions |
| **Medium** | `[topic] site:medium.com`, `[topic] case study` | Long-form outline depth, worked examples, missing angles |
| **TikTok** | `[topic] tiktok trend`, `[topic] tiktok hook examples` | First-2s visual hook, audio/pacing style, comment questions |
| **Product Hunt** | `[topic] site:producthunt.com`, `[category] launch tagline` | Positioning tagline, maker comment structure, objections |
| **Google Ads** | `[topic] ads transparency`, `[offer] landing page` | Headline claims, extensions, landing-page match & friction |
| **Google Keywords** | `[topic] vs`, `how to [topic]`, `[topic] cost [city]` | Question/comparison clusters, People Also Ask, SERP format |
