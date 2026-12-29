# GEO / AEO playbook (AI Search Optimization)

Optimize content so AI-powered search systems (Google AI Overviews, Perplexity, ChatGPT search, Claude search) can parse, verify and cite it accurately — while keeping traditional SEO fundamentals intact.

## Traditional SEO vs GEO/AEO
- **Traditional SEO**: Rankings, impressions, CTR and clicks to a destination URL.
- **GEO / AEO**: Being selected, quoted accurately and linked as a source inside generated answers.
- Keep both measured separately; never promise AI citations or invent AI visibility scores.

## 6-point AI-readiness audit
1. **Direct answer first**: Place a concise, self-contained 2–3 sentence answer directly beneath each question-style heading before long nuance.
2. **Extractable structure**: Use clean heading hierarchy (`H1` → `H2` → `H3`), short bulleted checklists, numbered procedures, **comparison tables** and explicit FAQ blocks.
3. **Verifiable facts & E-E-A-T**: Attach dates, primary sources, named author/owner credentials, scope limits and original observations. Mark any unverified claim `[UNVERIFIED]` and keep it out of publishable copy.
4. **Entity & terminology clarity**: Define brand, product, geography, currency and service scope unambiguously (e.g., avoid pronouns that lose meaning when a paragraph is quoted standalone).
5. **Machine-readable schema**: Add accurate JSON-LD matching visible page content (`Organization`, `Article`, `FAQPage`, `HowTo`, `Product`, `LocalBusiness` where eligible). Never mark up hidden or fabricated ratings/reviews.
6. **Crawler & HTML hygiene**: Confirm 200 status, clean canonical, no accidental `noindex`, and core answers present in static HTML (not trapped behind client-only JS). Screen static HTML locally with [content_qa.py](../scripts/content_qa.py).

## Citation opportunity matrix
When auditing a topic across AI engines, record actual dated observations:

| Query / buyer question | Target engine | Currently cited sources | Gap (missing fact, table, local scope, recency) | Content fix | Re-check date |
|---|---|---|---|---|---|
| `[natural-language query]` | Google AI Overview / Perplexity / ChatGPT | `[observed URLs]` | `[specific gap]` | `[exact block/table/schema edit]` | `YYYY-MM-DD` |

## Practical formatting patterns that earn citations
- **Definitions**: `"[Term] is [precise category] used for [specific outcome], typically bounded by [scope/constraint]."`
- **Comparisons**: 3–5 concrete criteria table (`Criterion | Option A | Option B | Best when`) with explicit caveats.
- **Pricing / scope explainers**: Separate inclusions, exclusions and cost drivers rather than inventing one fake average number.
- **Local service queries**: Pair real service areas, eligibility conditions and local terminology with consistent business details.

## Review rule
- Test representative queries manually in target engines when live access is available; record date, exact prompt, region and language.
- If live engine testing is unavailable, mark visibility `untested` and deliver the structural audit + concrete rewrite draft + retest checklist.
