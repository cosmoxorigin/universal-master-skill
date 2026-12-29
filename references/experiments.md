# Analytics, ingestion and experiment engine

Use the bundled stdlib tools in `scripts/` for deterministic ingestion, run-over-run tracking and A/B test math. Never fabricate inputs to satisfy a calculation.

## 1. Normalize CSV/TSV exports (`scripts/ingest.py`)
Convert raw search, CRM or trend CSV/TSV files into `growth.py`-compatible JSON while dropping unallowlisted and PII-like columns (emails, phones, names, tokens, notes):

```bash
python3 -B scripts/ingest.py \
  --brand acme --market IN --language hi --as-of 2026-06-30 \
  --assets gsc.csv --sales crm.csv --spend spend.csv --sessions sessions.csv \
  --currency INR --period 2026-06 --attribution last_non_direct_touch \
  --gross-margin-pct 40 \
  --map "page_url=url" --map "click_count=cur_clicks" \
  --output normalized.json
```

- Blank numeric or boolean cells stay absent/`null` (never coerced to zero).
- Excluded column names are recorded in `_excluded_columns` so you can audit what was stripped.
- Inspect `assets/campaign.advanced.example.json` for the complete synthetic schema (never mix synthetic data with client data).

## 2. Analytics & run-over-run diff (`scripts/growth.py`)
```bash
python3 -B scripts/growth.py normalized.json --baseline prior_output.json > current_output.json
```

Optional snapshot fields supported in addition to the core contract in [advanced.md](advanced.md):
- `spend`: `{channel: cost}` (normalized case/whitespace; duplicate normalized keys rejected).
- `sessions`: `{channel: int}` → unlocks `lead_rate_pct`.
- `eligible_opportunities`: `{channel: int}` → unlocks `close_rate` (`wins / eligible_opportunities`).
- `gross_margin_pct`: `0..100` → unlocks `gross_profit`, `breakeven_roas` (`100 / gross_margin_pct`) and `contribution_after_spend`.
- Per sales row: `first_touch` (channel string) and `assists` (list of channel strings, requires `deal_id`). Revenue and wins stay credited **once** to the declared `channel`; `first_touch_leads`, `assisted_wins` and `assisted_revenue` are reported strictly separately so totals are never double-counted.
- `totals`: blended unique leads, qualified, wins, revenue, spend, `cost_per_qualified`, `roas`, `aov`, `close_rate` and margin summary. Missing or conflicting inputs suppress affected metrics to `null`.
- `--baseline PRIOR.json`: rejects mismatched `brand`, `market`, `language`, `currency` or `attribution`, then outputs channel deltas, `regressions` (`revenue_down`, `roas_down`, `cpql_up`) and asset blocker/priority diffs.

## 3. A/B experiment engine (`scripts/experiment.py`)

### Plan sample size before launching
```bash
python3 -B scripts/experiment.py sample-size \
  --baseline 0.04 --mde-rel 0.25 --alpha 0.05 --power 0.80 --daily-traffic 400
```
Use `--mde-abs` (e.g. `0.01` for +1pp) instead of `--mde-rel` when appropriate. Returns required sample per variant, total sample, estimated runtime days and a low-traffic feasibility warning if duration exceeds 90 days.

### Evaluate finished experiment
```bash
python3 -B scripts/experiment.py evaluate \
  --control-n 2500 --control-c 100 \
  --variant-n 2500 --variant-c 135 \
  --min-sample 2000 --guardrail-control 0.92 --guardrail-variant 0.90
```
- **Method selection**: uses two-proportion z-test when all pooled expected cells ≥ 5, automatically switching to **two-sided Fisher's exact test** for small counts.
- **Confidence interval**: Newcombe CI from Wilson intervals for the absolute difference (percentage points).
- **SRM check**: chi-square sample ratio mismatch check (`p < 0.001` emits `srm_warning_do_not_trust` and blocks declaring a winner — fix tracking/bucketing first).
- **Guardrails**: optional `--guardrail-control` and `--guardrail-variant` prevent shipping positive conversion lift that hurts downstream quality (e.g. sales acceptance or refund-free rate).
- **Verdicts**: `variant_winner`, `variant_loser`, `inconclusive`, `underpowered_keep_running`, `lift_with_guardrail_breach`, `srm_warning_do_not_trust`.

## 4. Graphics preset QA & safe multi-platform exports
- List provisional presets: `python3 -B scripts/check.py --list-presets`
- Check brief + real pixel region luminance:
  `python3 -B scripts/check.py --brief assets/brief.json --preset instagram-carousel --pixel-contrast export.png`
- Generate distinct platform variants safely (`contain` pads without cropping; `cover` crops toward `--focus x,y`):
  `python3 -B scripts/resize.py master.png --targets all-four --mode contain --bg "#FAF4E7" --out-dir dist/`
- `resize.py` never overwrites the source file, respects EXIF orientation, flags upscaling and outputs a SHA-256 manifest. Always visually inspect every rendered export before delivery.
