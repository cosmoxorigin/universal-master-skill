"""Local JSON campaign audit & analytics engine. Standard library only. No state or network."""
import argparse
import sys
import json
from datetime import date
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from content_qa import audit, clean


def need(row, key):
    v = row[key]
    if not isinstance(v,str) or not v.strip():
        raise ValueError("Expected nonempty text for "+key)
    return v.strip()


def number(v):
    if isinstance(v, bool):
        raise ValueError("Use finite nonnegative quantities")
    x = Decimal(str(v))
    if not x.is_finite() or x<0:
        raise ValueError("Use finite nonnegative quantities")
    return x


def integer(v, label):
    if type(v) is not int or v<0:
        raise ValueError("Expected nonnegative integer for "+label)
    return v


def ratio(a,b):
    return round(a/b,2) if a is not None and b else None


def normalize_channel_map(raw, label, parser):
    if not isinstance(raw,dict):
        raise ValueError(label+" must be an object mapping channel to value")
    out = {}
    for key,v in raw.items():
        if not isinstance(key,str) or not key.strip() or key!=key.strip():
            raise ValueError("Invalid "+label+" channel")
        norm = clean(key)
        if norm in out:
            raise ValueError("Duplicate "+label+" channel after normalization: "+norm)
        out[norm] = parser(v)
    return out


def trend(t, today):
    result = {k:need(t,k) for k in ("topic","source","metric")}
    result["channel"] = clean(need(t,"channel"))
    days = t["days"]
    if type(days) is not int or days<=0:
        raise ValueError("days must be positive")
    raw_points = t["points"]
    if not isinstance(raw_points,list) or not raw_points:
        raise ValueError("Supply observations ending on or before as_of")
    points = []
    for p in raw_points:
        if not isinstance(p,list) or len(p)!=2:
            raise ValueError("Each trend point must be [ISO date, value]")
        points.append((date.fromisoformat(p[0]),number(p[1])))
    if any(d>today for d,_ in points):
        raise ValueError("Supply observations ending on or before as_of")
    result.update(last_end=points[-1][0].isoformat(),days=days,windows=len(points))
    if len(points)==1:
        result["signal"]="baseline_only"
    elif t.get("comparable") is not True or any((b[0]-a[0]).days!=days for a,b in zip(points,points[1:])):
        result["signal"]="check_comparability"
    else:
        seq=[v for _,v in points]
        prev,now=seq[-2:]
        result.update(change=now-prev,change_pct=ratio((now-prev)*100,prev))
        if len(seq)>=3 and seq[-3]<prev<now:
            result["signal"]="two_increases"
        elif len(seq)>=3 and seq[-3]>prev>now:
            result["signal"]="two_declines"
        elif len(seq)>=3 and prev>seq[-3] and now<=seq[-3]:
            result["signal"]="spike_reversed"
        else:
            result["signal"]="up" if now>prev else "down" if now<prev else "flat"
    return result


def sales(data):
    # Snapshot records already assigned to one acquisition channel per lead.
    currency, period, model = (need(data,k) for k in ("currency","period","attribution"))
    leads, deals = defaultdict(set), defaultdict(set)
    first_touches = defaultdict(set)
    deal_assists = defaultdict(set)
    costs = normalize_channel_map(data.get("spend",{}), "spend", number)
    sessions_map = normalize_channel_map(
        data.get("sessions",{}), "sessions", lambda v: integer(v, "sessions"))
    opps_map = normalize_channel_map(
        data.get("eligible_opportunities",{}), "eligible_opportunities",
        lambda v: integer(v, "eligible_opportunities"))
    margin_pct = None
    if "gross_margin_pct" in data and data["gross_margin_pct"] is not None:
        margin_pct = number(data["gross_margin_pct"])
        if margin_pct > Decimal(100):
            raise ValueError("gross_margin_pct must be between 0 and 100")

    for s in data["sales"]:
        lead, ch = need(s,"lead_id"), clean(need(s,"channel"))
        q=s["qualified"]
        if q is not None and type(q) is not bool:
            raise ValueError("qualified must be true, false or null")
        leads[lead].add((ch,q))
        if "first_touch" in s and s["first_touch"] is not None:
            first_touches[lead].add(clean(need(s,"first_touch")))
        if "deal_id" in s:
            deal_id = need(s,"deal_id")
            deals[deal_id].add((lead,ch,number(s["revenue"])))
            if "assists" in s and s["assists"] is not None:
                if not isinstance(s["assists"],list):
                    raise ValueError("assists must be a list of channel names")
                for raw_a in s["assists"]:
                    if not isinstance(raw_a,str) or not raw_a.strip():
                        raise ValueError("Each assist entry must be a nonempty channel string")
                    norm_a = clean(raw_a)
                    if norm_a != ch:
                        deal_assists[deal_id].add(norm_a)
        elif "revenue" in s:
            raise ValueError("Revenue needs a unique won deal ID")
        elif s.get("assists"):
            raise ValueError("assists require a deal_id")

    bad_leads={k for k,v in leads.items() if len(v)!=1}
    bad_deals={k for k,v in deals.items() if len(v)!=1 or any(x[0] in bad_leads for x in v)}
    affected_channels={ch for k in bad_leads for ch,_ in leads[k]}
    warnings=[]
    def blank():
        return dict(leads=0,qualified=0,unknown_qualification=0,wins=0,revenue=Decimal(0))
    buckets=defaultdict(blank)
    ft_counts=defaultdict(int)
    assist_wins=defaultdict(int)
    assist_rev=defaultdict(Decimal)

    for key,values in leads.items():
        if key in bad_leads:
            continue
        ch,q=next(iter(values))
        row=buckets[ch]
        row["leads"]+=1
        row["qualified"]+=int(q is True)
        row["unknown_qualification"]+=int(q is None)
        ft_set = first_touches.get(key)
        if ft_set:
            if len(ft_set)==1:
                ft_counts[next(iter(ft_set))]+=1
            else:
                warnings.append("conflicting_first_touch:"+key)

    for key,values in deals.items():
        if key not in bad_deals:
            lead,ch,v=next(iter(values))
            buckets[ch]["wins"]+=1
            buckets[ch]["revenue"]+=v
            if next(iter(leads[lead]))[1] is False:
                warnings.append("won_deal_on_disqualified_lead:"+key)
            for a_ch in deal_assists.get(key,()):
                assist_wins[a_ch]+=1
                assist_rev[a_ch]+=v

    all_channels = set(buckets)|set(costs)|set(sessions_map)|set(opps_map)|set(ft_counts)|set(assist_wins)
    for ch in all_channels:
        _ = buckets[ch]
    for ch in costs:
        buckets[ch]["spend"]=costs[ch]
    for ch in sessions_map:
        buckets[ch]["sessions"]=sessions_map[ch]
    for ch in opps_map:
        buckets[ch]["eligible_opportunities"]=opps_map[ch]

    has_touch = bool(first_touches or deal_assists)
    for ch,r in buckets.items():
        cpql_blocked = (ch in affected_channels) or bool(r["unknown_qualification"])
        r["cost_per_qualified"]=None if cpql_blocked else ratio(costs.get(ch),r["qualified"])
        if ch in costs and costs[ch] > 0 and ch not in affected_channels:
            r["roas"]=ratio(r["revenue"], costs[ch])
        else:
            r["roas"]=None
        r["aov"]=ratio(r["revenue"], r["wins"])
        r["revenue_per_lead"]=ratio(r["revenue"], r["leads"])
        if ch in opps_map:
            r["close_rate"]=ratio(Decimal(r["wins"]), Decimal(opps_map[ch]))
        if ch in sessions_map and sessions_map[ch] > 0:
            r["lead_rate_pct"]=ratio(Decimal(r["leads"])*100, Decimal(sessions_map[ch]))
        if margin_pct is not None:
            gp = round(r["revenue"]*margin_pct/Decimal(100),2)
            r["gross_profit"]=gp
            r["breakeven_roas"]=ratio(Decimal(100), margin_pct) if margin_pct > 0 else None
            if ch in costs and costs[ch] > 0 and ch not in affected_channels:
                r["contribution_after_spend"]=gp-costs[ch]
        if has_touch:
            r["first_touch_leads"]=ft_counts.get(ch,0)
            r["assisted_wins"]=assist_wins.get(ch,0)
            r["assisted_revenue"]=assist_rev.get(ch,Decimal(0))

    total_leads=sum(r["leads"] for r in buckets.values())
    total_q=sum(r["qualified"] for r in buckets.values())
    total_unk=sum(r["unknown_qualification"] for r in buckets.values())
    total_wins=sum(r["wins"] for r in buckets.values())
    total_rev=sum((r["revenue"] for r in buckets.values()), Decimal(0))
    total_spend=sum(costs.values(), Decimal(0)) if costs else None
    totals = dict(
        leads=total_leads,
        qualified=total_q,
        unknown_qualification=total_unk,
        wins=total_wins,
        revenue=total_rev,
        spend=total_spend,
        cost_per_qualified=None if (bad_leads or total_unk or total_spend is None) else ratio(total_spend, total_q),
        roas=None if (bad_leads or bad_deals or total_spend is None or total_spend==0) else ratio(total_rev, total_spend),
        aov=ratio(total_rev, total_wins),
    )
    if opps_map:
        total_opps=sum(opps_map.values())
        totals["eligible_opportunities"]=total_opps
        totals["close_rate"]=ratio(Decimal(total_wins), Decimal(total_opps))
    if margin_pct is not None:
        totals["gross_margin_pct"]=margin_pct
        totals["gross_profit"]=round(total_rev*margin_pct/Decimal(100),2)
        if total_spend is not None and not bad_leads and not bad_deals:
            totals["contribution_after_spend"]=totals["gross_profit"]-total_spend

    return dict(currency=currency,period=period,attribution=model,channels=dict(buckets),
                totals=totals,excluded_leads=sorted(bad_leads),excluded_deals=sorted(bad_deals),
                warnings=sorted(warnings),partial=bool(bad_leads or bad_deals))


def _opt_dec(val):
    if val is None:
        return None
    return Decimal(str(val))


def _dec_delta(cur, prev):
    c, p = _opt_dec(cur), _opt_dec(prev)
    if c is None or p is None:
        return None
    return round(c - p, 2)


def compare_baseline(current, baseline):
    if not isinstance(baseline,dict):
        raise ValueError("Baseline JSON must be an object")
    for field in ("brand","market","language"):
        if baseline.get(field) != current.get(field):
            raise ValueError(f"Baseline {field} mismatch: {baseline.get(field)!r} vs {current.get(field)!r}")
    out = {"baseline_as_of": baseline.get("as_of"), "current_as_of": current.get("as_of")}
    if "sales" in current and "sales" in baseline:
        if current["sales"].get("currency") != baseline["sales"].get("currency"):
            raise ValueError("Baseline currency mismatch")
        if current["sales"].get("attribution") != baseline["sales"].get("attribution"):
            raise ValueError("Baseline attribution mismatch")
        cur_ch = current["sales"].get("channels",{})
        prv_ch = baseline["sales"].get("channels",{})
        ch_deltas = {}
        regressions = []
        for ch in sorted(set(cur_ch)|set(prv_ch)):
            c, p = cur_ch.get(ch,{}), prv_ch.get(ch,{})
            d = {
                "leads_delta": _dec_delta(c.get("leads",0), p.get("leads",0)),
                "qualified_delta": _dec_delta(c.get("qualified",0), p.get("qualified",0)),
                "wins_delta": _dec_delta(c.get("wins",0), p.get("wins",0)),
                "revenue_delta": _dec_delta(c.get("revenue",0), p.get("revenue",0)),
                "spend_delta": _dec_delta(c.get("spend"), p.get("spend")),
                "roas_delta": _dec_delta(c.get("roas"), p.get("roas")),
                "cost_per_qualified_delta": _dec_delta(c.get("cost_per_qualified"), p.get("cost_per_qualified")),
            }
            ch_deltas[ch] = d
            if d["revenue_delta"] is not None and d["revenue_delta"] < 0:
                regressions.append(f"{ch}:revenue_down")
            if d["roas_delta"] is not None and d["roas_delta"] < 0:
                regressions.append(f"{ch}:roas_down")
            if d["cost_per_qualified_delta"] is not None and d["cost_per_qualified_delta"] > 0:
                regressions.append(f"{ch}:cpql_up")
        out["sales_channels"] = ch_deltas
        out["regressions"] = regressions
    if "assets" in current and "assets" in baseline:
        cur_a = {a["id"]: a for a in current["assets"] if isinstance(a,dict) and "id" in a}
        prv_a = {a["id"]: a for a in baseline["assets"] if isinstance(a,dict) and "id" in a}
        asset_changes = []
        for aid in sorted(set(cur_a)|set(prv_a)):
            c, p = cur_a.get(aid), prv_a.get(aid)
            if c is None:
                asset_changes.append({"id": aid, "status": "removed"})
            elif p is None:
                asset_changes.append({"id": aid, "status": "added", "priority": c.get("priority")})
            else:
                new_b = sorted(set(c.get("blockers",[])) - set(p.get("blockers",[])))
                res_b = sorted(set(p.get("blockers",[])) - set(c.get("blockers",[])))
                if new_b or res_b or c.get("priority") != p.get("priority"):
                    asset_changes.append({
                        "id": aid,
                        "status": "changed",
                        "priority_from": p.get("priority"),
                        "priority_to": c.get("priority"),
                        "new_blockers": new_b,
                        "resolved_blockers": res_b,
                    })
        out["assets"] = asset_changes
    return out


def run(data, baseline=None):
    today=date.fromisoformat(data["as_of"])
    result={k:need(data,k) for k in ("brand","market","language","as_of")}
    if not any(data.get(k) for k in ("assets","trends","sales","spend")):
        raise ValueError("Supply assets, trends or a CRM snapshot")
    for key in ("assets","trends","sales"):
        if key not in data:
            continue
        if not isinstance(data[key],list):
            raise ValueError("Use an array for "+key)
        for row in data[key]:
            for field in ("brand","market","language","currency","period","attribution"):
                if field in row and row[field]!=data.get(field):
                    raise ValueError("Mixed "+field+" groups must be split")
    if "assets" in data:
        result["assets"]=audit(data,today)
    if "trends" in data:
        result["trends"]=[trend(t,today) for t in data["trends"]]
    if "sales" in data:
        result["sales"]=sales(data)
    elif "spend" in data:
        raise ValueError("Spend requires a sales snapshot")
    if baseline is not None:
        result["comparison"]=compare_baseline(result,baseline)
    return result


def unique(items):
    obj={}
    for k,v in items:
        if k in obj:
            raise ValueError("Duplicate JSON field: "+k)
        obj[k]=v
    return obj


def no_nonfinite(token):
    raise ValueError("Non-finite JSON constant: "+token)


def _load_json(path):
    if path=="-":
        raw=sys.stdin.read()
    else:
        with open(path,encoding="utf-8-sig") as f:
            raw=f.read()
    return json.loads(raw,object_pairs_hook=unique,parse_float=Decimal,parse_constant=no_nonfinite)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",help="Campaign JSON file path, or - for stdin")
    parser.add_argument("--baseline",help="Optional prior growth.py output JSON for run-over-run comparison")
    args=parser.parse_args()
    try:
        data=_load_json(args.input)
        base=_load_json(args.baseline) if args.baseline else None
        if args.input=="-" and args.baseline=="-":
            raise ValueError("Cannot read both input and baseline from stdin")
        print(json.dumps(run(data,base),default=str,ensure_ascii=False,indent=2,allow_nan=False))
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,ArithmeticError,OSError,InvalidOperation) as err:
        sys.exit("Review input: "+str(err))
