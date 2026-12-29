# Pinterest intelligence & self-learning loop

Combine [pinterest_intel.py](../scripts/pinterest_intel.py) and [learner.py](../scripts/learner.py) to discover buyer-intent Pinterest keywords, rank trending niches ahead of seasonal peaks, and continuously learn from real Pin/campaign outcomes so every next cycle performs better.

## 1. Pinterest Keyword Research & Board Architecture
```bash
# Offline + optional --live public autocomplete (never bypasses anti-bot/CAPTCHA)
python3 -B scripts/um.py pin-intel keywords \
  --seed "home construction quote" --locale hinglish --live \
  --out dist/pin_keywords.json
```
- Accepts `--from-file` (CSV/TSV/JSON/TXT exported from Pinterest Trends, Pinterest Ads or Search Console) and `--alphabet` for deeper prefix probing.
- Clusters every term into 6 buyer-intent stages (`planning_checklist`, `cost_budget`, `comparison`, `diy_howto`, `buying_ready`, `visual_inspiration`), auto-generates 4–6 Board definitions and starter Pin drafts, and strictly tags `observed_export` vs `live_autocomplete` vs `proposed_modifier` (zero fabricated search volumes).

## 2. Trending Niche Finder & 45–90 Day Seasonal Radar
```bash
# What to publish THIS month to peak in 45-90 days (IN or GLOBAL)
python3 -B scripts/um.py pin-intel seasonal --month 7 --market IN

# Score dated trend observations (separates sustained uptrends from reversed spikes)
python3 -B scripts/um.py pin-intel niches assets/niches.example.json \
  --as-of 2026-06-30 --locale hinglish --out dist/niches_ranked.json
```
- Ranks candidate niches by momentum velocity, sustained multi-window growth, buyer-intent keyword density, and observed supply (marking competition `unknown` whenever supply data isn't supplied).

## 3. Self-Learning Memory (`scripts/learner.py`)
Keep one JSONL memory file per brand (`memory/<brand>.jsonl`). Mixing brands raises an isolation error; `_synthetic: true` inputs require `--allow-synthetic` for testing.

```bash
# Step A: Save discovered keywords/niches/ideas into brand memory
python3 -B scripts/um.py learn add-ideas --memory state/acme_mem.jsonl --brand acme --input dist/niches_ranked.json

# Step B: Feed back real observed Pin/campaign outcomes (impressions, saves, clicks, leads, wins, revenue)
python3 -B scripts/um.py learn learn --memory state/acme_mem.jsonl --brand acme --outcomes dist/real_outcomes.json

# Step C: Review what the skill learned (winners, fatigued patterns, retired mistakes)
python3 -B scripts/um.py learn summary --memory state/acme_mem.jsonl

# Step D: Generate the next 70% Exploit / 30% Explore batch (UCB1) ready for pinterest_csv.py
python3 -B scripts/um.py learn suggest --memory state/acme_mem.jsonl \
  --count 6 --channel pinterest --destination-url https://yoursite.com/guide \
  --pins-out dist/next_pins.json
```

### How self-learning works (transparent math — zero black box)
- Every `(hook_pattern, template, niche, channel)` starts with a neutral Beta(1,1) prior.
- Observed outcomes update empirical posterior win rates (`(1 + successes) / (2 + trials)`) and UCB1 exploration scores (`mean + 0.35 * sqrt(2 * ln(N+2) / (n+1))`).
- **Auto-governance**:
  - Proven patterns (`trials ≥ 2`, `posterior ≥ 0.65`) get **70% Exploit** allocation — with automatic visual template rotation so you never spam identical Pins.
  - High-UCB untested hypotheses get **30% Explore** allocation to keep discovering breakout niches.
  - Patterns with ≥3 sequential declining scores are flagged `fatigued`; patterns with ≥3 trials and 0 wins are marked `retired` and excluded from auto-suggestions.
