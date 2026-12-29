"""Self-contained interactive HTML Executive Marketing Dashboard generator.

Combines growth.py output with optional budget.py, recycle.py, experiment.py,
seo_audit.py and ledger.py JSON files into a single offline HTML file (PDF print-ready)
with inline SVG charts, dark/light toggle, interactive tabs and strict HTML escaping.
Standard library only.
"""
import argparse
import html
import json
import os
import sys
from decimal import Decimal


UI_STRINGS = {
    "en": {
        "title": "Executive Growth Report",
        "revenue": "Attributed Revenue",
        "spend": "Total Spend",
        "roas": "Blended ROAS",
        "cpql": "Cost / Qualified Lead",
        "wins": "Unique Wins",
        "profit": "Contribution After Spend",
        "tab_channels": "Channels & Budget",
        "tab_seo": "SEO / GEO & Assets",
        "tab_actions": "Actions, Alerts & Tests",
        "partial_warn": "PARTIAL DATA WARNING: Excluded or conflicting CRM records detected. Reconcile before scaling budget.",
        "chart_title": "Channel Performance: Attributed vs Assisted Revenue & Spend",
        "trend_title": "Multi-Run Revenue Trend (Ledger History)",
        "print_btn": "Print / Save PDF",
        "theme_btn": "Toggle Theme",
    },
    "hi": {
        "title": "एग्ज़िक्यूटिव ग्रोथ रिपोर्ट",
        "revenue": "कुल एट्रिब्यूटेड रेवेन्यू",
        "spend": "कुल खर्च",
        "roas": "ब्लेंडेड ROAS",
        "cpql": "लागत / क्वालिफाइड लीड",
        "wins": "कुल डील्स (Wins)",
        "profit": "खर्च के बाद योगदान",
        "tab_channels": "चैनल और बजट",
        "tab_seo": "SEO / GEO और एसेट्स",
        "tab_actions": "अगले कदम, अलर्ट व टेस्ट",
        "partial_warn": "आंशिक डेटा चेतावनी: CRM में कन्फ़्लिक्ट या एक्सक्लूडेड रिकॉर्ड्स हैं। बजट बढ़ाने से पहले मिलान करें।",
        "chart_title": "चैनल प्रदर्शन: एट्रिब्यूटेड बनाम असिस्टेड रेवेन्यू व खर्च",
        "trend_title": "मल्टी-रन रेवेन्यू ट्रेंड",
        "print_btn": "प्रिंट / PDF सेव करें",
        "theme_btn": "थीम बदलें",
    },
    "hinglish": {
        "title": "Executive Growth Report",
        "revenue": "Attributed Revenue",
        "spend": "Total Spend",
        "roas": "Blended ROAS",
        "cpql": "Cost / Qualified Lead",
        "wins": "Unique Wins",
        "profit": "Contribution After Spend",
        "tab_channels": "Channels & CEO Budget",
        "tab_seo": "SEO / GEO & Assets",
        "tab_actions": "Next Actions, Alerts & Tests",
        "partial_warn": "PARTIAL DATA WARNING: CRM mein conflicting ya excluded records mile hain. Budget scale karne se pehle reconcile karein.",
        "chart_title": "Channel Performance: Attributed vs Assisted Revenue & Spend",
        "trend_title": "Multi-Run Revenue Trend",
        "print_btn": "Print / Save PDF",
        "theme_btn": "Theme Badlein",
    },
}


def _e(val):
    return html.escape("" if val is None else str(val), quote=True)


def _num(val):
    if val is None:
        return 0.0
    try:
        return float(Decimal(str(val)))
    except Exception:
        return 0.0


def _fmt_money(val, currency):
    if val is None:
        return "N/A"
    try:
        d = Decimal(str(val))
        return f"{_e(currency)} {d:,.2f}" if d != int(d) else f"{_e(currency)} {int(d):,}"
    except Exception:
        return _e(val)


def _svg_channel_chart(channels, currency):
    items = []
    for ch, s in sorted(channels.items()):
        if not isinstance(s, dict):
            continue
        items.append((ch, _num(s.get("revenue")), _num(s.get("assisted_revenue")), _num(s.get("spend"))))
    if not items:
        return "<p class='muted'>No channel data available.</p>"
    max_val = max([1.0] + [max(r, a, sp) for _, r, a, sp in items])
    row_h = 58
    pad_top, pad_left, pad_right = 34, 130, 140
    chart_w = 780
    bar_area = chart_w - pad_left - pad_right
    svg_h = pad_top + len(items) * row_h + 20

    parts = [
        f'<svg viewBox="0 0 {chart_w} {svg_h}" class="chart-svg" role="img" aria-label="Channel performance chart">',
        f'<g font-size="11" fill="currentColor" opacity="0.8">',
        f'<rect x="{pad_left}" y="8" width="12" height="10" rx="2" fill="#132B2B"/><text x="{pad_left+18}" y="17">Revenue</text>',
        f'<rect x="{pad_left+90}" y="8" width="12" height="10" rx="2" fill="#3C8D7E"/><text x="{pad_left+108}" y="17">Assisted Rev</text>',
        f'<rect x="{pad_left+206}" y="8" width="12" height="10" rx="2" fill="#C85A32"/><text x="{pad_left+224}" y="17">Spend</text>',
        "</g>",
    ]
    for i, (ch, rev, arev, sp) in enumerate(items):
        y = pad_top + i * row_h
        rw = max(2, int(round((rev / max_val) * bar_area))) if rev > 0 else 0
        aw = max(2, int(round((arev / max_val) * bar_area))) if arev > 0 else 0
        sw = max(2, int(round((sp / max_val) * bar_area))) if sp > 0 else 0
        parts.append(f'<text x="{pad_left-10}" y="{y+22}" text-anchor="end" font-size="13" font-weight="600" fill="currentColor">{_e(ch)}</text>')
        parts.append(f'<line x1="{pad_left}" y1="{y+46}" x2="{chart_w-20}" y2="{y+46}" stroke="currentColor" stroke-opacity="0.08"/>')
        if rw:
            parts.append(f'<rect x="{pad_left}" y="{y+4}" width="{rw}" height="12" rx="3" fill="#132B2B"/>')
            parts.append(f'<text x="{pad_left+rw+6}" y="{y+14}" font-size="11" fill="currentColor">{_e(currency)} {int(round(rev)):,}</text>')
        if aw:
            parts.append(f'<rect x="{pad_left}" y="{y+19}" width="{aw}" height="10" rx="3" fill="#3C8D7E"/>')
            parts.append(f'<text x="{pad_left+aw+6}" y="{y+28}" font-size="10" fill="currentColor" opacity="0.8">+{int(round(arev)):,} assist</text>')
        if sw:
            parts.append(f'<rect x="{pad_left}" y="{y+32}" width="{sw}" height="9" rx="3" fill="#C85A32"/>')
            parts.append(f'<text x="{pad_left+sw+6}" y="{y+40}" font-size="10" fill="#C85A32">{int(round(sp)):,} spend</text>')
    parts.append("</svg>")
    return "".join(parts)


def _svg_trend_sparkline(history, currency):
    series = (history or {}).get("series", [])
    pts = [(s.get("as_of", ""), _num(s.get("revenue"))) for s in series if s.get("revenue") is not None]
    if len(pts) < 2:
        return ""
    w, h = 780, 150
    pl, pr, pt, pb = 60, 30, 20, 30
    max_v = max([1.0] + [v for _, v in pts])
    coords = []
    for idx, (_, v) in enumerate(pts):
        x = pl + (w - pl - pr) * idx / (len(pts) - 1)
        y = h - pb - (h - pt - pb) * (v / max_v)
        coords.append((round(x, 1), round(y, 1)))
    poly = " ".join(f"{x},{y}" for x, y in coords)
    dots = "".join(
        f'<circle cx="{x}" cy="{y}" r="4.5" fill="#C85A32"/>'
        f'<text x="{x}" y="{h-10}" text-anchor="middle" font-size="10" fill="currentColor" opacity="0.75">{_e(pts[i][0])}</text>'
        f'<text x="{x}" y="{max(12, y-9)}" text-anchor="middle" font-size="10" font-weight="600" fill="currentColor">{int(round(pts[i][1])):,}</text>'
        for i, (x, y) in enumerate(coords)
    )
    return (
        f'<div class="card"><h3>Revenue History ({_e(currency)})</h3>'
        f'<svg viewBox="0 0 {w} {h}" class="chart-svg">'
        f'<polyline fill="none" stroke="#132B2B" stroke-width="3" points="{poly}"/>'
        f'{dots}</svg></div>'
    )


def _badge(action):
    a = str(action or "").upper()
    cls = "b-neutral"
    if a in ("SCALE", "VARIANT_WINNER", "3-MONITOR_OR_COLLECT", "OK"):
        cls = "b-good"
    elif a in ("FIX", "TEST_ORGANIC", "2-REVIEW", "INCONCLUSIVE", "MEDIUM"):
        cls = "b-warn"
    elif a in ("STOP", "HOLD_DATA", "1-FIX", "HIGH", "SRM_WARNING_DO_NOT_TRUST", "VARIANT_LOSER", "LIFT_WITH_GUARDRAIL_BREACH"):
        cls = "b-bad"
    return f'<span class="badge {cls}">{_e(action)}</span>'


def build_html(growth, budget=None, recycle=None, experiment=None, seo=None, history=None, alerts=None, locale="en"):
    t = UI_STRINGS.get(locale, UI_STRINGS["en"])
    brand = growth.get("brand", "Unknown Brand")
    market = growth.get("market", "")
    lang = growth.get("language", "")
    as_of = growth.get("as_of", "")
    sales = growth.get("sales", {})
    totals = sales.get("totals", {})
    currency = sales.get("currency", "")
    period = sales.get("period", "")
    partial = bool(sales.get("partial", False))

    kpis = [
        (t["revenue"], _fmt_money(totals.get("revenue"), currency)),
        (t["spend"], _fmt_money(totals.get("spend"), currency)),
        (t["roas"], "N/A" if totals.get("roas") is None else f"{_e(totals.get('roas'))}x"),
        (t["cpql"], _fmt_money(totals.get("cost_per_qualified"), currency)),
        (t["wins"], f"{_e(totals.get('wins', 0))} / {_e(totals.get('leads', 0))} leads"),
        (t["profit"], _fmt_money(totals.get("contribution_after_spend"), currency)),
    ]
    kpi_html = "".join(
        f'<div class="kpi"><div class="kpi-label">{_e(label)}</div><div class="kpi-val">{val}</div></div>'
        for label, val in kpis
    )

    partial_banner = f'<div class="alert-banner">{_e(t["partial_warn"])}</div>' if partial else ""

    # Channels + CEO Budget table
    budget_ch = (budget or {}).get("channels", {})
    ch_rows = []
    for ch, s in sorted(sales.get("channels", {}).items()):
        b_info = budget_ch.get(ch, {})
        action_cell = _badge(b_info["action"]) if b_info.get("action") else "—"
        rec_budget = _fmt_money(b_info["recommended_budget"], currency) if "recommended_budget" in b_info else "—"
        ch_rows.append(
            f"<tr><td><strong>{_e(ch)}</strong></td>"
            f"<td>{_e(s.get('leads', 0))} ({_e(s.get('qualified', 0))} Q)</td>"
            f"<td>{_e(s.get('wins', 0))}</td>"
            f"<td>{_fmt_money(s.get('revenue'), currency)}</td>"
            f"<td>{_fmt_money(s.get('assisted_revenue'), currency) if 'assisted_revenue' in s else '—'}</td>"
            f"<td>{_fmt_money(s.get('spend'), currency)}</td>"
            f"<td>{'N/A' if s.get('roas') is None else _e(s.get('roas')) + 'x'}</td>"
            f"<td>{_fmt_money(s.get('cost_per_qualified'), currency)}</td>"
            f"<td>{action_cell}</td>"
            f"<td>{rec_budget}</td></tr>"
        )
    budget_summary = ""
    if budget:
        budget_summary = (
            f'<div class="pill-row">'
            f'<span>Total Next Budget: <strong>{_fmt_money(budget.get("total_budget"), currency)}</strong></span>'
            f'<span>Scale Allocated: <strong>{_fmt_money(budget.get("scale_allocated"), currency)}</strong></span>'
            f'<span>Experiment Reserve: <strong>{_fmt_money(budget.get("experiment_reserve"), currency)}</strong></span>'
            f'<span>Unallocated Hold: <strong>{_fmt_money(budget.get("unallocated_hold"), currency)}</strong></span>'
            f'</div>'
        )

    # Assets & SEO/GEO section
    asset_rows = []
    for a in growth.get("assets", []):
        bl = ", ".join(a.get("blockers", [])) or "None"
        rv = ", ".join(a.get("review", [])) or "None"
        gap = a.get("search", {}).get("baseline_click_gap", "—")
        asset_rows.append(
            f"<tr><td><strong>{_e(a.get('id'))}</strong></td>"
            f"<td>{_e(a.get('channel'))}</td>"
            f"<td>{_badge(a.get('priority'))}</td>"
            f"<td>{_e(bl)}</td><td>{_e(rv)}</td><td>{_e(gap)}</td></tr>"
        )
    seo_block = ""
    if seo:
        sm = seo.get("sitemap", {})
        gs = seo.get("geo_seo", {})
        seo_items = []
        if sm:
            seo_items.append(f"<li>Sitemap URLs: <strong>{_e(sm.get('unique_urls', sm.get('child_sitemaps', 0)))}</strong> • Stale: <strong>{_e(len(sm.get('stale_urls', [])))}</strong> • Hreflang issues: <strong>{_e(len(sm.get('hreflang_issues', [])))}</strong></li>")
        if gs:
            seo_items.append(f"<li>Audited Pages: <strong>{_e(gs.get('page_count', 0))}</strong> • Orphan Pages: <strong>{_e(len(gs.get('orphan_pages', [])))}</strong> • Cannibalization Clusters: <strong>{_e(len(gs.get('cannibalization_clusters', [])))}</strong></li>")
            for p in gs.get("pages", [])[:15]:
                schemas = ", ".join(p.get("schema_types", [])) or "None"
                recs = ", ".join(p.get("recommendations", [])[:3]) or "Clean"
                seo_items.append(f"<li><code>{_e(p.get('url'))}</code> — Schema: <strong>{_e(schemas)}</strong> | Inbound: {_e(p.get('inbound_internal_links', 0))} | Next: {_e(recs)}</li>")
        seo_block = f'<div class="card"><h3>Deep SEO / GEO &amp; Sitemap Audit</h3><ul>{"".join(seo_items)}</ul></div>'

    # Actions, Recycle, Experiment, Alerts
    action_blocks = []
    if alerts and alerts.get("alerts"):
        lis = "".join(
            f"<li>{_badge(al.get('severity'))} <strong>{_e(al.get('code'))}</strong> — {_e(al.get('detail'))}</li>"
            for al in alerts["alerts"]
        )
        action_blocks.append(f'<div class="card"><h3>Active Governance &amp; Expiry Alerts ({len(alerts["alerts"])})</h3><ul>{lis}</ul></div>')
    if recycle:
        w_lis = "".join(
            f"<li>{_badge('SCALE')} <strong>{_e(w.get('channel'))}</strong> ({_e(w.get('reason'))}) — Revenue: {_fmt_money(w.get('revenue'), currency)}</li>"
            for w in recycle.get("winners", [])
        ) or "<li class='muted'>No verified winners eligible for recycling yet.</li>"
        r_lis = "".join(
            f"<li>{_badge(r.get('priority'))} <strong>{_e(r.get('type'))}</strong> on <code>{_e(r.get('target'))}</code>: {_e(r.get('action'))}</li>"
            for r in recycle.get("remediation", [])
        ) or "<li class='muted'>No remediation tasks queued.</li>"
        action_blocks.append(f'<div class="card"><h3>Verified Winners ({len(recycle.get("winners", []))}) &amp; Remix Queue ({len(recycle.get("queue", []))} drafts)</h3><ul>{w_lis}</ul><h4>Remediation Queue</h4><ul>{r_lis}</ul></div>')
    if experiment:
        action_blocks.append(
            f'<div class="card"><h3>A/B Experiment Evaluation</h3>'
            f'<p>Verdict: {_badge(experiment.get("verdict"))} &nbsp;|&nbsp; Method: <code>{_e(experiment.get("method"))}</code> &nbsp;|&nbsp; '
            f'Lift: <strong>{_e(experiment.get("lift_abs_pp"))} pp</strong> (rel: {_e(experiment.get("lift_rel_pct"))}%) &nbsp;|&nbsp; '
            f'p-value: <strong>{_e(experiment.get("p_value"))}</strong> &nbsp;|&nbsp; 95% CI: {_e(experiment.get("ci_abs_pp"))}</p></div>'
        )
    if not action_blocks:
        action_blocks.append('<div class="card"><p class="muted">Pass optional --recycle, --experiment, or --alerts JSON files to populate this tab.</p></div>')

    return f"""<!doctype html>
<html lang="{_e(locale if locale != 'hinglish' else 'en')}">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>{_e(t['title'])} — {_e(brand)}</title>
<style>
:root {{ --bg:#FAF4E7; --surface:#FFFFFF; --ink:#132B2B; --muted:#566665; --accent:#C85A32; --border:rgba(19,43,43,0.12); }}
[data-theme="dark"] {{ --bg:#0F1E1E; --surface:#172C2C; --ink:#FAF4E7; --muted:#B2C0BE; --accent:#E68A57; --border:rgba(250,244,231,0.14); }}
* {{ box-sizing:border-box; }}
body {{ margin:0; font-family:system-ui,-apple-system,"Segoe UI","Noto Sans Devanagari",sans-serif; background:var(--bg); color:var(--ink); line-height:1.5; }}
.wrap {{ max-width:1120px; margin:0 auto; padding:28px 20px 60px; }}
header {{ display:flex; flex-wrap:wrap; justify-content:space-between; align-items:flex-end; gap:16px; border-bottom:3px solid var(--accent); padding-bottom:16px; margin-bottom:22px; }}
h1 {{ margin:0; font-size:28px; letter-spacing:-0.02em; }}
.meta {{ color:var(--muted); font-size:13px; margin-top:4px; }}
.btn-row {{ display:flex; gap:8px; }}
button {{ background:var(--ink); color:var(--bg); border:none; padding:8px 14px; border-radius:8px; font-weight:600; cursor:pointer; font-size:13px; }}
button.ghost {{ background:transparent; color:var(--ink); border:1px solid var(--border); }}
.alert-banner {{ background:#FEE2E2; color:#991B1B; border-left:4px solid #DC2626; padding:12px 16px; border-radius:8px; font-weight:600; margin-bottom:18px; }}
.kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(165px,1fr)); gap:12px; margin-bottom:22px; }}
.kpi {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:14px 16px; }}
.kpi-label {{ font-size:12px; color:var(--muted); text-transform:uppercase; letter-spacing:0.04em; }}
.kpi-val {{ font-size:22px; font-weight:800; margin-top:4px; }}
.tabs {{ display:flex; gap:8px; margin-bottom:16px; flex-wrap:wrap; }}
.tab-btn {{ background:var(--surface); color:var(--ink); border:1px solid var(--border); }}
.tab-btn.active {{ background:var(--accent); color:#FFFFFF; border-color:var(--accent); }}
.panel {{ display:none; }}
.panel.active {{ display:block; }}
.card {{ background:var(--surface); border:1px solid var(--border); border-radius:14px; padding:18px 20px; margin-bottom:16px; overflow-x:auto; }}
.card h3 {{ margin:0 0 12px; font-size:16px; }}
.chart-svg {{ width:100%; height:auto; display:block; }}
table {{ width:100%; border-collapse:collapse; font-size:13px; }}
th,td {{ text-align:left; padding:9px 10px; border-bottom:1px solid var(--border); white-space:nowrap; }}
th {{ font-size:11px; text-transform:uppercase; letter-spacing:0.04em; color:var(--muted); }}
.badge {{ display:inline-block; padding:2px 8px; border-radius:999px; font-size:11px; font-weight:700; }}
.b-good {{ background:#DCFCE7; color:#166534; }}
.b-warn {{ background:#FEF3C7; color:#92400E; }}
.b-bad {{ background:#FEE2E2; color:#991B1B; }}
.b-neutral {{ background:rgba(128,128,128,0.18); color:var(--ink); }}
.pill-row {{ display:flex; flex-wrap:wrap; gap:14px; margin-bottom:12px; font-size:13px; }}
.muted {{ color:var(--muted); }}
ul {{ margin:6px 0 0; padding-left:20px; }}
li {{ margin:5px 0; }}
footer {{ margin-top:28px; font-size:12px; color:var(--muted); border-top:1px solid var(--border); padding-top:12px; }}
@media print {{ .btn-row,.tabs {{ display:none!important; }} .panel {{ display:block!important; page-break-inside:avoid; }} body {{ background:#FFF; color:#000; }} }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>{_e(t['title'])}: {_e(brand)}</h1>
      <div class="meta">Market: {_e(market)} &bull; Language: {_e(lang)} &bull; Period: {_e(period or 'N/A')} &bull; As of: {_e(as_of)} &bull; Attribution: {_e(sales.get('attribution', 'N/A'))}</div>
    </div>
    <div class="btn-row">
      <button class="ghost" onclick="toggleTheme()">{_e(t['theme_btn'])}</button>
      <button onclick="window.print()">{_e(t['print_btn'])}</button>
    </div>
  </header>

  {partial_banner}
  <section class="kpis">{kpi_html}</section>

  <nav class="tabs">
    <button class="tab-btn active" onclick="showTab('channels', this)">{_e(t['tab_channels'])}</button>
    <button class="tab-btn" onclick="showTab('seo', this)">{_e(t['tab_seo'])}</button>
    <button class="tab-btn" onclick="showTab('actions', this)">{_e(t['tab_actions'])}</button>
  </nav>

  <section id="tab-channels" class="panel active">
    <div class="card">
      <h3>{_e(t['chart_title'])}</h3>
      {_svg_channel_chart(sales.get('channels', {}), currency)}
    </div>
    {_svg_trend_sparkline(history, currency)}
    <div class="card">
      <h3>Channel Economics &amp; CEO Budget Split</h3>
      {budget_summary}
      <table>
        <thead><tr><th>Channel</th><th>Leads</th><th>Wins</th><th>Revenue</th><th>Assisted</th><th>Spend</th><th>ROAS</th><th>CPQL</th><th>CEO Action</th><th>Next Budget</th></tr></thead>
        <tbody>{''.join(ch_rows) or '<tr><td colspan="10" class="muted">No sales channels in snapshot.</td></tr>'}</tbody>
      </table>
    </div>
  </section>

  <section id="tab-seo" class="panel">
    <div class="card">
      <h3>Asset Audit Priority Queue ({len(growth.get('assets', []))})</h3>
      <table>
        <thead><tr><th>Asset ID</th><th>Channel</th><th>Priority</th><th>Blockers</th><th>Review Items</th><th>Click Gap</th></tr></thead>
        <tbody>{''.join(asset_rows) or '<tr><td colspan="6" class="muted">No assets in snapshot.</td></tr>'}</tbody>
      </table>
    </div>
    {seo_block}
  </section>

  <section id="tab-actions" class="panel">
    {''.join(action_blocks)}
  </section>

  <footer>Generated locally by Universal Master Skill (<code>scripts/report.py</code>). Observed figures only; untested items and partial flags remain explicit.</footer>
</div>
<script>
function showTab(id, btn){{
  document.querySelectorAll('.panel').forEach(p=>p.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(b=>b.classList.remove('active'));
  document.getElementById('tab-'+id).classList.add('active');
  btn.classList.add('active');
}}
function toggleTheme(){{
  var r=document.documentElement;
  r.setAttribute('data-theme', r.getAttribute('data-theme')==='dark'?'light':'dark');
}}
</script>
</body>
</html>
"""


def _load(path):
    if not path:
        return None
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--growth", required=True, help="growth.py output JSON path")
    parser.add_argument("--budget", help="Optional budget.py output JSON path")
    parser.add_argument("--recycle", help="Optional recycle.py output JSON path")
    parser.add_argument("--experiment", help="Optional experiment.py output JSON path")
    parser.add_argument("--seo", help="Optional seo_audit.py output JSON path")
    parser.add_argument("--history", help="Optional ledger.py history JSON path")
    parser.add_argument("--alerts", help="Optional ledger.py alerts JSON path")
    parser.add_argument("--locale", default="en", help="UI locale (en, hi, hinglish)")
    parser.add_argument("--out", required=True, help="Output HTML file path")
    args = parser.parse_args()

    try:
        html_doc = build_html(
            _load(args.growth), _load(args.budget), _load(args.recycle),
            _load(args.experiment), _load(args.seo), _load(args.history),
            _load(args.alerts), args.locale,
        )
        out_abs = os.path.abspath(args.out)
        os.makedirs(os.path.dirname(out_abs), exist_ok=True)
        with open(out_abs, "w", encoding="utf-8") as f:
            f.write(html_doc)
        print(json.dumps({"ok": True, "written": out_abs, "bytes": len(html_doc.encode("utf-8"))}, indent=2))
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as err:
        sys.exit("Report error: " + str(err))


if __name__ == "__main__":
    main()
