# End-to-end automation pipeline

Connect the bundled scripts into a repeatable, approval-gated workflow that works immediately with local files and plugs into Pinterest bulk import, Google Sheets, Make, n8n or Zapier when you are ready to automate publishing.

## Full loop overview

```
Raw CSV/TSV exports
  └─▶ scripts/ingest.py            (strips PII, preserves blanks)
        └─▶ scripts/growth.py      (ROAS, close rate, assists, --baseline diff)
              ├─▶ scripts/recycle.py       (winners → 3 fresh remixes; losers → fix queue)
              └─▶ scripts/experiment.py    (sample size & A/B significance + SRM)

Brand Kit + Source Story
  └─▶ scripts/campaign.py plan     (30-day Asia/Kolkata calendar + auto-UTM queue CSV/JSON)
        ├─▶ scripts/pinterest_csv.py       (official Pinterest bulk-upload CSV + fresh-Pin spacing)
        ├─▶ scripts/render.py              (editable SVG + exact-text PNG + .brief.json)
        │     ├─▶ scripts/resize.py        (safe contain/cover multi-platform exports)
        │     └─▶ scripts/check.py         (preset safe zones + pixel luminance QA)
        └─▶ scripts/campaign.py export-webhooks  (approved-only JSON for Make/n8n/Zapier)
```

## Quick commands (synthetic examples)

```bash
# 1. Build 30-day multi-channel plan + Sheets/Notion CSV
python3 -B scripts/campaign.py plan assets/story.example.json \
  --out dist/queue.json --csv-out dist/queue.csv

# 2. Export Pinterest bulk-upload CSV (checks title ≤100, desc ≤500, board match, fresh-Pin gap)
python3 -B scripts/pinterest_csv.py assets/pinterest_pins.example.json \
  --boards assets/pinterest_boards.example.json \
  --campaign home_quote_checklist_q3 \
  --csv-out dist/pinterest_bulk.csv

# 3. Render brand-accurate SVG + brief.json (add --format both --engine browser for exact Devanagari PNG)
python3 -B scripts/render.py \
  --spec assets/render.example.json \
  --brand assets/brand.example.json \
  --preset pinterest-pin \
  --out-prefix dist/pin_01 --format both

# 4. Run safe-zone + real pixel contrast check on the rendered asset
python3 -B scripts/check.py \
  --brief dist/pin_01.brief.json \
  --preset pinterest-pin \
  --pixel-contrast dist/pin_01.png

# 5. Recycle observed winners into next month's draft queue
python3 -B scripts/growth.py assets/campaign.advanced.example.json > dist/growth_out.json
python3 -B scripts/recycle.py dist/growth_out.json \
  --destination-url https://example.com/estimate \
  --out dist/recycle_queue.json

# 6. Export approved-only webhook payloads (dry-run by default; zero external HTTP calls)
python3 -B scripts/campaign.py export-webhooks dist/queue.json --out dist/webhooks.json
```

## Weekly operating cadence (suggested)
- **Monday**: Export fresh GSC/CRM/platform CSVs → `ingest.py` → `growth.py --baseline last_week.json`. Review regressions first, then winners.
- **Tuesday**: Run `recycle.py` on observed output; promote 1 winning angle into 3 fresh assets (`render.py` + `resize.py` + `check.py`).
- **Wednesday**: Validate & import Pinterest batch (`pinterest_csv.py`) with minimum 7-day spacing per destination URL.
- **Friday**: Review running A/B tests via `experiment.py evaluate` (never ship early on SRM warning or below `min-sample`).

## Safety gates for live automation
1. Nothing leaves `draft` unless a human sets `"approval": "approved"`.
2. Every item carries a unique `idempotency_key` (`brand:campaign:channel:asset_id`) — store completed `external_id`s in your Sheet/DB before retrying timeouts.
3. Keep `dry_run: true` on the first run of any Make/n8n/Zapier connector.
4. No credentials, tokens or personal customer data belong in skill JSONs or UTMs.
5. Never mix `_synthetic: true` example files with live client records.
