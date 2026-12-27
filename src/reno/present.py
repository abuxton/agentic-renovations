"""Build a presentation site for a project: an overview page plus one page per option and per phase.

Content comes from `design/presentation.yaml` (narrative, phases, costs) and the plan YAML files it
names; charts are drawn here as self-contained SVG so the pages work offline.
"""

from __future__ import annotations

import datetime as dt
from html import escape
from pathlib import Path

import yaml

from reno.costs import COSTS_FILE, Costs, apply_to_presentation, load_costs, typed_figures
from reno.model3d import build_mesh, to_isometric_svg
from reno.plan import load_plan, polygon_area
from reno.render import changed_levels, plan_changes, render_svg

CSS = """
.viz-root{color-scheme:light;--surface-1:#fcfcfb;--surface-2:#f3f2ef;--text-primary:#0b0b0b;
--text-secondary:#52514e;--text-muted:#7a7975;--rule:#e2e1dc;--series-1:#2a78d6;--series-1-strong:#184f95;
--band:#2a78d61f;--good:#0ca30c;--critical:#d03b3b}
@media (prefers-color-scheme: dark){:root:where(:not([data-theme="light"])) .viz-root{color-scheme:dark;
--surface-1:#1a1a19;--surface-2:#242422;--text-primary:#f0efec;--text-secondary:#c3c2b7;--text-muted:#9a998f;
--rule:#383835;--series-1:#3987e5;--series-1-strong:#86b6ef;--band:#3987e533}}
body{margin:0;font-family:system-ui,-apple-system,sans-serif;background:var(--surface-1);color:var(--text-primary)}
main{max-width:1280px;margin:0 auto;padding:24px 32px 64px}
a{color:var(--series-1)}nav{font-size:13px;margin-bottom:12px;color:var(--text-secondary)}
h1{margin:0 0 4px;font-size:28px}h2{margin:36px 0 8px;font-size:20px;border-bottom:1px solid var(--rule);padding-bottom:4px}
h3{margin:0 0 6px;font-size:16px}.lead{font-size:16px;color:var(--text-secondary);max-width:900px}
.disclaimer{font-size:12px;color:var(--text-muted);border-left:3px solid var(--rule);padding-left:8px;margin:12px 0}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:16px}
.card{border:1px solid var(--rule);border-radius:8px;padding:12px;background:var(--surface-2)}
.card svg.plan{width:100%;height:auto;background:#fff;border-radius:4px}
.badge{display:inline-block;font-size:11px;font-weight:600;padding:2px 8px;border-radius:10px;
border:1px solid var(--series-1);color:var(--series-1);margin-left:6px;vertical-align:middle}
.badge.selected{background:var(--series-1);color:#fff}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px;align-items:start}
@media (max-width:900px){.grid2{grid-template-columns:1fr}}
.figure{border:1px solid var(--rule);border-radius:8px;padding:12px;background:var(--surface-2)}
.figure svg{width:100%;height:auto}.figure .plan{background:#fff;border-radius:4px}
.caption{font-size:12px;color:var(--text-secondary);margin-top:6px}
table{border-collapse:collapse;font-size:13px;margin:8px 0}th,td{border:1px solid var(--rule);padding:4px 8px;text-align:left}
th{background:var(--surface-2)}td.num{text-align:right;font-variant-numeric:tabular-nums}
.pos{color:var(--good)}.neg{color:var(--critical)}ul.tight li{margin:3px 0}
.kpis{display:flex;gap:24px;flex-wrap:wrap;margin:12px 0}.kpi{min-width:160px}
.kpi .v{font-size:26px;font-weight:650;font-variant-numeric:tabular-nums}.kpi .l{font-size:12px;color:var(--text-secondary)}
details{margin:6px 0}summary{cursor:pointer;color:var(--text-secondary);font-size:13px}
svg.chart text{fill:var(--text-primary)}svg.chart .muted{fill:var(--text-secondary)}svg.chart .axis{stroke:var(--rule)}
.figure svg.plan{display:block;max-width:980px;margin:0 auto}.card svg.plan{max-height:420px}
"""


def _money(v: float) -> str:
    if abs(v) < 1000:
        return f"£{v:,.0f}"
    return f"£{v / 1000:,.0f}k" if v % 1000 == 0 else f"£{v / 1000:,.1f}k"


def _date(v) -> dt.date:
    return v if isinstance(v, dt.date) else dt.date.fromisoformat(str(v))


def page(title: str, body: str, nav: str = "") -> str:
    return (
        "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>{escape(title)}</title><style>{CSS}</style></head>"
        f"<body class='viz-root'><main>{nav}{body}</main></body></html>\n"
    )


def _list(items) -> str:
    return "<ul class='tight'>" + "".join(f"<li>{escape(str(i))}</li>" for i in items) + "</ul>" if items else ""


# ---------------------------------------------------------------- charts (self-contained SVG)

HATCH = (
    "<defs><pattern id='hatch' width='6' height='6' patternUnits='userSpaceOnUse' "
    "patternTransform='rotate(45)'><rect width='6' height='6' fill='var(--surface-1)'/>"
    "<line x1='0' y1='0' x2='0' y2='6' stroke='var(--series-1)' stroke-width='2'/></pattern></defs>"
)


def timeline_svg(phases: list[dict], highlight: str | None = None, width: int = 1100) -> str:
    """Gantt of phases; funded = solid, later = hatched outline. Phase names are direct labels."""
    rows = [p for p in phases if p.get("start") and p.get("end")]
    if not rows:
        return ""
    start = min(_date(p["start"]) for p in rows).replace(day=1)
    end = max(_date(p["end"]) for p in rows)
    label_w, row_h, top = 230, 30, 28
    span = (end - start).days or 1
    plot_w = width - label_w - 20
    height = top + row_h * len(rows) + 10

    def x(d: dt.date) -> float:
        return label_w + (d - start).days / span * plot_w

    parts = [HATCH]
    m = start
    while m <= end:  # month grid, labelled every quarter
        xm = x(m)
        parts.append(f"<line class='axis' x1='{xm:.1f}' y1='{top - 6}' x2='{xm:.1f}' y2='{height - 6}'/>")
        near_quarter = m == start and m.month not in (1, 4, 7, 10) and (m.month % 3 == 0)
        if m.month in (1, 4, 7, 10) or (m == start and not near_quarter):
            parts.append(f"<text class='muted' x='{xm + 3:.1f}' y='{top - 10}' font-size='11'>{m:%b %Y}</text>")
        m = (m.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    for i, p in enumerate(rows):
        y = top + i * row_h + 5
        a, b = _date(p["start"]), _date(p["end"])
        funded = p.get("funded", True)
        fill = "var(--series-1)" if funded else "url(#hatch)"
        stroke = "var(--series-1-strong)" if highlight == p["id"] else "var(--series-1)"
        sw = 3 if highlight == p["id"] else 1.5
        weight = "700" if highlight == p["id"] else "500"
        parts.append(
            f"<text x='{label_w - 8}' y='{y + 15}' font-size='13' text-anchor='end' font-weight='{weight}'>"
            f"{escape(p['id'])} {escape(p['name'])}</text>"
            f"<rect x='{x(a):.1f}' y='{y}' width='{max(x(b) - x(a), 4):.1f}' height='{row_h - 10}' rx='4' "
            f"fill='{fill}' stroke='{stroke}' stroke-width='{sw}'>"
            f"<title>{escape(p['name'])}: {a:%d %b %Y} – {b:%d %b %Y}"
            f"{'' if funded else ' (not yet funded; dates illustrative)'}</title></rect>"
        )
    return (
        f"<svg viewBox='0 0 {width} {height}' class='chart' role='img' aria-label='Programme by phase'>"
        + "".join(parts) + "</svg>"
    )


def range_svg(rows: list[dict], budget: dict | None = None, width: int = 1100) -> str:
    """Point (expected) + whisker (low–high) per row; optional budget band on rows marked `budget: true`."""
    label_w, row_h, top = 230, 34, 26
    hi = max(r["cost"]["high"] for r in rows)
    if budget:
        hi = max(hi, budget["high"])
    hi *= 1.08
    plot_w = width - label_w - 90
    height = top + row_h * len(rows) + 8

    def x(v: float) -> float:
        return label_w + v / hi * plot_w

    parts = []
    step = 50000 if hi > 150000 else 25000
    v = 0
    while v <= hi:
        parts.append(f"<line class='axis' x1='{x(v):.1f}' y1='{top - 6}' x2='{x(v):.1f}' y2='{height - 4}'/>"
                     f"<text class='muted' x='{x(v):.1f}' y='{top - 10}' font-size='11' text-anchor='middle'>"
                     f"{_money(v)}</text>")
        v += step
    labelled = False
    for i, r in enumerate(rows):
        y = top + i * row_h + row_h / 2
        c = r["cost"]
        if budget and r.get("budget"):
            parts.append(
                f"<rect x='{x(budget['low']):.1f}' y='{y - row_h / 2 + 3:.1f}' "
                f"width='{x(budget['high']) - x(budget['low']):.1f}' height='{row_h - 6}' fill='var(--band)'>"
                f"<title>Budget {_money(budget['low'])}–{_money(budget['high'])}</title></rect>"
                + ("" if labelled else
                   f"<text class='muted' x='{x(budget['low']) + 3:.1f}' y='{y + row_h / 2 - 1:.1f}' font-size='10'>"
                   f"budget {_money(budget['low'])}–{_money(budget['high'])}</text>")
            )
            labelled = True
        solid = r.get("funded", True)
        parts.append(
            f"<text x='{label_w - 8}' y='{y + 4:.1f}' font-size='13' text-anchor='end'"
            f"{' font-weight=\"650\"' if r.get('budget') else ''}>{escape(r['label'])}</text>"
            f"<line x1='{x(c['low']):.1f}' y1='{y:.1f}' x2='{x(c['high']):.1f}' y2='{y:.1f}' "
            f"stroke='var(--series-1)' stroke-width='2'/>"
            f"<line x1='{x(c['low']):.1f}' y1='{y - 6:.1f}' x2='{x(c['low']):.1f}' y2='{y + 6:.1f}' stroke='var(--series-1)' stroke-width='2'/>"
            f"<line x1='{x(c['high']):.1f}' y1='{y - 6:.1f}' x2='{x(c['high']):.1f}' y2='{y + 6:.1f}' stroke='var(--series-1)' stroke-width='2'/>"
            f"<circle cx='{x(c['expected']):.1f}' cy='{y:.1f}' r='6' "
            f"fill='{'var(--series-1)' if solid else 'var(--surface-1)'}' stroke='var(--surface-1)' stroke-width='2'>"
            f"<title>{escape(r['label'])}: low {_money(c['low'])}, expected {_money(c['expected'])}, "
            f"high {_money(c['high'])}</title></circle>"
            + ("" if solid else f"<circle cx='{x(c['expected']):.1f}' cy='{y:.1f}' r='5' fill='none' "
                                f"stroke='var(--series-1)' stroke-width='2'/>")
            + f"<text x='{x(c['high']) + 8:.1f}' y='{y + 4:.1f}' font-size='12' font-weight='600'>"
            f"{_money(c['expected'])}</text>"
        )
    return f"<svg viewBox='0 0 {width} {height}' class='chart' role='img' aria-label='Cost ranges'>{''.join(parts)}</svg>"


def bars_svg(items: list[dict], width: int = 620, max_rows: int = 10) -> str:
    """Horizontal bars, largest first; extra rows fold into 'Other'."""
    rows = sorted(items, key=lambda r: -r["amount"])
    if len(rows) > max_rows:
        rows = rows[: max_rows - 1] + [{"label": "Other", "amount": sum(r["amount"] for r in rows[max_rows - 1:])}]
    label_w, row_h = 190, 24
    top_v = max(r["amount"] for r in rows) or 1
    plot_w = width - label_w - 70
    height = row_h * len(rows) + 6
    parts = []
    for i, r in enumerate(rows):
        y = i * row_h + 4
        w = max(r["amount"] / top_v * plot_w, 2)
        parts.append(
            f"<text x='{label_w - 8}' y='{y + 13}' font-size='12' text-anchor='end'>"
            f"{escape(r['label'][:1].upper() + r['label'][1:])}</text>"
            f"<rect x='{label_w}' y='{y}' width='{w:.1f}' height='{row_h - 6}' rx='4' fill='var(--series-1)'>"
            f"<title>{escape(r['label'])}: {_money(r['amount'])}</title></rect>"
            f"<text class='muted' x='{label_w + w + 6:.1f}' y='{y + 13}' font-size='12'>{_money(r['amount'])}</text>"
        )
    return f"<svg viewBox='0 0 {width} {height}' class='chart' role='img' aria-label='Cost by trade'>{''.join(parts)}</svg>"


def waterfall_svg(steps: list[dict], width: int = 620) -> str:
    """Bridge from works to total: each step floats from the running sum; the total is a full bar."""
    label_w, row_h = 190, 26
    total = sum(s["amount"] for s in steps)
    plot_w = width - label_w - 80
    height = row_h * (len(steps) + 1) + 6

    def x(v: float) -> float:
        return label_w + v / total * plot_w

    parts, run = [], 0.0
    for i, s in enumerate(steps):
        y = i * row_h + 4
        parts.append(
            f"<text x='{label_w - 8}' y='{y + 14}' font-size='12' text-anchor='end'>"
            f"{'' if i == 0 else '+ '}{escape(s['label'])}</text>"
            f"<rect x='{x(run):.1f}' y='{y}' width='{max(x(run + s['amount']) - x(run), 2):.1f}' height='{row_h - 8}' "
            f"rx='3' fill='var(--series-1)'><title>{escape(s['label'])}: {_money(s['amount'])}</title></rect>"
            f"<text class='muted' x='{x(run + s['amount']) + 6:.1f}' y='{y + 14}' font-size='12'>{_money(s['amount'])}</text>"
        )
        run += s["amount"]
    y = len(steps) * row_h + 4
    parts.append(
        f"<text x='{label_w - 8}' y='{y + 14}' font-size='12' font-weight='650' text-anchor='end'>= Total</text>"
        f"<rect x='{label_w}' y='{y}' width='{plot_w:.1f}' height='{row_h - 8}' rx='3' fill='var(--series-1-strong)'>"
        f"<title>Total {_money(total)}</title></rect>"
        f"<text x='{x(total) + 6:.1f}' y='{y + 14}' font-size='12' font-weight='650'>{_money(total)}</text>"
    )
    return f"<svg viewBox='0 0 {width} {height}' class='chart' role='img' aria-label='Cost build-up'>{''.join(parts)}</svg>"


def _table(headers: list[str], rows: list[list], num_cols: set[int] = frozenset(),
           raw_cols: set[int] = frozenset()) -> str:
    """HTML table; cells are escaped except columns in `raw_cols` (pre-built HTML such as links)."""
    head = "".join(f"<th>{escape(h)}</th>" for h in headers)

    def cell(j: int, c) -> str:
        text = str(c) if j in raw_cols else escape(str(c))
        return f"<td class='num'>{text}</td>" if j in num_cols else f"<td>{text}</td>"

    body = "".join("<tr>" + "".join(cell(j, c) for j, c in enumerate(r)) + "</tr>" for r in rows)
    return f"<table><tr>{head}</tr>{body}</table>"


# ---------------------------------------------------------------- plans

def _plan_figure(plan: dict, base: dict | None, caption: str, levels: list[str] | None = None) -> str:
    if levels is None and base is not None:
        levels = changed_levels(plan_changes(plan, base)) or None
    svg = render_svg(plan, base, levels=levels).replace("<svg ", "<svg class='plan' ", 1)
    return f"<div class='figure'>{svg}<div class='caption'>{escape(caption)}</div></div>"


def _iso_figure(plan: dict, level: str, caption: str) -> str:
    single = {**plan, "levels": [lv for lv in plan["levels"] if lv["id"] == level]}
    if not single["levels"]:
        return ""
    svg = to_isometric_svg(build_mesh(single, cutaway=1.2)).replace("<svg ", "<svg class='plan' ", 1)
    return f"<div class='figure'>{svg}<div class='caption'>{escape(caption)}</div></div>"


def _area_table(plan: dict, base: dict, levels: list[str]) -> str:
    def areas(p: dict) -> dict:
        return {(lv["id"], r["id"]): (r["name"], polygon_area(r["polygon"]))
                for lv in p["levels"] if lv["id"] in levels for r in lv["rooms"]}

    new, old = areas(plan), areas(base)
    rows = []
    for key in list(new) + [k for k in old if k not in new]:
        name = (new.get(key) or old.get(key))[0]
        a_new = new[key][1] if key in new else 0.0
        a_old = old[key][1] if key in old else 0.0
        status = "new" if key not in old else "removed" if key not in new else (
            "changed" if abs(a_new - a_old) > 0.05 else "")
        rows.append([name, f"{a_old:.1f}" if key in old else "–", f"{a_new:.1f}" if key in new else "–",
                     f"{a_new - a_old:+.1f}", status])
    tot_new, tot_old = sum(v[1] for v in new.values()), sum(v[1] for v in old.values())
    rows.append(["Total", f"{tot_old:.1f}", f"{tot_new:.1f}", f"{tot_new - tot_old:+.1f}", ""])
    return _table(["Room", "Existing m²", "This plan m²", "Change m²", ""], rows, {1, 2, 3})


# ---------------------------------------------------------------- shared blocks

def _cost_block(item: dict) -> str:
    """Cost KPIs, build-up waterfall and trade bars for a phase or a costed option."""
    if not item.get("cost"):
        return ""
    c = item["cost"]
    out = (
        f"<h2>Cost</h2><div class='kpis'>"
        f"<div class='kpi'><div class='v'>{_money(c['expected'])}</div><div class='l'>expected, incl. contingency + VAT</div></div>"
        f"<div class='kpi'><div class='v'>{_money(c['low'])} – {_money(c['high'])}</div><div class='l'>low – high</div></div></div>"
    )
    charts = ""
    if item.get("buildup"):
        charts += (f"<div class='figure'><h3>How the total builds up (expected)</h3>{waterfall_svg(item['buildup'])}"
                   f"<div class='caption'>From the cost of the works to the all-in total.</div></div>")
    if item.get("breakdown"):
        charts += (f"<div class='figure'><h3>Cost by trade (expected, ex VAT, before markups)</h3>"
                   f"{bars_svg(item['breakdown'])}<div class='caption'>{escape(item.get('breakdown_note', ''))}</div></div>")
    if charts:
        out += f"<div class='grid2'>{charts}</div>"
    if item.get("breakdown"):
        out += "<details><summary>Table view</summary>" + _table(
            ["Trade", "Expected ex VAT"],
            [[r["label"], _money(r["amount"])] for r in sorted(item["breakdown"], key=lambda r: -r["amount"])],
            {1}) + "</details>"
    if item.get("cost_page"):
        out += f"<p><a href='{escape(item['cost_page'])}'>See every line, its low, medium and high figures and their sources</a></p>"
    return out


def _comparison(options: list[dict]) -> str:
    """Side-by-side comparison of costed options: a cost-range chart plus a facts table (one column per option)."""
    costed = [o for o in options if o.get("cost")]
    if not costed:
        return ""
    chart = range_svg([{"label": f"{o['id']} {o['title']}", "cost": o["cost"],
                        "funded": o.get("funded", True)} for o in costed])
    labels: list[str] = []
    for o in costed:
        labels += [f["label"] for f in o.get("facts", []) if f["label"] not in labels]
    head = ["", *[f"<a href='option-{escape(o['id'])}.html'>{escape(o['id'])} {escape(o['title'])}</a>" for o in costed]]
    rows = [["Expected cost (low – high)", *[f"{_money(o['cost']['expected'])} ({_money(o['cost']['low'])} – "
                                             f"{_money(o['cost']['high'])})" for o in costed]]]
    for lab in labels:
        rows.append([lab, *[next((str(f["value"]) for f in o.get("facts", []) if f["label"] == lab), "–") for o in costed]])
    table = ("<table><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>"
             + "".join("<tr>" + "".join(f"<td>{escape(c)}</td>" for c in r) + "</tr>" for r in rows) + "</table>")
    return (f"<div class='figure'>{chart}<div class='caption'>Dot = expected, whisker = low–high, incl. contingency "
            f"and VAT. Hollow dot = not yet funded.</div></div>{table}")


def _running_total(data: dict, budget: dict | None) -> str:
    """Cumulative cost after each phase against the budget band, plus any savings options."""
    rt = data.get("running_total")
    if not rt:
        return ""
    rows = [{"label": r["label"], "cost": r["cost"], "budget": True} for r in rt]
    out = (f"<h2>Running total against budget</h2><div class='figure'>{range_svg(rows, budget)}<div class='caption'>"
           f"Cumulative cost after each phase. Shaded band = budget.</div></div>")
    sv = data.get("savings")
    if sv:
        out += (f"<p>{escape(sv.get('intro', ''))}</p>"
                + _table(["Option", "Saving (expected, all-in)", "What it costs the brief"],
                         [[s["option"], _money(s["saving"]), s.get("cost_to_brief", "")] for s in sv["items"]], {1}))
    return out


# ---------------------------------------------------------------- pages

def build_presentation(project: Path, data: dict, costs: Costs | None = None) -> dict[str, str]:
    """Return {relative filename: html} for the presentation folder. `costs` replaces the costs typed in `data`."""
    cost_note = ""
    if costs:
        typed = typed_figures(data) if costs.overridden else []
        data = apply_to_presentation(data, costs)
        cost_note = "<p><a href='costs.html'>Every cost line and where its figures come from</a></p>"
        if typed:
            cost_note += ("<p class='disclaimer'>You have replaced some sourced prices with your own. These parts of this page "
                          f"were typed in and don't include them: {escape(', '.join(typed))}.</p>")
    base = load_plan(project / data.get("base_plan", "plan.yaml"))
    budget = data.get("budget")
    phases = data.get("phases", [])
    options = data.get("options", [])
    plans = {p: load_plan(project / p) for p in
             {o["plan"] for o in options} | {ph["plan"] for ph in phases if ph.get("plan")}}
    up = "../"
    pages: dict[str, str] = {}
    disclaimer = f"<p class='disclaimer'>{escape(data.get('disclaimer', ''))}</p>" if data.get("disclaimer") else ""

    def nav(current: str) -> str:
        items = [("Overview", "index.html")] + ([("Costs", "costs.html")] if costs else [])
        items += [(f"Option {o['id']}", f"option-{o['id']}.html") for o in options]
        items += [(f"Phase {p['id']}", f"phase-{p['id']}.html") for p in phases]
        return "<nav>" + " · ".join(
            f"<strong>{escape(label)}</strong>" if label == current else f"<a href='{href}'>{escape(label)}</a>"
            for label, href in items) + "</nav>"

    # ---- overview
    cost_rows = []
    if data.get("budget_check"):
        bc = data["budget_check"]
        cost_rows.append({"label": bc["label"], "cost": bc["cost"], "budget": True})
    cost_rows += [{"label": f"{p['id']} {p['name']}", "cost": p["cost"], "funded": p.get("funded", True)}
                  for p in phases if p.get("cost")]

    kpis = "".join(f"<div class='kpi'><div class='v'>{escape(k['value'])}</div><div class='l'>{escape(k['label'])}</div></div>"
                   for k in data.get("kpis", []))
    option_cards = []
    for o in options:
        plan = plans[o["plan"]]
        svg = render_svg(plan, base, levels=changed_levels(plan_changes(plan, base)) or None)
        badge = {"selected": "<span class='badge selected'>Selected</span>",
                 "recommended": "<span class='badge'>Recommended</span>"}.get(o.get("status"), "")
        price = (f"Expected {_money(o['cost']['expected'])}" if o.get("cost")
                 else f"Relative cost {escape(o.get('relative_cost', ''))}")
        option_cards.append(
            f"<div class='card'><h3><a href='option-{o['id']}.html'>Option {escape(o['id'])}: {escape(o['title'])}</a>"
            f"{badge}</h3>{svg.replace('<svg ', '<svg class=\"plan\" ', 1)}"
            f"<p>{escape(o.get('summary', ''))}</p><p class='caption'>{price}"
            f" · changes highlighted against the existing plan</p></div>"
        )
    phase_rows = [[p["id"], p["name"], f"{_date(p['start']):%d %b %Y} – {_date(p['end']):%d %b %Y}" if p.get("start") else "",
                   _money(p["cost"]["expected"]) if p.get("cost") else "", "yes" if p.get("funded", True) else "later"]
                  for p in phases]
    phase_table = _table(["Phase", "Name", "Dates", "Expected cost", "In budget"], [
        [f"<a href='phase-{escape(r[0])}.html'>{escape(r[0])}</a>"] + r[1:] for r in phase_rows], {3}, {0})
    links = "".join(f"<li><a href='{up}{escape(lk['href'])}'>{escape(lk['label'])}</a></li>" for lk in data.get("links", []))
    sel = next((o for o in options if o.get("status") == "selected"), None)
    final_plan = next((ph["plan"] for ph in reversed(phases) if ph.get("plan")), sel["plan"] if sel else None)
    final_fig = (_plan_figure(plans[final_plan], base,
                              "Finished house after all phases, changes highlighted against the existing plan")
                 if final_plan else "")
    overview = (
        f"<h1>{escape(data['title'])}</h1><p class='lead'>{escape(data.get('subtitle', ''))}</p>{disclaimer}"
        f"<div class='kpis'>{kpis}</div>{_list(data.get('summary', []))}"
        f"<h2>The finished house</h2>{final_fig}"
        f"<h2>Programme</h2><div class='figure'>{timeline_svg(phases)}<div class='caption'>Solid = funded now; "
        f"hatched = later, dates illustrative. Hover a bar for dates.</div></div>{phase_table}"
        f"<h2>Cost against budget</h2>{cost_note}<div class='figure'>{range_svg(cost_rows, budget)}<div class='caption'>"
        f"Dot = expected, whisker = low–high, all incl. contingency and VAT. Shaded band = budget. "
        f"Hollow dot = not yet funded.</div></div>"
        f"<details><summary>Table view</summary>{_table(['Item', 'Low', 'Expected', 'High'], [[r['label'], _money(r['cost']['low']), _money(r['cost']['expected']), _money(r['cost']['high'])] for r in cost_rows], {1, 2, 3})}</details>"
        + _running_total(data, budget)
        + f"<h2>{escape(data.get('options_heading', 'Layout options'))}</h2>"
        + (f"<p class='lead'>{escape(data['options_intro'])}</p>" if data.get("options_intro") else "")
        + _comparison(options)
        + f"<div class='cards'>{''.join(option_cards)}</div>"
        + (f"<h2>Key risks</h2>{_list(data.get('risks', []))}" if data.get("risks") else "")
        + (f"<h2>Documents</h2><ul class='tight'>{links}</ul>" if links else "")
    )
    pages["index.html"] = page(data["title"], overview, nav("Overview"))

    # ---- option pages
    for o in options:
        plan = plans[o["plan"]]
        lv = changed_levels(plan_changes(plan, base)) or [plan["levels"][0]["id"]]
        badge = {"selected": " (selected)", "recommended": " (recommended)"}.get(o.get("status"), "")
        related = [p for p in phases if p.get("option") == o["id"]]
        body = (
            f"<h1>Option {escape(o['id'])}: {escape(o['title'])}{badge}</h1>"
            f"<p class='lead'>{escape(o.get('summary', ''))}</p>{disclaimer}"
            f"<div class='grid2'>{_plan_figure(plan, base, 'Changes against the existing plan', lv)}"
            f"{_iso_figure(plan, lv[0], '3D cutaway, walls capped at 1.2 m')}</div>"
            f"<div class='grid2'><div><h2>Pros</h2>{_list(o.get('pros', []))}</div>"
            f"<div><h2>Cons</h2>{_list(o.get('cons', []))}</div></div>"
            f"<h2>Change requests implemented</h2>{_list(o.get('crs', []))}"
            + (_cost_block(o) if o.get("cost") else
               f"<p>Relative cost: <strong>{escape(o.get('relative_cost', ''))}</strong>"
               + (" · detailed cost: see the phase pages" if related else "") + "</p>")
            + (f"<h2>At a glance</h2>{_table(['', ''], [[f['label'], f['value']] for f in o['facts']])}"
               if o.get("facts") else "")
            + f"<h2>Room areas</h2>{_area_table(plan, base, lv)}"
        )
        if related:
            body += f"<h2>Phases for this option</h2><div class='figure'>{timeline_svg(related)}</div>"
            body += _list([f"Phase {p['id']} {p['name']}: {p.get('summary', '')}" for p in related])
        review = Path(o["plan"]).stem + "-review.html"
        if (project / review).exists():
            body += f"<p><a href='{up}{review}'>Check against the source sheet (review page)</a></p>"
        pages[f"option-{o['id']}.html"] = page(f"Option {o['id']}", body, nav(f"Option {o['id']}"))

    # ---- phase pages
    prev_plan = base
    prev_name = "existing plan"
    for p in phases:
        plan = plans.get(p.get("plan")) if p.get("plan") else None
        figs = ""
        if plan:
            lv = changed_levels(plan_changes(plan, base)) or None
            if prev_plan is base:  # first phase that changes the plan: one drawing + 3D
                figs = (
                    f"<div class='grid2'>{_plan_figure(plan, base, 'Changes made in this phase (vs the existing plan)', lv)}"
                    f"{_iso_figure(plan, (lv or [plan['levels'][0]['id']])[0], '3D cutaway after this phase, walls capped at 1.2 m')}</div>"
                )
            else:
                figs = (
                    f"<div class='grid2'>{_plan_figure(plan, prev_plan, f'Changes made in this phase (vs the {prev_name})', lv)}"
                    f"{_plan_figure(plan, base, 'Cumulative changes vs the existing plan', lv)}</div>"
                )
            prev_plan, prev_name = plan, f"plan after phase {p['id']}"
        cost = _cost_block(p)
        if p.get("variants"):
            chosen = [o for o in options if o["id"] in p["variants"]]
            cost += (f"<h2>Ways to build it</h2>" + _comparison(chosen)
                     + "<div class='cards'>" + "".join(
                         f"<div class='card'><h3><a href='option-{escape(o['id'])}.html'>{escape(o['id'])}: "
                         f"{escape(o['title'])}</a></h3>{_plan_figure(plans[o['plan']], base, 'Changes vs the existing plan')}"
                         f"<p>{escape(o.get('summary', ''))}</p></div>" for o in chosen) + "</div>")
        dates = (f"{_date(p['start']):%d %b %Y} – {_date(p['end']):%d %b %Y}" if p.get("start") else "")
        body = (
            f"<h1>Phase {escape(p['id'])}: {escape(p['name'])}</h1>"
            f"<p class='lead'>{escape(p.get('summary', ''))}</p>{disclaimer}"
            f"<p><strong>{escape(dates)}</strong>{'' if p.get('funded', True) else ' · not yet funded, dates illustrative'}</p>"
            f"<div class='figure'>{timeline_svg(phases, highlight=p['id'])}</div>"
            f"{figs}<div class='grid2'><div><h2>Scope</h2>{_list(p.get('scope', []))}</div>"
            f"<div><h2>Living in</h2><p>{escape(p.get('habitability', ''))}</p>"
            f"<h2>Gates and certificates</h2>{_list(p.get('gates', []))}</div></div>"
            + (f"<h2>Change requests</h2>{_list(p.get('crs', []))}" if p.get("crs") else "")
            + cost
        )
        pages[f"phase-{p['id']}.html"] = page(f"Phase {p['id']}", body, nav(f"Phase {p['id']}"))
    return pages


def write_presentation(project: Path, data_path: Path, out_dir: Path) -> list[Path]:
    costs = load_costs(project) if (project / COSTS_FILE).is_file() else None
    pages = build_presentation(project, yaml.safe_load(data_path.read_text()), costs)
    if costs:
        from reno.costs_report import build_cost_pages  # imports this module for its page shell

        pages |= build_cost_pages(costs, dt.date.today())
    return write_pages(pages, out_dir)


def write_pages(pages: dict[str, str], out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, html in pages.items():
        (out_dir / name).write_text(html, encoding="utf-8")
        written.append(out_dir / name)
    return written
