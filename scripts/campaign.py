"""Campaign calendar, deterministic auto-UTM builder, execution queue and Make/n8n webhook payload exporter.

Standard library only. Local-only (never sends HTTP requests or publishes live posts).
"""
import argparse
import csv
import json
import os
import re
import sys
from datetime import date, datetime, time, timedelta, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from locales import get_locale


FALLBACK_TZ_OFFSETS = {
    "UTC": 0,
    "Asia/Kolkata": 330,
    "Asia/Tokyo": 540,
    "Asia/Seoul": 540,
    "Asia/Riyadh": 180,
    "Europe/Madrid": 60,
    "Europe/Paris": 60,
    "Europe/Berlin": 60,
    "America/Sao_Paulo": -180,
    "America/New_York": -300,
}


def _resolve_tz(tz_name):
    try:
        return ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        if tz_name in FALLBACK_TZ_OFFSETS:
            return timezone(timedelta(minutes=FALLBACK_TZ_OFFSETS[tz_name]), name=tz_name)
        raise


PII_PARAM_RE = re.compile(r"^(e[-_]?mail|phone|mobile|tel|name|first_name|last_name|token|secret|key|ssn|pan|aadhaar)$", re.I)
DEFAULT_HOURS = {
    "pinterest": (20, 0),
    "instagram": (19, 0),
    "facebook": (18, 30),
    "linkedin": (10, 0),
    "youtube": (17, 0),
    "x": (11, 0),
    "reddit": (14, 0),
    "quora": (15, 0),
    "google_business_profile": (11, 30),
    "medium": (9, 30),
}
DEFAULT_CADENCE_DAYS = {
    "pinterest": 2,
    "instagram": 3,
    "facebook": 4,
    "linkedin": 4,
    "youtube": 7,
    "x": 2,
    "reddit": 7,
    "quora": 7,
    "google_business_profile": 7,
    "medium": 14,
}


def slug(text):
    s = re.sub(r"[^a-z0-9]+", "_", str(text).strip().lower()).strip("_")
    if not s:
        raise ValueError(f"Cannot build slug from {text!r}")
    return s


def add_utm(url, source, medium, campaign, content, overwrite=False):
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError(f"Invalid destination URL: {url!r}")
    query = parse_qsl(parts.query, keep_blank_values=True)
    for k, _ in query:
        if PII_PARAM_RE.match(k):
            raise ValueError(f"Refusing PII-like query parameter in destination URL: {k!r}")
    existing_keys = {k for k, _ in query}
    utms = {
        "utm_source": slug(source),
        "utm_medium": slug(medium),
        "utm_campaign": slug(campaign),
        "utm_content": slug(content),
    }
    if overwrite:
        query = [(k, v) for k, v in query if k not in utms]
        query.extend(utms.items())
    else:
        for k, v in utms.items():
            if k not in existing_keys:
                query.append((k, v))
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def build_plan(story):
    brand_id = slug(story["brand_id"])
    campaign_id = slug(story["campaign_id"])
    lang_raw = story.get("language") or story.get("locale") or "en"
    loc_code, loc_cfg = get_locale(lang_raw)
    tz_name = story.get("timezone", loc_cfg["default_timezone"])
    tz = _resolve_tz(tz_name)
    start = date.fromisoformat(story["start_date"])
    horizon_days = int(story.get("days", 30))
    if horizon_days < 1 or horizon_days > 365:
        raise ValueError("days must be between 1 and 365")
    medium = story.get("medium", "organic")
    dest = story["destination_url"]
    channels = story.get("channels", [])
    if not isinstance(channels, list) or not channels:
        raise ValueError("Supply at least one channel entry in channels")
    claims = {c["id"]: c for c in story.get("claims", []) if isinstance(c, dict) and "id" in c}
    for cid, c in claims.items():
        if c.get("status") == "expired":
            raise ValueError(f"Expired claim referenced in story: {cid}")

    queue = []
    seen_keys = set()
    end_date = start + timedelta(days=horizon_days - 1)

    for ch_entry in channels:
        ch = slug(ch_entry["channel"])
        cadence = int(ch_entry.get("cadence_days", DEFAULT_CADENCE_DAYS.get(ch, 5)))
        if cadence < 1:
            raise ValueError(f"cadence_days must be >= 1 for {ch}")
        angles = ch_entry.get("angles", [])
        if not angles:
            raise ValueError(f"Channel {ch} must define at least one angle")
        offset = int(ch_entry.get("start_offset_days", 0))
        hr, mn = DEFAULT_HOURS.get(ch, (11, 0))
        if "post_time" in ch_entry:
            hh, mm = ch_entry["post_time"].split(":")
            hr, mn = int(hh), int(mm)
        max_posts = int(ch_entry.get("max_posts", horizon_days))
        account = ch_entry.get("account", "unverified")
        ch_dest = ch_entry.get("destination_url", dest)

        day_cursor = start + timedelta(days=offset)
        idx = 0
        while day_cursor <= end_date and idx < max_posts:
            angle = angles[idx % len(angles)]
            cycle = (idx // len(angles)) + 1
            version = f"v{cycle}"
            angle_id = slug(angle.get("id", f"angle_{idx + 1}"))
            asset_id = f"{ch}_{angle_id}_{version}"
            unique_key = f"{brand_id}:{campaign_id}:{ch}:{asset_id}"
            if unique_key in seen_keys:
                raise ValueError("Duplicate idempotency key: " + unique_key)
            seen_keys.add(unique_key)
            dt_local = datetime.combine(day_cursor, time(hr, mn), tzinfo=tz)
            tracked = add_utm(ch_dest, ch, ch_entry.get("medium", medium), campaign_id, asset_id)
            queue.append({
                "idempotency_key": unique_key,
                "brand_id": brand_id,
                "campaign_id": campaign_id,
                "language": loc_code,
                "channel": ch,
                "account": account,
                "asset_id": asset_id,
                "version": version,
                "format": angle.get("format", "post"),
                "hook": angle.get("hook", ""),
                "copy": angle.get("copy", ""),
                "cta": angle.get("cta", story.get("primary_cta", "")),
                "claim_ids": angle.get("claim_ids", []),
                "board": angle.get("board", ""),
                "keywords": angle.get("keywords", []),
                "destination_url": ch_dest,
                "tracked_url": tracked,
                "scheduled_local": dt_local.isoformat(),
                "timezone": tz_name,
                "owner": ch_entry.get("owner", story.get("owner", "unassigned")),
                "approval": "pending",
                "state": "draft",
                "external_id": None,
                "media_url": angle.get("media_url", ""),
                "last_error": None,
            })
            day_cursor += timedelta(days=cadence)
            idx += 1

    queue.sort(key=lambda r: (r["scheduled_local"], r["channel"], r["asset_id"]))
    return {
        "brand_id": brand_id,
        "campaign_id": campaign_id,
        "language": loc_code,
        "timezone": tz_name,
        "window": {"start": start.isoformat(), "end": end_date.isoformat(), "days": horizon_days},
        "total_items": len(queue),
        "queue": queue,
        "note": "All items start as approval=pending, state=draft. Verify accounts, rights, media and claims before approving.",
    }


def export_webhook_payloads(queue_doc, dry_run=True, channels_filter=None):
    allowed = {slug(c) for c in channels_filter} if channels_filter else None
    seen = set()
    ready = []
    skipped = []
    for item in queue_doc.get("queue", []):
        key = item.get("idempotency_key", "")
        ch = slug(item.get("channel", "unknown"))
        if allowed and ch not in allowed:
            skipped.append({"idempotency_key": key, "reason": "channel_filtered"})
            continue
        if key in seen:
            skipped.append({"idempotency_key": key, "reason": "duplicate_key"})
            continue
        seen.add(key)
        if item.get("approval") != "approved":
            skipped.append({"idempotency_key": key, "reason": "not_approved"})
            continue
        if item.get("state") not in ("draft", "approved", "ready"):
            skipped.append({"idempotency_key": key, "reason": f"state_{item.get('state')}"})
            continue
        if item.get("external_id"):
            skipped.append({"idempotency_key": key, "reason": "already_has_external_id"})
            continue
        ready.append({
            "idempotency_key": key,
            "event": "social_post.schedule",
            "dry_run": bool(dry_run),
            "channel": ch,
            "brand_id": item.get("brand_id"),
            "campaign_id": item.get("campaign_id"),
            "account": item.get("account"),
            "asset_id": item.get("asset_id"),
            "version": item.get("version"),
            "scheduled_at": item.get("scheduled_local"),
            "timezone": item.get("timezone"),
            "payload": {
                "format": item.get("format"),
                "title": item.get("hook"),
                "body": item.get("copy"),
                "cta": item.get("cta"),
                "board": item.get("board"),
                "keywords": item.get("keywords", []),
                "link": item.get("tracked_url"),
                "media_url": item.get("media_url", ""),
            },
        })
    return {
        "brand_id": queue_doc.get("brand_id"),
        "campaign_id": queue_doc.get("campaign_id"),
        "dry_run": bool(dry_run),
        "ready_count": len(ready),
        "skipped_count": len(skipped),
        "payloads": ready,
        "skipped": skipped,
        "note": "Local payload export only. No external requests were sent. Connect Make/n8n/Zapier separately with auth & retries.",
    }


def write_csv(queue_items, path):
    fields = [
        "idempotency_key", "scheduled_local", "timezone", "language", "channel", "account",
        "asset_id", "version", "format", "hook", "copy", "cta", "board",
        "tracked_url", "media_url", "owner", "approval", "state", "external_id",
    ]
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in queue_items:
            writer.writerow(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_plan = sub.add_parser("plan", help="Generate a 30-day calendar, auto-UTM links and draft execution queue")
    p_plan.add_argument("story", help="Path to source story JSON")
    p_plan.add_argument("--out", help="Optional output queue JSON path (default stdout)")
    p_plan.add_argument("--csv-out", help="Optional output queue CSV path (for Sheets/Notion/Airtable)")

    p_wh = sub.add_parser("export-webhooks", help="Export Make/n8n/Zapier payloads for approved items only")
    p_wh.add_argument("queue", help="Path to queue JSON produced by plan/recycle")
    p_wh.add_argument("--channels", help="Optional comma-separated channel filter")
    p_wh.add_argument("--live", action="store_true", help="Mark dry_run=false in exported JSON (still makes no network calls)")
    p_wh.add_argument("--out", help="Optional output JSON path")

    args = parser.parse_args()
    try:
        if args.cmd == "plan":
            with open(args.story, encoding="utf-8-sig") as f:
                story = json.load(f)
            doc = build_plan(story)
            if args.csv_out:
                write_csv(doc["queue"], args.csv_out)
            rendered = json.dumps(doc, indent=2, ensure_ascii=False)
            if args.out:
                os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
                with open(args.out, "w", encoding="utf-8") as f:
                    f.write(rendered + "\n")
                print(json.dumps({"written": args.out, "csv": args.csv_out, "total_items": doc["total_items"]}, indent=2))
            else:
                print(rendered)
        else:
            with open(args.queue, encoding="utf-8-sig") as f:
                qdoc = json.load(f)
            ch_filter = [c.strip() for c in args.channels.split(",") if c.strip()] if args.channels else None
            out = export_webhook_payloads(qdoc, dry_run=not args.live, channels_filter=ch_filter)
            rendered = json.dumps(out, indent=2, ensure_ascii=False)
            if args.out:
                os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
                with open(args.out, "w", encoding="utf-8") as f:
                    f.write(rendered + "\n")
                print(json.dumps({"written": args.out, "ready_count": out["ready_count"], "skipped_count": out["skipped_count"]}, indent=2))
            else:
                print(rendered)
    except (OSError, ValueError, KeyError, TypeError) as err:
        sys.exit("Campaign error: " + str(err))


if __name__ == "__main__":
    main()
