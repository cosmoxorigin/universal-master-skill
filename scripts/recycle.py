"""Winner-recycling and remediation queue generator from growth.py output.

Reads observed growth.py JSON (never invents metrics), identifies verified winning
channels (excluding partial/conflicting data), generates 3 fresh cross-platform
remix drafts per winner, and emits concrete remediation and trend follow-up tasks.
Standard library only.
"""
import argparse
import json
import os
import sys
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from campaign import add_utm, slug


REMIX_SLOTS = [
    ("pinterest", "fresh_pin", "Convert winning proof into a saveable 2:3 checklist Pin."),
    ("instagram", "carousel", "Break the winning point into a 5-slide visual carousel with a clear takeaway."),
    ("linkedin", "decision_brief", "Reframe the winning insight as a B2B trade-off brief with constraints."),
    ("youtube", "short_demo", "Show the winning angle visually in a 30–60s walkthrough."),
]


def _dec(val):
    if val is None:
        return None
    return Decimal(str(val))


def build_recycle_plan(report, campaign_id=None, start_date=None, tz_name="Asia/Kolkata", destination_url=None):
    brand_id = slug(report["brand"])
    as_of = date.fromisoformat(report["as_of"])
    start = date.fromisoformat(start_date) if start_date else as_of + timedelta(days=1)
    tz = ZoneInfo(tz_name)
    camp = slug(campaign_id or f"recycle_{start.strftime('%Y_%m')}")

    winners = []
    recycle_queue = []
    remediation = []
    trend_actions = []

    sales = report.get("sales", {})
    partial = bool(sales.get("partial", False))
    excluded_leads = set(sales.get("excluded_leads", []))
    channels = sales.get("channels", {})

    for ch, stats in sorted(channels.items()):
        if ch in ("unknown", "") or not isinstance(stats, dict):
            continue
        roas = _dec(stats.get("roas"))
        be_roas = _dec(stats.get("breakeven_roas"))
        rev = _dec(stats.get("revenue", 0)) or Decimal(0)
        wins = int(stats.get("wins", 0))
        q = int(stats.get("qualified", 0))
        cpql = _dec(stats.get("cost_per_qualified"))

        # Only promote channels with clean observed performance (never partial/unattributed).
        is_winner = False
        reason = None
        if not partial and wins > 0:
            if roas is not None and be_roas is not None and roas >= be_roas:
                is_winner = True
                reason = f"roas_{roas}_gte_breakeven_{be_roas}"
            elif roas is not None and be_roas is None and roas >= Decimal(2):
                is_winner = True
                reason = f"roas_{roas}_with_{wins}_wins"
            elif roas is None and rev > 0 and q > 0:
                is_winner = True
                reason = f"positive_revenue_{rev}_from_{wins}_wins"

        if is_winner:
            winners.append({
                "channel": ch,
                "reason": reason,
                "wins": wins,
                "revenue": str(rev),
                "roas": None if roas is None else str(roas),
                "cost_per_qualified": None if cpql is None else str(cpql),
            })
            # Pick 3 distinct remix targets (always keep Pinterest first when not source, plus cross-channel reach).
            targets = [slot for slot in REMIX_SLOTS if slot[0] != ch][:3]
            for offset, (t_ch, fmt, brief) in enumerate(targets, 1):
                day = start + timedelta(days=offset * 2)
                asset_id = f"recycle_{slug(ch)}_to_{t_ch}_v1"
                tracked = None
                if destination_url:
                    tracked = add_utm(destination_url, t_ch, "organic", camp, asset_id)
                recycle_queue.append({
                    "idempotency_key": f"{brand_id}:{camp}:{t_ch}:{asset_id}",
                    "brand_id": brand_id,
                    "campaign_id": camp,
                    "source_winner_channel": ch,
                    "channel": t_ch,
                    "account": "unverified",
                    "asset_id": asset_id,
                    "version": "v1",
                    "format": fmt,
                    "hook": f"[DRAFT] Adapt winning {ch} angle ({reason})",
                    "copy": brief,
                    "cta": "",
                    "board": "",
                    "keywords": [],
                    "destination_url": destination_url or "",
                    "tracked_url": tracked or "",
                    "scheduled_local": datetime.combine(day, time(19, 0), tzinfo=tz).isoformat(),
                    "timezone": tz_name,
                    "owner": "growth_lead",
                    "approval": "pending",
                    "state": "draft",
                    "external_id": None,
                })
        elif partial or excluded_leads:
            remediation.append({
                "type": "data_hygiene",
                "target": ch,
                "priority": "1-fix",
                "action": "Reconcile excluded/conflicting CRM leads before scaling spend or declaring a winner.",
                "evidence": f"partial={partial}, excluded_leads={sorted(excluded_leads)}",
            })

    # Asset remediation tasks straight from content_qa/growth output.
    for asset in report.get("assets", []):
        aid = asset.get("id", "unknown")
        ch = asset.get("channel", "unknown")
        blockers = asset.get("blockers", [])
        review = asset.get("review", [])
        if blockers:
            remediation.append({
                "type": "asset_blocker",
                "target": aid,
                "channel": ch,
                "priority": "1-fix",
                "action": "Fix confirmed blockers and rerun growth.py before promoting traffic.",
                "evidence": ", ".join(blockers),
            })
        elif "check_query_mix_position_and_snippet" in review:
            remediation.append({
                "type": "ctr_test",
                "target": aid,
                "channel": ch,
                "priority": "2-review",
                "action": "Test sharper title/headline promise matched to search intent (CTR declined).",
                "evidence": json.dumps(asset.get("search", {})),
            })
        elif "check_visibility_demand_and_indexing" in review:
            remediation.append({
                "type": "visibility_audit",
                "target": aid,
                "channel": ch,
                "priority": "2-review",
                "action": "Inspect indexing, position and seasonal demand before rewriting copy.",
                "evidence": json.dumps(asset.get("search", {})),
            })
        elif "reverify_sources" in review:
            remediation.append({
                "type": "freshness_review",
                "target": aid,
                "channel": ch,
                "priority": "2-review",
                "action": "Re-verify dated claims and update or remove stale items.",
                "evidence": "review_due reached",
            })

    # Trend follow-ups
    for t in report.get("trends", []):
        sig = t.get("signal", "")
        topic = t.get("topic", "")
        if sig == "two_increases":
            trend_actions.append({"topic": topic, "signal": sig, "action": "run_small_test_asset_with_corroboration"})
        elif sig == "spike_reversed":
            trend_actions.append({"topic": topic, "signal": sig, "action": "hold_do_not_scale"})
        elif sig == "check_comparability":
            trend_actions.append({"topic": topic, "signal": sig, "action": "fix_window_alignment_before_acting"})
        elif sig == "two_declines":
            trend_actions.append({"topic": topic, "signal": sig, "action": "investigate_demand_shift_or_seasonality"})

    return {
        "brand_id": brand_id,
        "campaign_id": camp,
        "as_of": as_of.isoformat(),
        "data_partial": partial,
        "winners": winners,
        "queue": recycle_queue,
        "remediation": remediation,
        "trend_actions": trend_actions,
        "note": "Recycled drafts require human copy polish, verified claims and approval before scheduling.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("growth_output", help="Path to growth.py JSON output")
    parser.add_argument("--campaign-id", help="Optional campaign_id for recycled assets")
    parser.add_argument("--start-date", help="ISO start date (defaults to as_of + 1 day)")
    parser.add_argument("--timezone", default="Asia/Kolkata")
    parser.add_argument("--destination-url", help="Optional destination URL to attach UTMs")
    parser.add_argument("--out", help="Optional output JSON path")
    args = parser.parse_args()

    try:
        with open(args.growth_output, encoding="utf-8-sig") as f:
            report = json.load(f)
        plan = build_recycle_plan(report, args.campaign_id, args.start_date, args.timezone, args.destination_url)
        rendered = json.dumps(plan, indent=2, ensure_ascii=False)
        if args.out:
            os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
            with open(args.out, "w", encoding="utf-8") as f:
                f.write(rendered + "\n")
            print(json.dumps({"written": args.out, "winners": len(plan["winners"]), "recycle_items": len(plan["queue"]), "remediation": len(plan["remediation"])}, indent=2))
        else:
            print(rendered)
    except (OSError, ValueError, KeyError, TypeError) as err:
        sys.exit("Recycle error: " + str(err))


if __name__ == "__main__":
    main()
