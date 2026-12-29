"""Brand-isolated append-only JSONL run ledger, history tracker, and expiry/regression alert tool.

Standard library only. Enforces strict single-brand isolation per ledger file.
"""
import argparse
import hashlib
import json
import os
import sys
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal


def _fingerprint(obj):
    canonical = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def _read_entries(ledger_path):
    if not os.path.isfile(ledger_path):
        return []
    entries = []
    with open(ledger_path, encoding="utf-8-sig") as f:
        for i, line in enumerate(f, 1):
            s = line.strip()
            if not s:
                continue
            try:
                entries.append(json.loads(s))
            except json.JSONDecodeError as e:
                raise ValueError(f"Corrupt ledger JSONL at line {i}: {e}")
    return entries


def _extract_brand(payload, explicit_brand=None):
    b = explicit_brand or payload.get("brand") or payload.get("brand_id")
    if not isinstance(b, str) or not b.strip():
        raise ValueError("Cannot determine brand/brand_id from input; supply --brand")
    return b.strip().lower()


def record_entry(ledger_path, entry_type, payload, brand=None, allow_synthetic=False):
    if entry_type not in ("growth", "experiment", "publish", "seo"):
        raise ValueError("Unsupported entry_type: " + str(entry_type))
    if payload.get("_synthetic") is True and not allow_synthetic:
        raise ValueError("Refusing to record _synthetic payload into live ledger (pass --allow-synthetic for tests)")

    brand_id = _extract_brand(payload, brand)
    existing = _read_entries(ledger_path)
    for row in existing:
        if row.get("brand_id") != brand_id:
            raise ValueError(
                f"Brand isolation violation: ledger belongs to {row.get('brand_id')!r}, refusing {brand_id!r}"
            )

    fp = _fingerprint({"type": entry_type, "brand_id": brand_id, "payload": payload})
    if any(r.get("fingerprint") == fp for r in existing):
        return {
            "recorded": False,
            "duplicate_skipped": True,
            "fingerprint": fp,
            "brand_id": brand_id,
            "total_entries": len(existing),
        }

    as_of = payload.get("as_of") or date.today().isoformat()
    entry = {
        "recorded_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "as_of": as_of,
        "brand_id": brand_id,
        "type": entry_type,
        "fingerprint": fp,
        "payload": payload,
    }
    parent = os.path.dirname(os.path.abspath(ledger_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(ledger_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return {
        "recorded": True,
        "duplicate_skipped": False,
        "fingerprint": fp,
        "brand_id": brand_id,
        "as_of": as_of,
        "total_entries": len(existing) + 1,
    }


def _dec_or_none(val):
    if val is None:
        return None
    return Decimal(str(val))


def build_history(ledger_path, channel=None):
    entries = _read_entries(ledger_path)
    if not entries:
        return {"brand_id": None, "runs": 0, "series": [], "regressions": []}
    brand_id = entries[0].get("brand_id")
    growth_rows = [e for e in entries if e.get("type") == "growth"]
    growth_rows.sort(key=lambda e: (e.get("as_of", ""), e.get("recorded_at", "")))

    series = []
    for e in growth_rows:
        p = e.get("payload", {})
        sales = p.get("sales", {})
        assets = p.get("assets", [])
        blockers = [a.get("id") for a in assets if a.get("blockers")]
        if channel:
            ch_key = channel.strip().lower()
            src = sales.get("channels", {}).get(ch_key, {})
        else:
            src = sales.get("totals", {})
        series.append({
            "as_of": e.get("as_of"),
            "period": sales.get("period"),
            "currency": sales.get("currency"),
            "partial": bool(sales.get("partial", False)),
            "leads": src.get("leads"),
            "qualified": src.get("qualified"),
            "wins": src.get("wins"),
            "revenue": src.get("revenue"),
            "spend": src.get("spend"),
            "roas": src.get("roas"),
            "cost_per_qualified": src.get("cost_per_qualified"),
            "blocker_asset_ids": sorted(blockers),
        })

    regressions = []
    if len(series) >= 3:
        revs = [_dec_or_none(s["revenue"]) for s in series[-3:]]
        if all(v is not None for v in revs) and revs[0] > revs[1] > revs[2]:
            regressions.append("two_consecutive_revenue_declines")
        cpqls = [_dec_or_none(s["cost_per_qualified"]) for s in series[-3:]]
        if all(v is not None for v in cpqls) and cpqls[0] < cpqls[1] < cpqls[2]:
            regressions.append("two_consecutive_cpql_increases")
    elif len(series) == 2:
        r0, r1 = _dec_or_none(series[0]["revenue"]), _dec_or_none(series[1]["revenue"])
        if r0 is not None and r1 is not None and r1 < r0:
            regressions.append("revenue_declined_vs_prior_run")

    return {
        "brand_id": brand_id,
        "channel_filter": channel,
        "total_ledger_entries": len(entries),
        "growth_runs": len(series),
        "series": series,
        "regressions": regressions,
    }


def build_alerts(ledger_path=None, brand_kit=None, as_of=None, warn_days=14):
    today = date.fromisoformat(as_of) if as_of else date.today()
    alerts = []

    if brand_kit:
        brand_id = brand_kit.get("brand_id", "unknown")
        if brand_kit.get("_synthetic") is True:
            alerts.append({"severity": "info", "source": "brand_kit", "code": "synthetic_brand_kit", "detail": f"Brand Kit {brand_id!r} is marked _synthetic."})
        for claim in brand_kit.get("claims_ledger", []):
            cid = claim.get("id", "unknown")
            status = claim.get("status", "")
            if status in ("expired", "synthetic"):
                alerts.append({"severity": "high", "source": "brand_kit", "code": f"claim_{status}:{cid}", "detail": "Remove or re-verify before publishable copy."})
            due_str = claim.get("review_due")
            if due_str:
                try:
                    due = date.fromisoformat(due_str)
                    if due <= today:
                        alerts.append({"severity": "high", "source": "brand_kit", "code": f"claim_review_overdue:{cid}", "detail": f"Due {due_str} (as_of {today.isoformat()})."})
                    elif due <= today + timedelta(days=warn_days):
                        alerts.append({"severity": "medium", "source": "brand_kit", "code": f"claim_review_due_soon:{cid}", "detail": f"Due {due_str}."})
                except ValueError:
                    alerts.append({"severity": "medium", "source": "brand_kit", "code": f"invalid_claim_date:{cid}", "detail": str(due_str)})
        logo_status = brand_kit.get("identity", {}).get("logo", {}).get("status", "")
        if logo_status == "missing_source_file":
            alerts.append({"severity": "low", "source": "brand_kit", "code": "missing_logo_source", "detail": "Request official vector/PNG logo before live graphic export."})

    if ledger_path and os.path.isfile(ledger_path):
        hist = build_history(ledger_path)
        for reg in hist["regressions"]:
            alerts.append({"severity": "high", "source": "ledger", "code": reg, "detail": "Consecutive degradation across stored growth runs."})
        if len(hist["series"]) >= 2:
            last_b = set(hist["series"][-1]["blocker_asset_ids"])
            prev_b = set(hist["series"][-2]["blocker_asset_ids"])
            lingering = sorted(last_b & prev_b)
            if lingering:
                alerts.append({"severity": "high", "source": "ledger", "code": "lingering_asset_blockers", "detail": "Unresolved across consecutive runs: " + ", ".join(lingering)})
            if hist["series"][-1]["partial"]:
                alerts.append({"severity": "high", "source": "ledger", "code": "latest_run_partial_crm", "detail": "Latest CRM run has excluded/conflicting records; reconcile before scaling."})

    return {
        "as_of": today.isoformat(),
        "alert_count": len(alerts),
        "alerts": alerts,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_rec = sub.add_parser("record", help="Append a run artifact to a brand-isolated JSONL ledger")
    p_rec.add_argument("--ledger", required=True)
    p_rec.add_argument("--type", dest="entry_type", required=True, choices=("growth", "experiment", "publish", "seo"))
    p_rec.add_argument("--input", required=True, help="JSON file to record")
    p_rec.add_argument("--brand", help="Explicit brand_id override when input lacks top-level brand")
    p_rec.add_argument("--allow-synthetic", action="store_true")

    p_hist = sub.add_parser("history", help="Inspect chronological metric series and multi-run regressions")
    p_hist.add_argument("--ledger", required=True)
    p_hist.add_argument("--channel", help="Optional channel filter")

    p_al = sub.add_parser("alerts", help="Check claim expiries, lingering blockers and trend regressions")
    p_al.add_argument("--ledger", help="Optional JSONL ledger path")
    p_al.add_argument("--brand-kit", help="Optional Brand Kit JSON path")
    p_al.add_argument("--as-of", help="ISO date YYYY-MM-DD")
    p_al.add_argument("--warn-days", type=int, default=14)

    args = parser.parse_args()
    try:
        if args.cmd == "record":
            with open(args.input, encoding="utf-8-sig") as f:
                payload = json.load(f)
            res = record_entry(args.ledger, args.entry_type, payload, args.brand, args.allow_synthetic)
        elif args.cmd == "history":
            res = build_history(args.ledger, args.channel)
        else:
            kit = None
            if args.brand_kit:
                with open(args.brand_kit, encoding="utf-8-sig") as f:
                    kit = json.load(f)
            if not args.ledger and not kit:
                parser.error("Supply at least one of --ledger or --brand-kit")
            res = build_alerts(args.ledger, kit, args.as_of, args.warn_days)
        print(json.dumps(res, indent=2, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as err:
        sys.exit("Ledger error: " + str(err))


if __name__ == "__main__":
    main()
