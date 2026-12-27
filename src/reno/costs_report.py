"""Show a sourced cost breakdown: as text for the terminal and as HTML pages (costs.html, costs-<option>.html)."""

from __future__ import annotations

from datetime import date
from html import escape

from reno.costs import LABELS, LEVELS, Costs, Line, Markup, coverage, gbp, stale_sources, totals
from reno.present import page, range_svg

VAT_WORDS = {"inclusive": "price includes VAT", "exclusive": "price excludes VAT",
             "unstated": "page doesn't say if VAT is included", "none": "no VAT charged"}
BACKING = (("vendor", "prices you found"), ("linked", "linked sources"),
           ("calculated", "midpoints of a linked range"), ("assumption", "assumptions, with no published price"), ("none", "no source recorded"))


def pounds(v: float) -> str:
    text = f"£{abs(v):,.0f}"
    return f"-{text}" if v <= -0.5 else text


rate = gbp


def quantity(line: Line) -> str:
    return f"{line.qty:,.2f}".rstrip("0").rstrip(".") + f" {line.unit}"


def percent(m: Markup) -> str:
    values = [f"{m.pct[k]:g}%" for k in LEVELS]
    return values[0] if len(set(values)) == 1 else " / ".join(values)


def _levels(levels: tuple[str, ...]) -> str:
    return "/".join(LABELS[k] for k in LEVELS if k in levels) or "compare"


def _override_change(costs: Costs, option_id: str) -> dict[str, float]:
    now, before = totals(costs, option_id)["total"], totals(costs, option_id, sourced=True)["total"]
    return {k: now[k] - before[k] for k in LEVELS}


def evidence(costs: Costs, option_id: str) -> str:
    share = coverage(costs, option_id)
    return ", ".join(f"{share[key]:.0%} {words}" for key, words in BACKING if share[key] >= 0.005)


def _details(parts: list[str]) -> str:
    return "; ".join(p for p in parts if p)


# ---------------------------------------------------------------- text

def _text_line(line: Line) -> list[str]:
    amounts = "".join(f"{pounds(line.amount(k)):>11}" for k in LEVELS)
    out = [f"  {line.item}  [{line.id}]", f"    {quantity(line):<40}{amounts}"]
    if line.qty != 1:
        out.append(f"    {'rate per ' + line.unit:<40}" + "".join(f"{rate(line.rate[k]):>11}" for k in LEVELS))
    if line.qty_from:
        out.append(f"    quantity: {line.qty_from}")
    if line.covers:
        out.append(f"    covers: {line.covers}")
    if line.override:
        o = line.override
        quoted = " / ".join(dict.fromkeys(rate(o.price[k]) for k in LEVELS))
        out.append(f"    YOUR PRICE {o.vendor}: {quoted} per {line.unit}, {VAT_WORDS[o.vat]}"
                   + (f", found {o.found}" if o.found else ""))
        if o.extra:
            out.append(f"      plus {rate(o.extra)} per {line.unit} for {o.extra_note or 'extras'}")
        out += [f"      {t}" for t in (o.note, o.url) if t]
        out.append(f"      replaces {' / '.join(pounds(line.amount(k, sourced=True)) for k in LEVELS)} from:")
    for s in line.sources:
        out.append(f"    {_levels(s.levels)}: {s.name}" + (f", {s.figure}" if s.figure else "")
                   + (f" ({VAT_WORDS[s.vat]})" if s.linked else ""))
        out += [f"      {t}" for t in (s.working, s.note, s.url) if t]
    for k in LEVELS:
        if line.backing(k) == "none":
            out.append(f"    {LABELS[k]}: no source recorded")
    return out


def _markup_text(label: str, m: Markup, amounts: dict[str, float]) -> list[str]:
    out = [f"  {label + ' ' + percent(m):<42}" + "".join(f"{pounds(amounts[k]):>11}" for k in LEVELS)]
    return out + [f"    {t}" for t in (m.why, m.url) if t]


def breakdown_text(costs: Costs, option_id: str, brief: bool = False, only: str | None = None) -> str:
    """Every line, then the steps from the works to the total. `only` shows a single line."""
    if only:
        return "\n".join([f"{'':<44}{'low':>11}{'medium':>11}{'high':>11}", *_text_line(costs.line(only))])
    t = totals(costs, option_id)
    out = [f"{costs.option(option_id).title}  [{option_id}]", f"{'':<44}{'low':>11}{'medium':>11}{'high':>11}"]

    def row(label: str, amounts: dict[str, float]) -> str:
        return f"  {label:<42}" + "".join(f"{pounds(amounts[k]):>11}" for k in LEVELS)

    def group(lines: list[Line]) -> None:
        trade = None
        for ln in lines:
            if ln.trade != trade:
                trade = ln.trade
                out.append(f"\n{trade.upper()}")
            if brief:
                mark = " *" if ln.override else ""
                out.append(row((ln.item if len(ln.item) <= 40 else ln.item[:37] + "...") + mark,
                               {k: ln.amount(k) for k in LEVELS}))
            else:
                out.extend(_text_line(ln))

    lines = costs.lines_for(option_id)
    group(_in_trade_order([ln for ln in lines if ln.group == "works" and ln.markups]))
    out += ["", row("Works, excluding VAT", t["works"])]
    out += _markup_text("Site set-up", costs.prelims, t["prelims"])
    group([ln for ln in lines if ln.group == "fees" and ln.markups])
    out += ["", *_markup_text("Contingency", costs.contingency, t["contingency"]), *_markup_text("VAT", costs.vat, t["vat"])]
    group([ln for ln in lines if not ln.markups])
    out += ["", row("TOTAL", t["total"])]
    if any(ln.override for ln in lines):
        out.append(row("change from your prices", _override_change(costs, option_id)))
    out.append(f"  Medium cost of the lines rests on: {evidence(costs, option_id)}")
    return "\n".join(out)


def _in_trade_order(lines: list[Line]) -> list[Line]:
    """Lines grouped by trade, trades in the order they first appear."""
    order = list(dict.fromkeys(ln.trade for ln in lines))
    return sorted(lines, key=lambda ln: order.index(ln.trade))


# ---------------------------------------------------------------- HTML

COSTS_CSS = """<style>.scroll{overflow-x:auto}table.costs{width:100%;min-width:860px}
table.costs td{vertical-align:top}table.costs .rate{display:block;font-size:11px;color:var(--text-muted)}
table.costs tr.trade th{font-size:14px;padding-top:12px}table.costs tr.sum td{font-weight:650;background:var(--surface-2)}
table.costs tr.total td{font-weight:700;font-size:15px;background:var(--surface-2);border-top:2px solid var(--text-primary)}
table.costs .src{font-size:12px;color:var(--text-secondary);max-width:460px}.src div{margin:0 0 6px}
.src strong{color:var(--text-primary)}.was{text-decoration:line-through;color:var(--text-muted);font-size:11px;display:block}
.flag{font-size:11px;font-weight:600;border:1px solid var(--critical);color:var(--critical);border-radius:10px;padding:0 6px}
.flag.calm{border-color:var(--text-muted);color:var(--text-secondary)}table.costs .qty{max-width:150px}
.yours{border-left:3px solid var(--series-1);padding-left:8px}</style>"""


def _link(name: str, url: str | None) -> str:
    return f"<a href='{escape(url, quote=True)}' rel='noopener noreferrer'>{escape(name)}</a>" if url else escape(name)


def _facts(*rows: list[str]) -> str:
    return "<br>".join(escape(t) for t in (_details(r) for r in rows) if t)


def _source_html(line: Line, today: date) -> str:
    out = []
    if line.override:
        o = line.override
        quoted = " / ".join(dict.fromkeys(rate(o.price[k]) for k in LEVELS))
        extra = f"plus {rate(o.extra)} for {o.extra_note or 'extras'}" if o.extra else ""
        out.append(f"<div class='yours'><strong>Your price:</strong> {_link(o.vendor, o.url)}, "
                   + escape(_details([f"{quoted} per {line.unit} ({VAT_WORDS[o.vat]})", extra, o.note,
                                      f"found {o.found}" if o.found else ""])) + "</div>")
    rows = []
    for s in line.sources:
        flags = "" if s.linked or not s.levels else f" <span class='flag{' calm' if s.calculated else ''}'>{'calculated' if s.calculated else 'assumption'}</span>"
        if s.is_stale(today):
            flags += " <span class='flag'>over a year old</span>"
        name = "" if s.name.lower() == "assumption" and flags else _link(s.name, s.url)
        rows.append(f"<div><strong>{escape(_levels(s.levels).capitalize())}:</strong> {name}{flags}<br>"
                    + _facts([s.figure, VAT_WORDS[s.vat] if s.linked else ""], [s.working], [s.note],
                             [f"published {s.published}" if s.published else "",
                              f"checked {s.accessed}" if s.accessed else ""]) + "</div>")
    if not line.override:
        rows += [f"<div><strong>{LABELS[k].capitalize()}:</strong> <span class='flag'>no source recorded</span></div>"
                 for k in LEVELS if line.backing(k) == "none"]
    if line.override and rows:
        return "".join(out) + f"<details><summary>Sources it replaces</summary>{''.join(rows)}</details>"
    return "".join(out + rows)


def _line_html(line: Line, today: date) -> str:
    cells = ""
    for k in LEVELS:
        was = f"<span class='was'>{pounds(line.amount(k, sourced=True))}</span>" if line.override else ""
        per = "" if line.qty == 1 else f"<span class='rate'>{rate(line.rate[k])} per {escape(line.unit)}</span>"
        cells += f"<td class='num'>{pounds(line.amount(k))}{was}{per}</td>"
    about = "".join(f"<span class='rate'>{escape(t)}</span>" for t in
                    (f"Covers: {line.covers}" if line.covers else "", f"Line id: {line.id}") if t)
    return (f"<tr id='{escape(line.id, quote=True)}'><td>{escape(line.item)}{about}</td>"
            f"<td class='qty'>{escape(quantity(line))}<span class='rate'>{escape(line.qty_from)}</span></td>{cells}"
            f"<td class='src'>{_source_html(line, today)}</td></tr>")


def _sum_html(label: str, amounts: dict[str, float], why: str = "", cls: str = "sum") -> str:
    cells = "".join(f"<td class='num'>{pounds(amounts[k])}</td>" for k in LEVELS)
    return f"<tr class='{cls}'><td colspan='2'>{escape(label)}</td>{cells}<td class='src'>{why}</td></tr>"


def _markup_html(label: str, m: Markup, amounts: dict[str, float]) -> str:
    why = escape(m.why) + (f" {_link('Source', m.url)}" if m.url else "")
    return _sum_html(f"{label}, {percent(m)}", amounts, why)


def _option_page(costs: Costs, option_id: str, nav: str, today: date) -> str:
    t, lines = totals(costs, option_id), costs.lines_for(option_id)

    def group(rows: list[Line]) -> str:
        html, trade = "", None
        for ln in rows:
            if ln.trade != trade:
                trade = ln.trade
                html += f"<tr class='trade'><th colspan='6'>{escape(trade)}</th></tr>"
            html += _line_html(ln, today)
        return html

    statutory = [ln for ln in lines if not ln.markups]
    body = (
        group(_in_trade_order([ln for ln in lines if ln.group == "works" and ln.markups]))
        + _sum_html("Works, excluding VAT", t["works"]) + _markup_html("Site set-up", costs.prelims, t["prelims"])
        + group([ln for ln in lines if ln.group == "fees" and ln.markups])
        + _markup_html("Contingency", costs.contingency, t["contingency"]) + _markup_html("VAT", costs.vat, t["vat"])
        + group(statutory) + _sum_html("Total", t["total"], cls="total"))
    change = ""
    if any(ln.override for ln in lines):
        d = _override_change(costs, option_id)
        change = f"<p>Your own prices change the total by {' / '.join(pounds(d[k]) for k in LEVELS)} (low / medium / high).</p>"
    title = costs.option(option_id).title
    return page(f"Costs: {title}", (
        f"{COSTS_CSS}<h1>Cost breakdown: {escape(title)}</h1>"
        "<p class='lead'>Every line, what it covers and where its low, medium and high figures come from.</p>"
        "<p class='disclaimer'>Indicative, for planning only. These are not quotes. Line amounts exclude VAT, which is "
        "added near the end. Medium is the figure other pages call expected.</p>"
        f"<div class='kpis'><div class='kpi'><div class='v'>{pounds(t['total']['expected'])}</div><div class='l'>medium, all in</div></div>"
        f"<div class='kpi'><div class='v'>{pounds(t['total']['low'])} – {pounds(t['total']['high'])}</div><div class='l'>low – high</div></div></div>"
        f"{change}<p>The medium cost of the lines rests on: {escape(evidence(costs, option_id))}.</p>"
        "<div class='scroll'><table class='costs'><tr><th>Item</th><th>Quantity</th><th>Low</th><th>Medium</th><th>High</th>"
        f"<th>Where the figures come from</th></tr>{body}</table></div>"), nav)


def build_cost_pages(costs: Costs, today: date, has_overview: bool = True) -> dict[str, str]:
    """{filename: html}. `has_overview` adds a link back to the presentation's index.html."""
    def nav(current: str) -> str:
        items = [("Overview", "index.html")] if has_overview else []
        items += [("All costs", "costs.html")] + [(o.title, f"costs-{o.id}.html") for o in costs.options]
        return "<nav>" + " · ".join(f"<strong>{escape(n)}</strong>" if href == current else
                                    f"<a href='{escape(href, quote=True)}'>{escape(n)}</a>" for n, href in items) + "</nav>"

    rows = [{"label": o.title if len(o.title) <= 32 else o.title[:29] + "...", "cost": totals(costs, o.id)["total"]}
            for o in costs.options]
    table = "".join(
        f"<tr><td><a href='costs-{escape(o.id, quote=True)}.html'>{escape(o.title)}</a></td>"
        + "".join(f"<td class='num'>{pounds(r['cost'][k])}</td>" for k in LEVELS)
        + f"<td>{escape(evidence(costs, o.id))}</td></tr>" for o, r in zip(costs.options, rows))
    yours = "".join(
        f"<tr><td>{escape(ln.item)}</td><td>{_link(ln.override.vendor, ln.override.url)}</td>"
        f"<td class='num'>{pounds(ln.amount('expected', sourced=True))}</td><td class='num'>{pounds(ln.amount('expected'))}</td>"
        f"<td class='num'>{pounds(ln.amount('expected') - ln.amount('expected', sourced=True))}</td></tr>" for ln in costs.overridden)
    old = len(stale_sources(costs, today))
    body = (
        f"{COSTS_CSS}<h1>{escape(costs.title or 'Costs')}</h1><p class='lead'>Totals include site set-up, fees, contingency and VAT. "
        "Open an option to see every line and its sources.</p>"
        "<p class='disclaimer'>Indicative, for planning only. These are not quotes.</p>"
        f"<div class='figure'>{range_svg(rows)}<div class='caption'>Dot = medium, whisker = low to high.</div></div>"
        "<div class='scroll'><table><tr><th>Option</th><th>Low</th><th>Medium</th><th>High</th><th>Medium cost of the lines "
        f"rests on</th></tr>{table}</table></div>"
        "<h2>Prices you found</h2>"
        + (f"<div class='scroll'><table><tr><th>Item</th><th>Vendor</th><th>Sourced medium</th><th>Your price</th><th>Change</th></tr>"
           f"{yours}</table></div><p class='caption'>Excluding VAT, before contingency.</p>" if yours else
           "<p>None yet. Use <code>reno override</code> to replace a sourced price with one from your own vendor.</p>")
        + (f"<h2>Sources to re-check</h2><p>{old} source{'s were' if old != 1 else ' was'} last checked over a year ago. "
           "They are flagged in the breakdowns.</p>" if old else ""))
    pages = {"costs.html": page("Costs", body, nav("costs.html"))}
    for o in costs.options:
        name = f"costs-{o.id}.html"
        pages[name] = _option_page(costs, o.id, nav(name), today)
    return pages
