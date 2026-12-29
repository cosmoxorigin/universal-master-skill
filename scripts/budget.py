"""CEO Mode margin-aware budget allocator (Stop / Fix / Scale recommendations).

Consumes observed growth.py JSON output and computes conservative, capped next-period
channel budgets with diminishing-returns weighting and an explicit experiment reserve.
Never recommends scaling on partial or unattributed CRM data. Standard library only.
"""
import argparse
import json
import math
import os
import sys
from decimal import Decimal, ROUND_HALF_UP


def _dec(v):
    if v is None:
        return None
    x = Decimal(str(v))
    if not x.is_finite():
        raise ValueError("Non-finite numeric value")
    return x


def _q2(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def allocate_budget(report, total_budget, reserve_pct=Decimal("0.15"),
                    max_share=Decimal("0.65"), min_wins=1, fallback_target_roas=Decimal("2.0")):
    budget = _dec(total_budget)
    if budget is None or budget <= 0:
        raise ValueError("total_budget must be positive")
    if not (Decimal("0") <= reserve_pct < Decimal("1")):
        raise ValueError("reserve_pct must be in [0, 1)")
    if not (Decimal("0.1") <= max_share <= Decimal("1")):
        raise ValueError("max_share must be in [0.1, 1]")

    sales = report.get("sales")
    if not isinstance(sales, dict) or not sales.get("channels"):
        raise ValueError("growth.py output missing sales.channels")

    currency = sales.get("currency", "UNKNOWN")
    partial = bool(sales.get("partial", False))
    excluded_leads = sales.get("excluded_leads", [])
    excluded_deals = sales.get("excluded_deals", [])
    channels = sales["channels"]

    reserve = _q2(budget * reserve_pct)
    deployable = budget - reserve

    decisions = {}
    scale_weights = {}

    for ch, stats in sorted(channels.items()):
        if not isinstance(stats, dict):
            continue
        leads = int(stats.get("leads", 0))
        qualified = int(stats.get("qualified", 0))
        unk_q = int(stats.get("unknown_qualification", 0))
        wins = int(stats.get("wins", 0))
        rev = _dec(stats.get("revenue", 0)) or Decimal(0)
        spend = _dec(stats.get("spend"))
        roas = _dec(stats.get("roas"))
        be_roas = _dec(stats.get("breakeven_roas"))
        assist_rev = _dec(stats.get("assisted_revenue", 0)) or Decimal(0)
        assist_wins = int(stats.get("assisted_wins", 0))
        hurdle = be_roas if (be_roas is not None and be_roas > 0) else fallback_target_roas

        if ch in ("unknown", "") or partial or unk_q > 0:
            action = "HOLD_DATA"
            reasons = []
            if ch in ("unknown", ""):
                reasons.append("unattributed_channel")
            if partial:
                reasons.append("crm_snapshot_partial_reconcile_first")
            if unk_q > 0:
                reasons.append(f"unknown_qualification_count:{unk_q}")
            decisions[ch] = {
                "action": action,
                "reasons": reasons,
                "observed_spend": None if spend is None else str(spend),
                "observed_revenue": str(rev),
                "observed_roas": None if roas is None else str(roas),
                "hurdle_roas": str(hurdle),
                "recommended_budget": "0.00",
            }
            continue

        if spend is None or spend == 0:
            if wins > 0 or qualified > 0 or assist_wins > 0:
                action = "TEST_ORGANIC"
                reasons = ["organic_or_assist_traction_with_zero_paid_spend"]
            else:
                action = "MONITOR"
                reasons = ["no_observed_spend_or_wins"]
            decisions[ch] = {
                "action": action,
                "reasons": reasons,
                "observed_spend": "0" if spend == 0 else None,
                "observed_revenue": str(rev),
                "observed_roas": None,
                "assisted_revenue": str(assist_rev),
                "hurdle_roas": str(hurdle),
                "recommended_budget": "0.00",
            }
            continue

        # Channel has observed paid spend > 0 and clean qualification
        if wins >= min_wins and roas is not None and roas >= hurdle:
            action = "SCALE"
            reasons = [f"roas_{roas}_meets_hurdle_{hurdle}_with_{wins}_wins"]
            # Diminishing-returns efficiency weight: sqrt(ROAS / hurdle) * sqrt(wins)
            eff = math.sqrt(float(roas / hurdle)) * math.sqrt(max(1, wins))
            scale_weights[ch] = Decimal(str(round(eff, 6)))
        elif qualified == 0 and wins == 0 and assist_wins == 0:
            action = "STOP"
            reasons = ["zero_qualified_leads_and_zero_wins_on_paid_spend"]
        else:
            action = "FIX"
            reasons = []
            if wins < min_wins:
                reasons.append(f"wins_below_min_threshold({wins}<{min_wins})")
            if roas is not None and roas < hurdle:
                reasons.append(f"roas_{roas}_below_hurdle_{hurdle}")
            if assist_wins > 0:
                reasons.append(f"note_assisted_wins:{assist_wins}_rev:{assist_rev}")

        decisions[ch] = {
            "action": action,
            "reasons": reasons,
            "observed_spend": str(spend),
            "observed_revenue": str(rev),
            "observed_roas": None if roas is None else str(roas),
            "assisted_revenue": str(assist_rev),
            "hurdle_roas": str(hurdle),
            "recommended_budget": "0.00",
        }

    # Distribute deployable budget across SCALE channels with max_share cap
    allocated = {ch: Decimal("0.00") for ch in scale_weights}
    unallocated_hold = Decimal("0.00")

    if scale_weights and deployable > 0:
        remaining = deployable
        cap = _q2(deployable * max_share)
        active = dict(scale_weights)
        # Water-filling loop respects per-channel max_share cap cleanly
        while active and remaining > Decimal("0.00"):
            w_sum = sum(active.values(), Decimal("0"))
            if w_sum <= 0:
                break
            capped_this_round = []
            tentative = {}
            for ch, w in active.items():
                share = _q2(remaining * w / w_sum)
                if allocated[ch] + share >= cap:
                    capped_this_round.append(ch)
                else:
                    tentative[ch] = share
            if capped_this_round:
                for ch in capped_this_round:
                    add = cap - allocated[ch]
                    allocated[ch] = cap
                    remaining -= add
                    del active[ch]
            else:
                for ch, share in tentative.items():
                    allocated[ch] += share
                    remaining -= share
                # Reconcile any +/- 0.01 rounding residual on top-weighted uncapped channel
                if remaining != Decimal("0.00") and active:
                    top_ch = max(active, key=lambda c: active[c])
                    if allocated[top_ch] + remaining <= cap:
                        allocated[top_ch] += remaining
                        remaining = Decimal("0.00")
                break
        if remaining > Decimal("0.00"):
            unallocated_hold = _q2(remaining)
    else:
        unallocated_hold = deployable

    for ch, amt in allocated.items():
        decisions[ch]["recommended_budget"] = str(_q2(amt))

    total_allocated = sum(allocated.values(), Decimal("0.00"))
    return {
        "brand": report.get("brand"),
        "period": sales.get("period"),
        "currency": currency,
        "partial_data_blocked": partial,
        "excluded_leads": excluded_leads,
        "excluded_deals": excluded_deals,
        "total_budget": str(_q2(budget)),
        "scale_allocated": str(_q2(total_allocated)),
        "experiment_reserve": str(_q2(reserve)),
        "unallocated_hold": str(_q2(unallocated_hold)),
        "channels": decisions,
        "note": "Recommendations reflect observed period efficiency only. Verify margin, capacity, attribution window and CRM hygiene before changing live ad spend.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("growth_output", help="Path to growth.py JSON output")
    parser.add_argument("--total-budget", required=True, help="Total next-period budget in campaign currency")
    parser.add_argument("--reserve-pct", default="0.15", help="Experiment reserve share (default 0.15)")
    parser.add_argument("--max-share", default="0.65", help="Max share of deployable budget for any single channel (default 0.65)")
    parser.add_argument("--min-wins", type=int, default=1, help="Minimum won deals required to qualify for SCALE")
    parser.add_argument("--target-roas", default="2.0", help="Fallback hurdle ROAS if gross_margin_pct was not supplied")
    parser.add_argument("--out", help="Optional output JSON path")
    args = parser.parse_args()

    try:
        with open(args.growth_output, encoding="utf-8-sig") as f:
            report = json.load(f)
        plan = allocate_budget(
            report, args.total_budget, _dec(args.reserve_pct),
            _dec(args.max_share), args.min_wins, _dec(args.target_roas),
        )
        rendered = json.dumps(plan, indent=2, ensure_ascii=False)
        if args.out:
            os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
            with open(args.out, "w", encoding="utf-8") as f:
                f.write(rendered + "\n")
            print(json.dumps({"written": args.out, "scale_allocated": plan["scale_allocated"], "unallocated_hold": plan["unallocated_hold"]}, indent=2))
        else:
            print(rendered)
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as err:
        sys.exit("Budget error: " + str(err))


if __name__ == "__main__":
    main()
