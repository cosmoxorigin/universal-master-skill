"""Pinterest keyword research, buyer-intent clustering, seasonal radar & trending niche finder.

Standard library only. Offline-first; optional --live flag queries public autocomplete
endpoints politely (never bypasses anti-bot/CAPTCHA; falls back cleanly if unavailable).
Never fabricates search volumes or competition scores.
"""
import argparse
import csv
import json
import math
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import date
from decimal import Decimal

from locales import get_locale


INTENT_RULES = [
    ("planning_checklist", re.compile(r"\b(checklist|planner|template|plan|guide|roadmap|step by step|sheet|boq)\b|चेकलिस्ट|प्लानर|गाइड", re.I)),
    ("comparison", re.compile(r"\b(vs|versus|compare|comparison|difference|best|better|which)\b|तुलना|बनाम|कौन\s*सा", re.I)),
    ("cost_budget", re.compile(r"\b(cost|budget|price|estimate|quote|quotation|under|cheap|affordable|rate|kharch)\b|बजट|खर्च|कीमत|कोटेशन", re.I)),
    ("diy_howto", re.compile(r"\b(how to|diy|tips|mistakes|avoid|hacks|tutorial|kaise|karne|banao)\b|कैसे|गलतियां|टिप्स", re.I)),
    ("buying_ready", re.compile(r"\b(buy|shop|order|kit|service|contractor|consultant|near me|review|booking)\b|खरीदें|सर्विस", re.I)),
    ("visual_inspiration", re.compile(r"\b(ideas|design|decor|aesthetic|style|layout|minimal|modern|inspiration|lookbook)\b|डिज़ाइन|आइडिया", re.I)),
]

MODIFIERS = {
    "en": ["checklist", "ideas", "cost breakdown", "mistakes to avoid", "comparison", "budget guide", "step by step", "planner template"],
    "hi": ["चेकलिस्ट", "आइडिया", "बजट गाइड", "गलतियां", "तुलना", "टिप्स", "प्लानर"],
    "hinglish": ["checklist", "budget guide", "hidden costs", "mistakes", "compare kaise karein", "ideas", "step by step"],
}

# Pinterest 45-90 day seasonal lead-time calendar: keyed by target publish month (1..12)
SEASONAL_CALENDAR = {
    "IN": {
        1: [("Spring Home Refresh & Declutter", "Mar–Apr peak"), ("Summer Cooling & Balcony Prep", "Apr–May peak"), ("Financial Year-End Tax & Budget Checklists", "Mar peak")],
        2: [("Summer Interior & Heat-Proofing Tips", "Apr–May peak"), ("Holi Safe Decor & Clean-up Hacks", "Mar peak"), ("Summer Vacation & Kid Activity Planners", "May peak")],
        3: [("Pre-Monsoon Waterproofing & Roof Check", "Jun–Jul peak"), ("Summer Wardrobe & Skincare Checklists", "May–Jun peak"), ("College & Career Skill Roadmaps", "Jun peak")],
        4: [("Monsoon Home Maintenance & Dampness Fix", "Jul–Aug peak"), ("Back-to-School & Study Desk Organization", "Jun–Jul peak"), ("Indoor Plants & Humidity Care", "Jul peak")],
        5: [("Monsoon Renovation & Plumbing Checklists", "Jul–Aug peak"), ("Independence Day & Early Festive Prep", "Aug peak"), ("Fitness & Rainy-Season Meal Planners", "Jul–Aug peak")],
        6: [("Rakhi & Ganesh Chaturthi Decor/Gifting", "Aug–Sep peak"), ("Pre-Festive Painting & Renovation Quotes", "Sep–Oct peak"), ("Small Business Festive Campaign Planners", "Sep–Oct peak")],
        7: [("Navratri & Durga Puja Outfits / Decor", "Sep–Oct peak"), ("Diwali Home Makeover & Lighting Checklists", "Oct–Nov peak"), ("Festive Budget & Shopping Trackers", "Oct peak")],
        8: [("Diwali Deep Cleaning & Declutter Plans", "Oct–Nov peak"), ("Diwali Gift Hampers & DIY Crafts", "Oct–Nov peak"), ("Winter Wedding Planning & Trousseau Lists", "Nov–Dec peak")],
        9: [("Indian Wedding Decor, Outfits & Budgets", "Nov–Feb peak"), ("Winter Home Coziness & Layering Guides", "Dec–Jan peak"), ("Year-End Business Audit & Q1 Roadmaps", "Dec–Jan peak")],
        10: [("Christmas & New Year Hosting / Decor", "Dec peak"), ("New Year Goal, Habit & Budget Planners", "Jan peak"), ("Winter Travel & Packing Checklists", "Dec–Jan peak")],
        11: [("2027 Vision Board & Annual Life Planners", "Jan peak"), ("Republic Day & Winter Wedding Ideas", "Jan–Feb peak"), ("New-Year Fitness & Meal-Prep Systems", "Jan peak")],
        12: [("Valentine & Spring Gifting Ideas", "Feb–Mar peak"), ("Spring Renovation & Contractor BOQ Guides", "Feb–Apr peak"), ("Q1 Marketing & Content Calendar Systems", "Feb–Mar peak")],
    },
    "GLOBAL": {
        1: [("Spring Cleaning & Home Organization", "Mar–Apr peak"), ("Easter & Spring Crafts / Recipes", "Mar–Apr peak"), ("Garden & Patio Planning Layouts", "Apr–May peak")],
        2: [("Mother's Day Gifting & DIY Cards", "May peak"), ("Spring Wardrobe & Capsule Checklists", "Apr–May peak"), ("Wedding Season & Outdoor Event Planning", "May–Jun peak")],
        3: [("Summer Travel Packing & Itinerary Templates", "Jun–Jul peak"), ("Outdoor Living, Deck & Backyard Upgrades", "May–Jul peak"), ("Graduation & Father's Day Ideas", "Jun peak")],
        4: [("Back-to-School Supplies & Study Setups", "Jul–Aug peak"), ("Summer Entertaining & Quick Meal Plans", "Jun–Jul peak"), ("Mid-Year Financial & Goal Reset", "Jul peak")],
        5: [("Early Fall Decor & Cozy Interior Palettes", "Aug–Sep peak"), ("Back-to-College Dorm Organization", "Aug peak"), ("Q3–Q4 Ecommerce Promo Calendars", "Sep–Oct peak")],
        6: [("Halloween Costumes, DIY & Party Ideas", "Sep–Oct peak"), ("Autumn Capsule Wardrobe & Recipes", "Sep–Oct peak"), ("Small Business Black Friday Prep", "Oct–Nov peak")],
        7: [("Thanksgiving Hosting & Menu Checklists", "Oct–Nov peak"), ("Holiday Gift Guides by Budget Tier", "Nov–Dec peak"), ("Q4 Ad Creative & Funnel Checklists", "Nov peak")],
        8: [("Christmas Decor, Wrapping & DIY Gifts", "Nov–Dec peak"), ("Winter Home Maintenance & Energy Saving", "Nov–Jan peak"), ("Holiday Shipping & Sale Planners", "Nov–Dec peak")],
        9: [("New Year Goal, Habit & Financial Planners", "Dec–Jan peak"), ("Winter Comfort Food & Meal-Prep Guides", "Dec–Jan peak"), ("Annual Business Review Templates", "Dec–Jan peak")],
        10: [("January Reset: Declutter & Fitness Plans", "Jan peak"), ("Valentine's Day Gifting & DIY Ideas", "Feb peak"), ("Q1 Content & SEO Sprint Templates", "Jan–Feb peak")],
        11: [("Tax Season & Bookkeeping Checklists", "Feb–Apr peak"), ("Spring Home Renovation & Budget Guides", "Mar–Apr peak"), ("St. Patrick's & Early Spring Decor", "Mar peak")],
        12: [("Spring Travel & Weekend Escape Guides", "Mar–Apr peak"), ("Earth Day & Sustainable Living Swaps", "Apr peak"), ("Q2 Product Launch & Funnel Blueprints", "Mar–Apr peak")],
    },
}


def _nfc(text):
    return unicodedata.normalize("NFC", str(text).strip())


def _classify_intent(kw):
    for intent, rx in INTENT_RULES:
        if rx.search(kw):
            return intent
    return "discovery"


def _fetch_live_suggest(query, lang="en", timeout=6):
    params = urllib.parse.urlencode({"client": "firefox", "hl": lang, "q": query})
    url = f"https://suggestqueries.google.com/complete/search?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "universal-master-skill/2.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8", errors="replace"))
    if isinstance(data, list) and len(data) >= 2 and isinstance(data[1], list):
        return [_nfc(x) for x in data[1] if isinstance(x, str) and x.strip()]
    return []


def _load_external_keywords(path):
    kws = []
    if path.lower().endswith(".json"):
        with open(path, encoding="utf-8-sig") as f:
            raw = json.load(f)
        items = raw.get("keywords", raw) if isinstance(raw, dict) else raw
        for it in items:
            if isinstance(it, str) and it.strip():
                kws.append((_nfc(it), "observed_export"))
            elif isinstance(it, dict) and it.get("keyword"):
                kws.append((_nfc(it["keyword"]), "observed_export"))
    elif path.lower().endswith((".csv", ".tsv")):
        with open(path, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f, delimiter="\t" if path.lower().endswith(".tsv") else ",")
            for row in reader:
                val = row.get("keyword") or row.get("query") or row.get("term") or next(iter(row.values()), "")
                if val and str(val).strip():
                    kws.append((_nfc(val), "observed_export"))
    else:
        with open(path, encoding="utf-8-sig") as f:
            for line in f:
                if line.strip():
                    kws.append((_nfc(line), "observed_export"))
    return kws


def expand_keywords(seeds, locale="en", live=False, alphabet=False, from_file=None, max_keywords=80):
    loc_code, loc_cfg = get_locale(locale)
    hl = loc_cfg["html_lang"].split("-", 1)[0]
    collected = []  # (keyword, source)
    live_errors = []

    if from_file:
        collected.extend(_load_external_keywords(from_file))

    mods = MODIFIERS.get(loc_code, MODIFIERS["en"])
    for raw_seed in seeds:
        seed = _nfc(raw_seed)
        if not seed:
            continue
        collected.append((seed, "seed"))
        for m in mods:
            collected.append((f"{seed} {m}", "proposed_modifier"))
        if live:
            queries = [f"{seed} pinterest", f"{seed} ideas", f"{seed} checklist"]
            if alphabet:
                queries.extend(f"{seed} {ch}" for ch in "abcdefhmpst")
            for q in queries:
                try:
                    hits = _fetch_live_suggest(q, hl)
                    for h in hits:
                        cleaned = " ".join(re.sub(r"\bpinterest\b", "", h, flags=re.I).split())
                        if cleaned:
                            collected.append((cleaned, "live_autocomplete"))
                    time.sleep(0.15)
                except Exception as exc:
                    live_errors.append(f"{q}: {exc}")
                    break

    # Deduplicate preserving best evidence tier (observed_export > live_autocomplete > seed > proposed_modifier)
    rank = {"observed_export": 0, "live_autocomplete": 1, "seed": 2, "proposed_modifier": 3}
    best = {}
    for kw, src in collected:
        norm = " ".join(kw.split()).casefold()
        if not norm:
            continue
        if norm not in best or rank[src] < rank[best[norm][1]]:
            best[norm] = (kw, src)

    entries = []
    clusters = defaultdict(list)
    for kw, src in sorted(best.values(), key=lambda x: (rank[x[1]], len(x[0]), x[0].casefold()))[:max_keywords]:
        intent = _classify_intent(kw)
        rec = {"keyword": kw, "intent": intent, "source": src}
        entries.append(rec)
        clusters[intent].append(kw)

    # Auto-build Board Architecture + ready Pin title seeds
    primary_seed = _nfc(seeds[0]) if seeds else (entries[0]["keyword"] if entries else "Topic")
    board_names = {
        "planning_checklist": f"{primary_seed.title()} Checklists & Planners",
        "cost_budget": f"{primary_seed.title()} Budget & Cost Guides",
        "comparison": f"{primary_seed.title()} Comparisons & Scope",
        "diy_howto": f"{primary_seed.title()} Tips & Mistakes to Avoid",
        "visual_inspiration": f"{primary_seed.title()} Design & Ideas",
        "buying_ready": f"{primary_seed.title()} Buyer Guides",
        "discovery": f"{primary_seed.title()} Essentials",
    }
    hooks = loc_cfg.get("hooks", {})
    boards = []
    pin_ideas = []
    for intent, kw_list in sorted(clusters.items(), key=lambda kv: -len(kv[1])):
        b_name = board_names.get(intent, primary_seed.title())[:50]
        boards.append({
            "name": b_name,
            "intent": intent,
            "primary_keywords": kw_list[:6],
        })
        top_kw = kw_list[0]
        hook_key = (
            "checklist" if intent == "planning_checklist"
            else "comparison" if intent == "comparison"
            else "mistake" if intent in ("cost_budget", "diy_howto")
            else "decision"
        )
        tpl = hooks.get(hook_key, "{topic} checklist ({n} items)")
        title = tpl.format(topic=top_kw, n=5, a="Option A", b="Option B", constraint="budget")[:100]
        pin_ideas.append({
            "niche": primary_seed,
            "board": b_name,
            "intent": intent,
            "hook_pattern": hook_key,
            "template": "comparison" if intent == "comparison" else "checklist",
            "title_draft": title,
            "keywords": kw_list[:5],
            "locale": loc_code,
            "channel": "pinterest",
            "status": "hypothesis",
        })

    return {
        "seeds": [_nfc(s) for s in seeds],
        "locale": loc_code,
        "live_queried": bool(live),
        "live_errors": live_errors,
        "keyword_count": len(entries),
        "keywords": entries,
        "boards": boards,
        "pin_ideas": pin_ideas,
        "note": "No search volume is fabricated. live_autocomplete and proposed_modifier terms are hypotheses until validated with Pinterest Trends or observed Pin impressions.",
    }


def _to_dec(v):
    x = Decimal(str(v))
    if not x.is_finite() or x < 0:
        raise ValueError("Trend points must be finite nonnegative numbers")
    return x


def score_niches(niche_doc, as_of=None, locale="en"):
    today = date.fromisoformat(as_of) if as_of else date.today()
    loc_code, loc_cfg = get_locale(locale)
    hooks = loc_cfg.get("hooks", {})
    items = niche_doc.get("niches", niche_doc) if isinstance(niche_doc, dict) else niche_doc
    if not isinstance(items, list) or not items:
        raise ValueError("Supply a non-empty niches array")

    ranked = []
    for raw in items:
        name = _nfc(raw["niche"])
        source = str(raw.get("source", "unspecified")).strip()
        pts = [(date.fromisoformat(p[0]), _to_dec(p[1])) for p in raw.get("points", [])]
        if not pts:
            raise ValueError(f"Niche {name!r} requires at least one [ISO_date, value] point")
        pts.sort(key=lambda x: x[0])
        if any(d > today for d, _ in pts):
            raise ValueError(f"Niche {name!r} has future date beyond as_of {today.isoformat()}")

        vals = [v for _, v in pts]
        latest = vals[-1]
        if len(vals) == 1:
            signal = "baseline_only"
            velocity_pct = None
            momentum_score = 0.2
        else:
            prev = vals[-2]
            delta = latest - prev
            velocity_pct = round(float(delta / prev * 100), 2) if prev > 0 else None
            if len(vals) >= 3 and vals[-3] < prev < latest:
                signal = "sustained_uptrend"
                momentum_score = 1.0 + min(1.0, (velocity_pct or 50.0) / 100.0)
            elif len(vals) >= 3 and prev > vals[-3] and latest <= vals[-3]:
                signal = "spike_reversed"
                momentum_score = 0.05
            elif len(vals) >= 3 and vals[-3] > prev > latest:
                signal = "sustained_decline"
                momentum_score = 0.0
            elif latest > prev:
                signal = "rising"
                momentum_score = 0.65 + min(0.5, (velocity_pct or 25.0) / 150.0)
            elif latest < prev:
                signal = "cooling"
                momentum_score = 0.15
            else:
                signal = "flat"
                momentum_score = 0.3

        # Commercial buyer intent density from supplied sample keywords
        sample_kws = [_nfc(k) for k in raw.get("keywords", [])]
        high_intent_hits = sum(1 for k in sample_kws if _classify_intent(k) in ("planning_checklist", "comparison", "cost_budget", "buying_ready"))
        intent_ratio = round(high_intent_hits / len(sample_kws), 2) if sample_kws else None

        # Optional observed competition/supply (never fabricated!)
        supply = raw.get("observed_pin_supply")
        if supply is not None:
            supply = int(supply)
            supply_factor = 1.0 / (1.0 + math.log10(max(1, supply)) / 4.0)
            competition_label = "low" if supply < 500 else "medium" if supply < 5000 else "high"
        else:
            supply_factor = 0.75
            competition_label = "unknown"

        composite = round(momentum_score * (0.6 + 0.4 * (intent_ratio if intent_ratio is not None else 0.5)) * supply_factor, 4)

        if signal in ("sustained_uptrend", "rising"):
            recommendation = "BUILD_BOARD_AND_TEST_5_PINS"
        elif signal == "spike_reversed":
            recommendation = "HOLD_SPIKE_REVERSED"
        elif signal == "sustained_decline":
            recommendation = "AVOID_OR_EVERGREEN_ONLY"
        elif signal == "baseline_only":
            recommendation = "COLLECT_NEXT_WINDOW_BEFORE_SCALING"
        else:
            recommendation = "SMALL_EVERGREEN_TEST"

        angles = [
            {"hook_pattern": "checklist", "template": "checklist", "title_draft": hooks.get("checklist", "{topic} checklist").format(topic=name, n=5, a="A", b="B", constraint="budget")[:100]},
            {"hook_pattern": "mistake", "template": "carousel-slide", "title_draft": hooks.get("mistake", "{topic} mistakes").format(topic=name, n=3, a="A", b="B", constraint="budget")[:100]},
            {"hook_pattern": "comparison", "template": "comparison", "title_draft": hooks.get("comparison", "{a} vs {b}").format(topic=name, n=3, a=f"{name} Basic", b=f"{name} Complete", constraint="budget")[:100]},
        ]

        ranked.append({
            "niche": name,
            "source": source,
            "signal": signal,
            "last_end": pts[-1][0].isoformat(),
            "windows": len(pts),
            "latest_value": str(latest),
            "velocity_pct": velocity_pct,
            "buyer_intent_ratio": intent_ratio,
            "competition": competition_label,
            "opportunity_index": composite,
            "recommendation": recommendation,
            "suggested_board": f"{name.title()} Guides & Checklists"[:50],
            "keywords": sample_kws,
            "pin_angles": angles,
        })

    ranked.sort(key=lambda r: (-r["opportunity_index"], r["niche"].casefold()))
    return {
        "as_of": today.isoformat(),
        "locale": loc_code,
        "niche_count": len(ranked),
        "niches": ranked,
        "note": "opportunity_index ranks supplied dated observations only. Unknown competition is never fabricated; verify on live Pinterest search before committing creative volume.",
    }


def seasonal_radar(month, market="IN"):
    m = int(month)
    if not 1 <= m <= 12:
        raise ValueError("month must be 1..12")
    mkt = "IN" if market.strip().upper() == "IN" else "GLOBAL"
    entries = SEASONAL_CALENDAR[mkt][m]
    return {
        "publish_month": m,
        "market": mkt,
        "lead_time_rule": "Publish fresh Pinterest Pins 45-90 days ahead of seasonal demand peak.",
        "publish_now_niches": [{"niche": n, "expected_peak": pk} for n, pk in entries],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_kw = sub.add_parser("keywords", help="Expand & cluster Pinterest keywords into buyer-intent boards and Pin drafts")
    p_kw.add_argument("--seed", action="append", default=[], help="Seed keyword/topic (repeatable)")
    p_kw.add_argument("--from-file", help="Optional CSV/TSV/JSON/TXT keyword export file")
    p_kw.add_argument("--locale", default="en", help="Locale code from assets/locales.json")
    p_kw.add_argument("--live", action="store_true", help="Also query public Google Suggest autocomplete")
    p_kw.add_argument("--alphabet", action="store_true", help="With --live, also probe a..z prefix suggestions")
    p_kw.add_argument("--max-keywords", type=int, default=80)
    p_kw.add_argument("--out", help="Optional output JSON path")

    p_ni = sub.add_parser("niches", help="Rank candidate trending niches from dated trend observations")
    p_ni.add_argument("niches_json", help="Path to niches trend JSON")
    p_ni.add_argument("--as-of", help="ISO date YYYY-MM-DD")
    p_ni.add_argument("--locale", default="en")
    p_ni.add_argument("--out", help="Optional output JSON path")

    p_se = sub.add_parser("seasonal", help="Show Pinterest niches entering the 45-90 day publish window for a month")
    p_se.add_argument("--month", type=int, default=date.today().month)
    p_se.add_argument("--market", default="IN", help="IN or GLOBAL")

    args = parser.parse_args()
    try:
        if args.cmd == "keywords":
            if not args.seed and not args.from_file:
                parser.error("Supply at least one --seed or --from-file")
            res = expand_keywords(args.seed, args.locale, args.live, args.alphabet, args.from_file, args.max_keywords)
        elif args.cmd == "niches":
            with open(args.niches_json, encoding="utf-8-sig") as f:
                doc = json.load(f)
            res = score_niches(doc, args.as_of, args.locale)
        else:
            res = seasonal_radar(args.month, args.market)

        rendered = json.dumps(res, indent=2, ensure_ascii=False)
        if getattr(args, "out", None):
            os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
            with open(args.out, "w", encoding="utf-8") as f:
                f.write(rendered + "\n")
            print(json.dumps({"written": args.out}, indent=2))
        else:
            print(rendered)
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as err:
        sys.exit("Pinterest intel error: " + str(err))


if __name__ == "__main__":
    main()
