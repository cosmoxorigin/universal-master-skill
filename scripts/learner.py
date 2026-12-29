"""Self-learning Idea Memory & Explore/Exploit Optimizer (Beta-Binomial + UCB1).

Stores brand-isolated ideas, learns empirically from observed Pin/campaign outcomes,
promotes proven hook patterns/templates/niches, detects fatigue, retires losers, and
generates the next 70/30 exploit/explore batch ready for campaign.py & pinterest_csv.py.
Standard library only.
"""
import argparse
import csv
import hashlib
import json
import math
import os
import re
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from campaign import slug
from locales import get_locale


HOOK_DETECT = [
    ("checklist", re.compile(r"\b(checklist|point|items|verify|steps|planner)\b|चेकलिस्ट|बातें|जाँचें", re.I)),
    ("comparison", re.compile(r"\b(vs|versus|compare|difference|side by side)\b|बनाम|तुलना", re.I)),
    ("mistake", re.compile(r"\b(mistake|hidden|miss|avoid|cost|mehnga|sasta)\b|गलतियां|खर्च|छूट", re.I)),
    ("local_proof", re.compile(r"\b(local|city|project|site|client|lesson)\b", re.I)),
    ("question", re.compile(r"\?|\b(why|how|what|kyun|kaise|kya)\b|क्यों|कैसे|क्या", re.I)),
]


def _fp(brand_id, channel, niche, title):
    raw = f"{brand_id}|{channel}|{niche}|{' '.join(title.split()).casefold()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:14]


def _detect_hook(text):
    for name, rx in HOOK_DETECT:
        if rx.search(text or ""):
            return name
    return "decision"


def _read_memory(path):
    if not os.path.isfile(path):
        return []
    rows = []
    with open(path, encoding="utf-8-sig") as f:
        for i, line in enumerate(f, 1):
            s = line.strip()
            if not s:
                continue
            try:
                rows.append(json.loads(s))
            except json.JSONDecodeError as e:
                raise ValueError(f"Corrupt memory JSONL at line {i}: {e}")
    return rows


def _append_rows(path, rows):
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def _enforce_brand(existing, brand_id):
    for row in existing:
        if row.get("brand_id") and row["brand_id"] != brand_id:
            raise ValueError(f"Brand isolation error: memory belongs to {row['brand_id']!r}, refusing {brand_id!r}")


def add_ideas(memory_path, brand_id, source_doc, allow_synthetic=False):
    brand_slug = slug(brand_id)
    if isinstance(source_doc, dict) and source_doc.get("_synthetic") is True and not allow_synthetic:
        raise ValueError("Refusing _synthetic input into live memory (pass --allow-synthetic for tests)")

    existing = _read_memory(memory_path)
    _enforce_brand(existing, brand_slug)
    known_ids = {r.get("idea_id") for r in existing if r.get("kind") == "idea"}

    # Normalize multiple compatible input shapes:
    # 1) pinterest_intel.py keywords output (pin_ideas)
    # 2) pinterest_intel.py niches output (niches[].pin_angles)
    # 3) Plain ideas array or {"ideas": [...]}
    raw_items = []
    if isinstance(source_doc, list):
        raw_items = source_doc
    elif isinstance(source_doc, dict):
        if "pin_ideas" in source_doc:
            raw_items.extend(source_doc["pin_ideas"])
        if "niches" in source_doc and isinstance(source_doc["niches"], list):
            for n in source_doc["niches"]:
                n_name = n.get("niche", "general")
                b_name = n.get("suggested_board", "")
                kws = n.get("keywords", [])
                for ang in n.get("pin_angles", []):
                    raw_items.append({
                        "niche": n_name,
                        "board": b_name,
                        "channel": "pinterest",
                        "hook_pattern": ang.get("hook_pattern"),
                        "template": ang.get("template", "checklist"),
                        "title_draft": ang.get("title_draft", ""),
                        "keywords": kws[:5],
                        "locale": source_doc.get("locale", "en"),
                        "source": f"niche_intel:{n.get('signal', 'observed')}",
                    })
        if "ideas" in source_doc:
            raw_items.extend(source_doc["ideas"])

    if not raw_items:
        raise ValueError("No ideas found in input JSON")

    to_write = []
    skipped = 0
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for item in raw_items:
        title = str(item.get("title_draft") or item.get("title") or item.get("hook") or "").strip()
        if not title:
            continue
        ch = slug(item.get("channel", "pinterest"))
        niche = str(item.get("niche", "general")).strip()
        iid = item.get("idea_id") or ("idea_" + _fp(brand_slug, ch, niche, title))
        if iid in known_ids:
            skipped += 1
            continue
        known_ids.add(iid)
        to_write.append({
            "kind": "idea",
            "recorded_at": now,
            "brand_id": brand_slug,
            "idea_id": iid,
            "channel": ch,
            "niche": niche,
            "board": str(item.get("board", "")).strip(),
            "hook_pattern": str(item.get("hook_pattern") or _detect_hook(title)).strip().lower(),
            "template": str(item.get("template") or "checklist").strip().lower(),
            "locale": str(item.get("locale", "en")).strip().lower(),
            "title_draft": title,
            "keywords": item.get("keywords", []),
            "source": str(item.get("source", "manual")).strip(),
            "status": "hypothesis",
        })

    _append_rows(memory_path, to_write)
    return {
        "brand_id": brand_slug,
        "added": len(to_write),
        "duplicates_skipped": skipped,
        "total_ideas": len(known_ids),
    }


def _compute_outcome_success(obs):
    """Evaluate an observed outcome against clear, deterministic thresholds.
    Returns (is_success: bool, score: float, reason: str)."""
    wins = int(obs.get("wins", 0) or 0)
    qual = int(obs.get("qualified_leads", obs.get("qualified", 0)) or 0)
    clicks = int(obs.get("clicks", 0) or 0)
    saves = int(obs.get("saves", 0) or 0)
    imps = int(obs.get("impressions", 0) or 0)
    rev = Decimal(str(obs.get("revenue", 0) or 0))
    spend = Decimal(str(obs.get("spend", 0) or 0))

    if wins > 0 and (spend == 0 or (spend > 0 and rev >= spend * Decimal("2"))):
        return True, 1.0, f"won_deals({wins})_rev({rev})"
    if qual > 0:
        return True, 0.85, f"qualified_leads({qual})"
    if imps >= 100:
        save_rate = saves / imps
        ctr = clicks / imps
        if save_rate >= 0.02 or ctr >= 0.015:
            return True, min(0.8, 0.4 + save_rate * 8 + ctr * 10), f"strong_engagement(save={save_rate:.3f},ctr={ctr:.3f})"
        return False, max(0.0, save_rate * 5 + ctr * 5), f"weak_engagement(save={save_rate:.3f},ctr={ctr:.3f})"
    if saves >= 5 or clicks >= 10:
        return True, 0.65, f"early_traction(saves={saves},clicks={clicks})"
    return False, 0.1, "insufficient_conversion_or_engagement"


def record_outcomes(memory_path, brand_id, outcomes_doc, allow_synthetic=False):
    brand_slug = slug(brand_id)
    if isinstance(outcomes_doc, dict) and outcomes_doc.get("_synthetic") is True and not allow_synthetic:
        raise ValueError("Refusing _synthetic outcomes into live memory (pass --allow-synthetic for tests)")

    existing = _read_memory(memory_path)
    _enforce_brand(existing, brand_slug)
    ideas_by_id = {r["idea_id"]: r for r in existing if r.get("kind") == "idea"}

    rows = outcomes_doc.get("outcomes", outcomes_doc) if isinstance(outcomes_doc, dict) else outcomes_doc
    if not isinstance(rows, list) or not rows:
        raise ValueError("Supply a non-empty outcomes array")

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    written = []
    for obs in rows:
        if obs.get("partial") is True:
            continue
        iid = obs.get("idea_id") or obs.get("asset_id") or ""
        linked = ideas_by_id.get(iid, {})
        ch = slug(obs.get("channel") or linked.get("channel") or "pinterest")
        niche = str(obs.get("niche") or linked.get("niche") or "general").strip()
        hook = str(obs.get("hook_pattern") or linked.get("hook_pattern") or _detect_hook(obs.get("title", ""))).strip().lower()
        tpl = str(obs.get("template") or linked.get("template") or "checklist").strip().lower()
        loc = str(obs.get("locale") or linked.get("locale") or "en").strip().lower()
        ok, score, reason = _compute_outcome_success(obs)
        written.append({
            "kind": "outcome",
            "recorded_at": now,
            "observed_on": str(obs.get("observed_on") or date.today().isoformat()),
            "brand_id": brand_slug,
            "idea_id": iid or None,
            "channel": ch,
            "niche": niche,
            "hook_pattern": hook,
            "template": tpl,
            "locale": loc,
            "success": ok,
            "score": round(score, 4),
            "reason": reason,
            "metrics": {
                "impressions": int(obs.get("impressions", 0) or 0),
                "saves": int(obs.get("saves", 0) or 0),
                "clicks": int(obs.get("clicks", 0) or 0),
                "qualified_leads": int(obs.get("qualified_leads", obs.get("qualified", 0)) or 0),
                "wins": int(obs.get("wins", 0) or 0),
                "revenue": str(obs.get("revenue", 0) or 0),
                "spend": str(obs.get("spend", 0) or 0),
            },
        })

    _append_rows(memory_path, written)
    return {
        "brand_id": brand_slug,
        "outcomes_learned": len(written),
        "wins_recorded": sum(1 for w in written if w["success"]),
        "losses_recorded": sum(1 for w in written if not w["success"]),
    }


def _aggregate_priors(rows):
    ideas = {}
    outcomes = []
    for r in rows:
        if r.get("kind") == "idea":
            ideas[r["idea_id"]] = dict(r)
        elif r.get("kind") == "outcome":
            outcomes.append(r)

    total_obs = len(outcomes)
    # Beta(1,1) uniform prior + UCB1 exploration bonus
    def score_dim(key_fn):
        stats = defaultdict(lambda: {"trials": 0, "successes": 0, "scores": []})
        for o in outcomes:
            k = key_fn(o)
            if not k:
                continue
            stats[k]["trials"] += 1
            stats[k]["successes"] += int(bool(o.get("success")))
            stats[k]["scores"].append(float(o.get("score", 0.0)))
        out = {}
        for k, s in stats.items():
            n, w = s["trials"], s["successes"]
            post_mean = (1.0 + w) / (2.0 + n)
            ucb = post_mean + math.sqrt(2.0 * math.log(total_obs + 2.0) / (n + 1.0)) * 0.35
            fatigued = len(s["scores"]) >= 3 and s["scores"][-3] > s["scores"][-2] > s["scores"][-1]
            status = "retired" if (n >= 3 and w == 0) else ("fatigued" if fatigued else ("winner" if (n >= 2 and post_mean >= 0.65) else "learning"))
            out[k] = {
                "trials": n,
                "successes": w,
                "posterior_win_rate": round(post_mean, 3),
                "ucb_score": round(ucb, 3),
                "status": status,
            }
        return dict(sorted(out.items(), key=lambda kv: (-kv[1]["posterior_win_rate"], -kv[1]["trials"], kv[0])))

    by_hook = score_dim(lambda o: o.get("hook_pattern"))
    by_template = score_dim(lambda o: o.get("template"))
    by_niche = score_dim(lambda o: o.get("niche"))
    by_channel = score_dim(lambda o: o.get("channel"))

    # Per-idea outcome history to mark idea status
    idea_outcomes = defaultdict(list)
    for o in outcomes:
        if o.get("idea_id"):
            idea_outcomes[o["idea_id"]].append(o)

    for iid, idea in ideas.items():
        hist = idea_outcomes.get(iid, [])
        if not hist:
            idea["status"] = "hypothesis"
        else:
            wins = sum(1 for h in hist if h.get("success"))
            scores = [float(h.get("score", 0.0)) for h in hist]
            if len(hist) >= 2 and wins == 0:
                idea["status"] = "retired"
            elif len(scores) >= 3 and scores[-3] > scores[-2] > scores[-1]:
                idea["status"] = "fatigued"
            elif wins > 0:
                idea["status"] = "winner"
            else:
                idea["status"] = "tested_weak"

    rules = []
    if by_hook:
        top_h = next(iter(by_hook.items()))
        if top_h[1]["trials"] >= 2:
            rules.append(f"Top hook pattern: '{top_h[0]}' (posterior win rate {int(top_h[1]['posterior_win_rate']*100)}% over {top_h[1]['trials']} runs).")
    if by_template:
        top_t = next(iter(by_template.items()))
        if top_t[1]["trials"] >= 2:
            rules.append(f"Top visual template: '{top_t[0]}' (posterior win rate {int(top_t[1]['posterior_win_rate']*100)}% over {top_t[1]['trials']} runs).")
    retired_hooks = [k for k, v in by_hook.items() if v["status"] == "retired"]
    if retired_hooks:
        rules.append("Avoid repeating retired hook patterns until angle is reworked: " + ", ".join(retired_hooks))

    return {
        "ideas": ideas,
        "total_outcomes": total_obs,
        "by_hook": by_hook,
        "by_template": by_template,
        "by_niche": by_niche,
        "by_channel": by_channel,
        "learned_rules": rules,
    }


def summarize_memory(memory_path):
    rows = _read_memory(memory_path)
    if not rows:
        return {"brand_id": None, "total_ideas": 0, "total_outcomes": 0, "learned_rules": []}
    brand_id = rows[0].get("brand_id")
    agg = _aggregate_priors(rows)
    status_counts = defaultdict(int)
    for idea in agg["ideas"].values():
        status_counts[idea["status"]] += 1
    return {
        "brand_id": brand_id,
        "total_ideas": len(agg["ideas"]),
        "idea_statuses": dict(status_counts),
        "total_outcomes": agg["total_outcomes"],
        "by_hook": agg["by_hook"],
        "by_template": agg["by_template"],
        "by_niche": agg["by_niche"],
        "by_channel": agg["by_channel"],
        "learned_rules": agg["learned_rules"],
    }


def suggest_next_batch(memory_path, count=6, channel="pinterest", explore_ratio=0.30,
                       destination_url="https://example.com/", start_date=None, campaign_id=None):
    rows = _read_memory(memory_path)
    if not rows:
        raise ValueError("Memory file is empty; add ideas first via add-ideas")
    brand_id = rows[0].get("brand_id")
    agg = _aggregate_priors(rows)
    ch_slug = slug(channel)
    n_explore = max(1, int(round(count * explore_ratio))) if count >= 2 else 0
    n_exploit = count - n_explore

    by_hook = agg["by_hook"]
    by_tpl = agg["by_template"]
    by_niche = agg["by_niche"]

    # Score every non-retired idea for exploit vs explore
    candidates = [i for i in agg["ideas"].values() if i["status"] != "retired" and i["channel"] == ch_slug]
    if not candidates:
        candidates = [i for i in agg["ideas"].values() if i["status"] != "retired"]

    def exploit_score(idea):
        h = by_hook.get(idea["hook_pattern"], {}).get("posterior_win_rate", 0.5)
        t = by_tpl.get(idea["template"], {}).get("posterior_win_rate", 0.5)
        n = by_niche.get(idea["niche"], {}).get("posterior_win_rate", 0.5)
        penalty = 0.7 if idea["status"] == "fatigued" else 1.0
        return round(((h + t + n) / 3.0) * penalty, 4)

    def explore_score(idea):
        h = by_hook.get(idea["hook_pattern"], {}).get("ucb_score", 0.85)
        t = by_tpl.get(idea["template"], {}).get("ucb_score", 0.85)
        n = by_niche.get(idea["niche"], {}).get("ucb_score", 0.85)
        untested_bonus = 0.25 if idea["status"] == "hypothesis" else 0.0
        return round(((h + t + n) / 3.0) + untested_bonus, 4)

    chosen = []
    used_ids = set()

    # 1) Exploit proven winners (with anti-fatigue rotation if already tested)
    for idea in sorted(candidates, key=lambda x: (-exploit_score(x), x["idea_id"])):
        if len(chosen) >= n_exploit:
            break
        used_ids.add(idea["idea_id"])
        rec = dict(idea)
        rec["selection_mode"] = "exploit_proven_pattern"
        rec["selection_score"] = exploit_score(idea)
        if idea["status"] in ("winner", "fatigued"):
            # Suggest fresh template twist to avoid reposting identical creative
            alt_tpl = "comparison" if idea["template"] == "checklist" else "checklist"
            rec["fresh_variation_note"] = f"Rotate visual template to '{alt_tpl}' & refresh title hook before republishing."
        chosen.append(rec)

    # 2) Explore high-UCB / untested hypotheses
    for idea in sorted(candidates, key=lambda x: (-explore_score(x), x["idea_id"])):
        if len(chosen) >= count:
            break
        if idea["idea_id"] in used_ids:
            continue
        used_ids.add(idea["idea_id"])
        rec = dict(idea)
        rec["selection_mode"] = "explore_untested_or_ucb"
        rec["selection_score"] = explore_score(idea)
        chosen.append(rec)

    # Build ready-to-validate Pinterest Pins draft batch (with 7-day spacing on same URL)
    start = date.fromisoformat(start_date) if start_date else (date.today() + timedelta(days=1))
    camp = slug(campaign_id or f"learned_{start.strftime('%Y_%m')}")
    pins = []
    for idx, item in enumerate(chosen):
        pub_dt = start + timedelta(days=idx * 7)
        loc_code, loc_cfg = get_locale(item.get("locale", "en"))
        cta = loc_cfg.get("labels", {}).get("cta", "Save & Learn More")
        pins.append({
            "id": f"auto_{item['idea_id']}_v1",
            "title": item["title_draft"][:100],
            "description": f"{item['title_draft']} — {cta}".strip()[:500],
            "board": item.get("board") or f"{item['niche'].title()} Guides",
            "media_url": "",
            "link": destination_url,
            "publish_date": f"{pub_dt.isoformat()}T14:30:00Z",
            "keywords": item.get("keywords", [])[:5],
            "_selection_mode": item["selection_mode"],
            "_template": item["template"],
            "_hook_pattern": item["hook_pattern"],
        })

    return {
        "brand_id": brand_id,
        "campaign_id": camp,
        "channel": ch_slug,
        "policy": f"{int(round((1-explore_ratio)*100))}% exploit / {int(round(explore_ratio*100))}% explore (UCB1)",
        "learned_rules": agg["learned_rules"],
        "recommendations": chosen,
        "pinterest_draft_batch": {"campaign_id": camp, "pins": pins},
        "note": "Draft recommendations only. Add verified media_url, review copy/claims, and validate with pinterest_csv.py before publishing.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("add-ideas", help="Store ideas/keywords/niches in brand-isolated memory")
    p_add.add_argument("--memory", required=True)
    p_add.add_argument("--brand", required=True)
    p_add.add_argument("--input", required=True, help="JSON from pinterest_intel.py or custom ideas JSON")
    p_add.add_argument("--allow-synthetic", action="store_true")

    p_lrn = sub.add_parser("learn", help="Update Beta-Binomial priors from observed outcomes JSON")
    p_lrn.add_argument("--memory", required=True)
    p_lrn.add_argument("--brand", required=True)
    p_lrn.add_argument("--outcomes", required=True, help="Observed outcomes JSON path")
    p_lrn.add_argument("--allow-synthetic", action="store_true")

    p_sug = sub.add_parser("suggest", help="Generate next 70/30 exploit/explore batch from learned memory")
    p_sug.add_argument("--memory", required=True)
    p_sug.add_argument("--count", type=int, default=6)
    p_sug.add_argument("--channel", default="pinterest")
    p_sug.add_argument("--explore-ratio", type=float, default=0.30)
    p_sug.add_argument("--destination-url", default="https://example.com/")
    p_sug.add_argument("--start-date", help="ISO start date YYYY-MM-DD")
    p_sug.add_argument("--campaign-id", help="Optional campaign_id")
    p_sug.add_argument("--pins-out", help="Optional path to write pinterest_csv.py-compatible draft JSON")

    p_sum = sub.add_parser("summary", help="Show learned rules, winners, retired patterns & memory stats")
    p_sum.add_argument("--memory", required=True)

    args = parser.parse_args()
    try:
        if args.cmd == "add-ideas":
            with open(args.input, encoding="utf-8-sig") as f:
                doc = json.load(f)
            res = add_ideas(args.memory, args.brand, doc, args.allow_synthetic)
        elif args.cmd == "learn":
            with open(args.outcomes, encoding="utf-8-sig") as f:
                doc = json.load(f)
            res = record_outcomes(args.memory, args.brand, doc, args.allow_synthetic)
        elif args.cmd == "suggest":
            res = suggest_next_batch(
                args.memory, args.count, args.channel, args.explore_ratio,
                args.destination_url, args.start_date, args.campaign_id,
            )
            if args.pins_out:
                os.makedirs(os.path.dirname(os.path.abspath(args.pins_out)), exist_ok=True)
                with open(args.pins_out, "w", encoding="utf-8") as f:
                    json.dump(res["pinterest_draft_batch"], f, indent=2, ensure_ascii=False)
                res["pins_written"] = args.pins_out
        else:
            res = summarize_memory(args.memory)
        print(json.dumps(res, indent=2, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as err:
        sys.exit("Learner error: " + str(err))


if __name__ == "__main__":
    main()
