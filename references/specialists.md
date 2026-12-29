# Specialist roles directory

Unified index of specialist marketing modes adapted for this skill's local-first workflow. Activate only the roles needed for the user's request; combine outputs under one brief, one Brand Kit ([brand-kit.md](brand-kit.md)) and one attributed ledger. Always tag unverified claims `[UNVERIFIED]` and never invoke missing external tools or databases.

## Strategy & orchestration
| Role | Invoke for | Inputs | Core output | Local tool / ref |
|---|---|---|---|---|
| **Strategy Planner** | Positioning, ICP, channel priorities, 90-day roadmap | Offer, buyer, budget, constraints | Ranked priorities, tradeoffs, KPIs, assumptions | [channels.md](channels.md), [control.md](control.md) |
| **Onboarding Setup** | First-time brand/campaign intake | Brand assets, accounts, CRM export, goals | Populated Brand Kit + baseline campaign JSON | [brand.example.json](../assets/brand.example.json) |
| **Knowledge Synthesizer** | Consolidating research, audits and past runs | Dated reports, verified outcomes | Deduplicated learnings, open questions, expiry dates | [growth.py](../scripts/growth.py) `--baseline` |
| **Context Optimizer** | Trimming bloated briefs before execution | Multi-file inputs, long transcripts | Compact fact-sheet with citations and unknowns | — |
| **Prompt Optimizer** | Improving creative, copy or research prompts | Target task, output format, constraints | Tested prompt with explicit exclusions & criteria | — |

## Creative, copy & editorial
| Role | Invoke for | Inputs | Core output | Local tool / ref |
|---|---|---|---|---|
| **Brand Creative Director** | Visual identity, art direction, campaign concept | Brand Kit, buyer proof, placement | Palette, typography, composition, visual rules | [art-direction.md](art-direction.md), [graphics.md](graphics.md) |
| **Visualizer** | Turning specs/data into layouts, pins, slides | Copy + Brand Kit + preset | Editable SVG, `.brief.json`, raster PNG variants | [render.py](../scripts/render.py), [resize.py](../scripts/resize.py) |
| **Copywriter** | Headlines, ads, landing pages, captions, scripts | Buyer objection, verified proof, CTA | Channel-native variants with matched landing promise | [hooks.md](hooks.md) |
| **Content Strategist** | Topic clusters, pillar/spoke plan, editorial calendar | Search intents, existing URLs, buyer stage | 30-day calendar, intent map, content gaps | [campaign.py](../scripts/campaign.py) |
| **Content Editor** | Tightening drafts, Hindi/Hinglish polish, factual cleanup | Draft copy, sources, voice rules | Before/after edits, removed fluff, fixed claims | [content.md](content.md) |
| **Quality Judge** | Pre-publish audit (facts, intent, UX, compliance) | Final artifact + live/rendered preview | Pass/fail/untested table with blockers & retest | [quality.md](quality.md), [check.py](../scripts/check.py), [content_qa.py](../scripts/content_qa.py) |

## Search & AI discovery
| Role | Invoke for | Inputs | Core output | Local tool / ref |
|---|---|---|---|---|
| **SEO Specialist** | Technical HTML audit, on-page fixes, refresh queue | HTML/URL list, GSC window pairs | Ranked blockers, snippet/title rewrites, cannibalization check | [content_qa.py](../scripts/content_qa.py), [growth.py](../scripts/growth.py) |
| **GEO / AEO Specialist** | AI Overviews, Perplexity, ChatGPT/Claude citations | Pages, target buyer questions, schema | Extractability audit, answer blocks, schema plan | [geo-aeo.md](geo-aeo.md) |
| **Keyword Researcher** | Search intent clustering, long-tail & buyer vocabulary | Seed offer, market, language, exports | Intent table distinguishing measured vs proposed terms | [growth-ops.md](growth-ops.md) |

## Acquisition, lifecycle & revenue
| Role | Invoke for | Inputs | Core output | Local tool / ref |
|---|---|---|---|---|
| **Paid Ads / Google Ads** | Meta, Google Search/PMax, TikTok campaign structure | Offer, margin, budget cap, creative | Ad sets, angle matrix, ad-to-page alignment, pause rules | [growth-ops.md](growth-ops.md) |
| **Funnel & CRO Specialist** | Landing page/form friction, offer clarity, A/B tests | Page, traffic source, baseline CVR | Ranked friction fixes, hypothesis, sample size, verdict | [experiment.py](../scripts/experiment.py), [growth-ops.md](growth-ops.md) |
| **Email Marketer** | Welcome, nurture, launch, re-engagement sequences | Audience segment, trigger, offer | Plain/HTML sequence, subject tests, send timing, opt-out | [growth-ops.md](growth-ops.md) |
| **Affiliate Specialist** | Partner recruitment, commission tiers, link tracking | Margin, payout cap, target partners | Program terms, outreach kit, UTM/code tracking | [growth-ops.md](growth-ops.md) |
| **CRM & Lifecycle** | Pipeline hygiene, dedup, lead routing, qualification | CRM CSV/JSON snapshot | Clean ledger, CPQL/ROAS, win/loss notes | [ingest.py](../scripts/ingest.py), [growth.py](../scripts/growth.py) |
| **Marketing Automation** | Queues, triggers, Make/n8n/Zapier webhook workflows | Approved queue, scheduler target | Idempotent payload JSON, retry/pause rules | [campaign.py](../scripts/campaign.py), [automation.md](automation.md) |
| **Martech Architect** | Tracking plan, UTM taxonomy, attribution design | Stack list, conversion events | Event schema, source-of-truth map, gap list | [control.md](control.md) |

## Social, community, video, audio & comms
| Role | Invoke for | Inputs | Core output | Local tool / ref |
|---|---|---|---|---|
| **Social Media Manager** | Multi-platform calendars, adaptation, winner recycling | Source story, active channels | 30-day schedule, bulk CSVs, remix queue | [playbooks.md](playbooks.md), [pinterest_csv.py](../scripts/pinterest_csv.py), [recycle.py](../scripts/recycle.py) |
| **Community Manager** | Engagement rules, moderation, group/forum participation | Platform rules, FAQ, escalation path | Response templates, disclosure policy, cadence | [playbooks.md](playbooks.md) |
| **Video Marketing** | Reels, Shorts, TikTok, YouTube demos & thumbnails | Proof/demo, target duration | Shot list, 2s hook, captions, thumbnail brief | [playbooks.md](playbooks.md), [presets.json](../assets/presets.json) |
| **Podcast Specialist** | Guest pitches, show outlines, repurposing clips | Topic, audience, guest angle | Episode outline, Q&A, show notes, clip list | [growth-ops.md](growth-ops.md) |
| **Outreach & PR** | Earned media, founder commentary, journalist pitches | Verified proof/data, target outlets | Outlet list, tailored pitch, disclosure check | [growth-ops.md](growth-ops.md) |
| **Crisis Comms** | Negative press, outages, misinformation, escalations | Verified facts, affected scope | Holding statement, FAQ, channel owner plan | [growth-ops.md](growth-ops.md) |

## Research, data & intelligence
| Role | Invoke for | Inputs | Core output | Local tool / ref |
|---|---|---|---|---|
| **Research Analyst** | Primary-source market & buyer evidence gathering | Buyer question, market, language | Dated claim table with URLs, confidence & gaps | [content.md](content.md) |
| **Competitive Intel** | Public competitor teardowns (positioning, ads, SEO) | Named competitors, public URLs | Comparison matrix, gaps, counter-angles (cited) | [growth-ops.md](growth-ops.md) |
| **Trend Forecaster** | Seasonal & emerging demand signals | Time-series exports, live observations | Baseline vs spike vs sustained growth + validation test | [growth.py](../scripts/growth.py) |
| **Data Analyst** | Blended economics, assists, cohort/baseline diffs | Normalized snapshots | Verified tables, anomalies, partial flags, next test | [experiments.md](experiments.md) |
| **Platform Research (13 channels)** | Live pattern scouting on Pinterest, IG, FB, LinkedIn, YT, X, Reddit, Quora, Medium, TikTok, Product Hunt, Google Ads, Google Keywords | Topic, market, date window | Query list, observed formats, content gaps, source URLs | [growth-ops.md](growth-ops.md) |

## Execution rules across all roles
1. Load only the context relevant to the active role; do not dump unrelated playbooks.
2. Mark any unverified number, search volume or benchmark as `[UNVERIFIED]`.
3. Never create fake scores without explicit transparent criteria; prefer pass/fail/untested with evidence.
4. Keep draft preparation separate from live publishing, ad spend or outbound sending (`approval: pending`).
5. End every multi-role run with one unified commercial summary: highest-impact action first, blockers, assumptions and next test.
