"""Safe CSV/TSV normalizer that converts authorized exports into growth.py JSON.

Drops unallowlisted and PII-like columns by default, keeps blank values absent/null
(never converting missing values to zero), and records excluded column names.
Standard library only. No network calls.
"""
import argparse
import csv
import json
import os
import re
import sys


PII_COL_RE = re.compile(
    r"(e[-_ ]?mail|phone|mobile|whatsapp|tel|address|street|zip|postal|ssn|aadhaar|pan|"
    r"passport|token|secret|password|cookie|notes?|full[-_ ]?name|first[-_ ]?name|"
    r"last[-_ ]?name|customer[-_ ]?name|ip[-_ ]?addr)",
    re.I,
)

ASSET_ALLOWED = {
    "id", "channel", "title", "copy", "intent", "url", "status", "indexable",
    "cta_required", "cta_url", "review_due", "critical_issue", "comparable",
    "prev_impressions", "prev_clicks", "cur_impressions", "cur_clicks",
}

SALES_ALLOWED = {
    "lead_id", "channel", "qualified", "deal_id", "revenue", "first_touch", "assists",
}

TREND_ALLOWED = {
    "topic", "source", "metric", "channel", "days", "end_date", "value", "comparable",
}


def _norm_key(col):
    return re.sub(r"[\s\-]+", "_", col.strip().lower())


def _parse_bool(val, field):
    s = val.strip().lower()
    if s in ("true", "1", "yes", "y"):
        return True
    if s in ("false", "0", "no", "n"):
        return False
    if s in ("", "null", "none", "unknown", "na", "n/a"):
        return None
    raise ValueError(f"Invalid boolean for {field}: {val!r}")


def _parse_int(val, field):
    s = val.strip().replace(",", "")
    if not re.fullmatch(r"\d+", s):
        raise ValueError(f"Expected nonnegative integer for {field}: {val!r}")
    return int(s)


def _read_rows(path, col_map):
    with open(path, encoding="utf-8-sig", newline="") as f:
        sample = f.read(4096)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",\t;")
        except csv.Error:
            dialect = csv.excel_tab if path.lower().endswith(".tsv") else csv.excel
        reader = csv.DictReader(f, dialect=dialect)
        if not reader.fieldnames:
            raise ValueError(f"Missing header row in {path}")
        raw_cols = [c for c in reader.fieldnames if c is not None]
        mapped_headers = []
        excluded = []
        for col in raw_cols:
            norm = _norm_key(col)
            target = col_map.get(norm, norm)
            if PII_COL_RE.search(col) and col_map.get(norm) is None:
                excluded.append(col)
                mapped_headers.append((col, None))
            else:
                mapped_headers.append((col, target))
        rows = []
        for raw_row in reader:
            item = {}
            for orig, target in mapped_headers:
                if target is None:
                    continue
                val = raw_row.get(orig)
                item[target] = "" if val is None else str(val).strip()
            if any(v != "" for v in item.values()):
                rows.append(item)
    return rows, excluded


def ingest_assets(path, col_map):
    rows, excluded = _read_rows(path, col_map)
    dropped = set(excluded)
    out = []
    for row in rows:
        item = {}
        for k, v in row.items():
            if k not in ASSET_ALLOWED:
                dropped.add(k)
                continue
            if v == "":
                continue
            if k in ("status",):
                item[k] = _parse_int(v, k)
            elif k in ("indexable", "cta_required", "critical_issue", "comparable"):
                b = _parse_bool(v, k)
                if b is not None:
                    item[k] = b
            elif k in ("prev_impressions", "prev_clicks", "cur_impressions", "cur_clicks"):
                continue
            else:
                item[k] = v
        if row.get("prev_impressions", "") != "" and row.get("prev_clicks", "") != "":
            item["previous"] = [
                _parse_int(row["prev_impressions"], "prev_impressions"),
                _parse_int(row["prev_clicks"], "prev_clicks"),
            ]
        if row.get("cur_impressions", "") != "" and row.get("cur_clicks", "") != "":
            item["current"] = [
                _parse_int(row["cur_impressions"], "cur_impressions"),
                _parse_int(row["cur_clicks"], "cur_clicks"),
            ]
        if item:
            out.append(item)
    return out, sorted(dropped)


def ingest_sales(path, col_map):
    rows, excluded = _read_rows(path, col_map)
    dropped = set(excluded)
    out = []
    for row in rows:
        item = {}
        for k, v in row.items():
            if k not in SALES_ALLOWED:
                dropped.add(k)
                continue
            if k == "qualified":
                item[k] = _parse_bool(v, k)
                continue
            if v == "":
                continue
            if k == "assists":
                parts = [p.strip() for p in re.split(r"[|;,]", v) if p.strip()]
                if parts:
                    item[k] = parts
            elif k == "revenue":
                cleaned = v.replace(",", "")
                if not re.fullmatch(r"\d+(?:\.\d+)?", cleaned):
                    raise ValueError(f"Expected nonnegative revenue: {v!r}")
                item[k] = cleaned
            else:
                item[k] = v
        if "qualified" not in item:
            item["qualified"] = None
        if item.get("lead_id") and item.get("channel"):
            out.append(item)
        else:
            raise ValueError("Each sales row requires nonempty lead_id and channel")
    return out, sorted(dropped)


def ingest_trends(path, col_map):
    rows, excluded = _read_rows(path, col_map)
    dropped = set(excluded)
    groups = {}
    for row in rows:
        for k in row:
            if k not in TREND_ALLOWED:
                dropped.add(k)
        key = (row.get("topic", ""), row.get("source", ""), row.get("metric", ""), row.get("channel", ""))
        if not all(key):
            raise ValueError("Trend rows require topic, source, metric, channel")
        days = _parse_int(row.get("days", ""), "days")
        end_date = row.get("end_date", "")
        val = row.get("value", "").replace(",", "")
        if not end_date or not re.fullmatch(r"\d+(?:\.\d+)?", val):
            raise ValueError("Trend rows require end_date and nonnegative numeric value")
        comp = _parse_bool(row.get("comparable", ""), "comparable")
        entry = groups.setdefault(key, {
            "topic": key[0], "source": key[1], "metric": key[2], "channel": key[3],
            "days": days, "points": [], "comparable": comp is True,
        })
        if entry["days"] != days:
            raise ValueError("Mixed trend window lengths for " + key[0])
        if comp is not True:
            entry["comparable"] = False
        entry["points"].append([end_date, val])
    for entry in groups.values():
        entry["points"].sort(key=lambda p: p[0])
    return list(groups.values()), sorted(dropped)


def ingest_kv(path):
    rows, excluded = _read_rows(path, {})
    out = {}
    for row in rows:
        ch = row.get("channel", "")
        val = row.get("value") or row.get("spend") or row.get("amount") or row.get("count") or ""
        if not ch:
            raise ValueError(f"Missing channel in {path}")
        if val == "":
            continue
        out[ch] = val.replace(",", "")
    return out, excluded


def parse_map(items):
    mapping = {}
    for item in items or []:
        if "=" not in item:
            raise ValueError(f"Expected source=target in --map: {item!r}")
        src, dst = item.split("=", 1)
        mapping[_norm_key(src)] = _norm_key(dst)
    return mapping


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--brand", required=True)
    parser.add_argument("--market", required=True)
    parser.add_argument("--language", required=True)
    parser.add_argument("--as-of", required=True, help="ISO date YYYY-MM-DD")
    parser.add_argument("--assets", help="CSV/TSV assets export path")
    parser.add_argument("--sales", help="CSV/TSV CRM sales export path")
    parser.add_argument("--trends", help="CSV/TSV trend series export path")
    parser.add_argument("--spend", help="CSV/TSV channel spend export (columns: channel, spend)")
    parser.add_argument("--sessions", help="CSV/TSV channel sessions export (columns: channel, sessions)")
    parser.add_argument("--currency", help="Required if --sales is supplied")
    parser.add_argument("--period", help="Required if --sales is supplied")
    parser.add_argument("--attribution", help="Required if --sales is supplied")
    parser.add_argument("--gross-margin-pct", type=float)
    parser.add_argument("--map", action="append", help="Column rename rule source=target (repeatable)")
    parser.add_argument("--output", help="Optional output JSON path (default stdout)")
    args = parser.parse_args()

    try:
        if not any((args.assets, args.sales, args.trends)):
            raise ValueError("Supply at least one of --assets, --sales, or --trends")
        if args.sales and not all((args.currency, args.period, args.attribution)):
            raise ValueError("--sales requires --currency, --period, and --attribution")
        col_map = parse_map(args.map)
        doc = {
            "brand": args.brand.strip(),
            "market": args.market.strip(),
            "language": args.language.strip(),
            "as_of": args.as_of.strip(),
        }
        excluded_meta = {}
        if args.assets:
            doc["assets"], exc = ingest_assets(args.assets, col_map)
            if exc:
                excluded_meta["assets"] = exc
        if args.trends:
            doc["trends"], exc = ingest_trends(args.trends, col_map)
            if exc:
                excluded_meta["trends"] = exc
        if args.sales:
            doc["currency"] = args.currency.strip()
            doc["period"] = args.period.strip()
            doc["attribution"] = args.attribution.strip()
            doc["sales"], exc = ingest_sales(args.sales, col_map)
            if exc:
                excluded_meta["sales"] = exc
            if args.spend:
                doc["spend"], s_exc = ingest_kv(args.spend)
                if s_exc:
                    excluded_meta["spend"] = s_exc
            if args.sessions:
                raw_sess, se_exc = ingest_kv(args.sessions)
                doc["sessions"] = {k: _parse_int(v, "sessions") for k, v in raw_sess.items()}
                if se_exc:
                    excluded_meta["sessions"] = se_exc
            if args.gross_margin_pct is not None:
                doc["gross_margin_pct"] = args.gross_margin_pct
        if excluded_meta:
            doc["_excluded_columns"] = excluded_meta

        rendered = json.dumps(doc, indent=2, ensure_ascii=False)
        if args.output:
            os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(rendered + "\n")
            print(json.dumps({"written": args.output, "excluded_columns": excluded_meta}, indent=2, ensure_ascii=False))
        else:
            print(rendered)
    except (OSError, ValueError, TypeError, csv.Error) as err:
        sys.exit("Ingest error: " + str(err))


if __name__ == "__main__":
    main()
