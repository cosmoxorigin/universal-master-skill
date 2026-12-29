"""Pinterest bulk-upload CSV generator with anti-spam, length and board guardrails.

Produces official bulk-Pin columns:
Title, Media URL, Pinterest board, Thumbnail, Description, Link, Publish date, Keywords
Standard library only. No network calls.
"""
import argparse
import csv
import json
import os
import re
import sys
import unicodedata
from collections import defaultdict
from datetime import datetime, timezone
from urllib.parse import urlsplit

from campaign import add_utm, slug


TITLE_MAX = 100
DESC_MAX = 500
HEADERS = [
    "Title",
    "Media URL",
    "Pinterest board",
    "Thumbnail",
    "Description",
    "Link",
    "Publish date",
    "Keywords",
]


def _is_http_url(url):
    p = urlsplit(url)
    return bool(p.scheme in ("http", "https") and p.hostname and not re.search(r"\s", url))


def _is_placeholder_url(url):
    host = (urlsplit(url).hostname or "").lower()
    return host in ("localhost", "127.0.0.1", "example.com", "www.example.com") or host.endswith(".local")


def _parse_pub_date(val):
    if not val:
        return None
    s = val.strip()
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is not None:
            dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
        return dt
    except ValueError:
        raise ValueError(f"Invalid publish_date (expected ISO date/datetime): {val!r}")


def build_pinterest_csv(batch, boards_doc=None, campaign_id=None, min_days_same_url=7, allow_draft_urls=False):
    pins = batch.get("pins", [])
    if not isinstance(pins, list) or not pins:
        raise ValueError("Supply a non-empty pins array")
    campaign = campaign_id or batch.get("campaign_id")
    allowed_boards = None
    if boards_doc is not None:
        raw_boards = boards_doc.get("boards", [])
        allowed_boards = {b["name"].strip(): b for b in raw_boards if isinstance(b, dict) and b.get("name")}

    rows = []
    errors = []
    warnings = []
    seen_board_title = set()
    url_dates = defaultdict(list)

    for i, pin in enumerate(pins, 1):
        pid = pin.get("id", f"pin_{i}")
        title = unicodedata.normalize("NFC", str(pin.get("title", "")).strip())
        desc = unicodedata.normalize("NFC", str(pin.get("description", "")).strip())
        board = unicodedata.normalize("NFC", str(pin.get("board", "")).strip())
        media_url = str(pin.get("media_url", "")).strip()
        thumb = str(pin.get("thumbnail", "")).strip()
        link = str(pin.get("link", "")).strip()
        pub_raw = str(pin.get("publish_date", "")).strip()
        kws = pin.get("keywords", [])
        if isinstance(kws, list):
            kw_str = ", ".join(unicodedata.normalize("NFC", str(k).strip()) for k in kws if str(k).strip())
        elif isinstance(kws, str):
            kw_str = unicodedata.normalize("NFC", kws.strip())
        else:
            raise ValueError(f"{pid}: keywords must be a list or comma-separated string")

        if not title:
            errors.append(f"{pid}: missing title")
        elif len(title) > TITLE_MAX:
            errors.append(f"{pid}: title exceeds {TITLE_MAX} chars ({len(title)})")
        if len(desc) > DESC_MAX:
            errors.append(f"{pid}: description exceeds {DESC_MAX} chars ({len(desc)})")
        if not board:
            errors.append(f"{pid}: missing board")
        elif allowed_boards is not None and board not in allowed_boards:
            errors.append(f"{pid}: board {board!r} not in approved boards list")

        if not _is_http_url(link):
            errors.append(f"{pid}: invalid link URL {link!r}")
        elif _is_placeholder_url(link) and not allow_draft_urls:
            warnings.append(f"{pid}: placeholder link domain ({link})")
        if not _is_http_url(media_url):
            if allow_draft_urls:
                warnings.append(f"{pid}: missing_or_non_http_media_url")
            else:
                errors.append(f"{pid}: invalid media_url {media_url!r}")
        if thumb and not _is_http_url(thumb):
            errors.append(f"{pid}: invalid thumbnail URL {thumb!r}")

        base_link = link.split("?", 1)[0].split("#", 1)[0] if link else ""
        if campaign and _is_http_url(link):
            link = add_utm(link, "pinterest", "organic", campaign, slug(pid), overwrite=False)

        bt_key = (board.casefold(), title.casefold())
        if bt_key in seen_board_title:
            warnings.append(f"{pid}: duplicate_title_on_same_board")
        seen_board_title.add(bt_key)

        pub_dt = _parse_pub_date(pub_raw)
        if pub_dt is not None and base_link:
            for prev_id, prev_dt in url_dates[base_link]:
                gap = abs((pub_dt - prev_dt).days)
                if gap < min_days_same_url:
                    warnings.append(f"{pid}: same_url_within_{min_days_same_url}d_of_{prev_id}({gap}d)")
            url_dates[base_link].append((pid, pub_dt))
            pub_out = pub_dt.strftime("%Y-%m-%dT%H:%M:%S")
        else:
            pub_out = ""

        if not kw_str:
            warnings.append(f"{pid}: missing_keywords")

        rows.append({
            "Title": title,
            "Media URL": media_url,
            "Pinterest board": board,
            "Thumbnail": thumb,
            "Description": desc,
            "Link": link,
            "Publish date": pub_out,
            "Keywords": kw_str,
        })

    return {
        "ok": not errors,
        "count": len(rows),
        "rows": rows,
        "errors": errors,
        "warnings": warnings,
    }


def write_csv(rows, path, bom=False):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    enc = "utf-8-sig" if bom else "utf-8"
    with open(path, "w", encoding=enc, newline="") as f:
        writer = csv.DictWriter(f, fieldnames=HEADERS)
        writer.writeheader()
        for r in rows:
            writer.writerow(r)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pins_json", help="Path to Pinterest Pins JSON")
    parser.add_argument("--boards", help="Optional approved boards JSON path")
    parser.add_argument("--campaign", help="Optional campaign_id for auto-UTM tagging")
    parser.add_argument("--min-days-same-url", type=int, default=7)
    parser.add_argument("--allow-draft-urls", action="store_true")
    parser.add_argument("--bom", action="store_true", help="Write UTF-8-BOM CSV for Excel compatibility with Indic/RTL/CJK")
    parser.add_argument("--csv-out", help="Write Pinterest bulk-upload CSV to this path")
    args = parser.parse_args()

    try:
        with open(args.pins_json, encoding="utf-8-sig") as f:
            batch = json.load(f)
        boards_doc = None
        if args.boards:
            with open(args.boards, encoding="utf-8-sig") as f:
                boards_doc = json.load(f)
        res = build_pinterest_csv(batch, boards_doc, args.campaign, args.min_days_same_url, args.allow_draft_urls)
        if args.csv_out and res["ok"]:
            write_csv(res["rows"], args.csv_out, bom=args.bom)
            res["csv_written"] = args.csv_out
        print(json.dumps({k: v for k, v in res.items() if k != "rows"}, indent=2, ensure_ascii=False))
        if not res["ok"]:
            sys.exit(1)
    except (OSError, ValueError, KeyError, TypeError) as err:
        sys.exit("Pinterest CSV error: " + str(err))


if __name__ == "__main__":
    main()
