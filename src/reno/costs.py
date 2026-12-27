"""Sourced cost breakdowns: every line has low, medium and high rates, where each came from, and any vendor override.

`estimate/costs.yaml` holds the lines and their sources. `estimate/overrides.yaml` holds prices the household found,
so the sourced figures are never edited or lost. Everything else (totals, VAT, contingency) is calculated here.
Format: docs/costs.md. The middle figure is called `expected` in files and "medium" when shown.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

import yaml

from reno import kitchen, walls
from reno.paths import REPO_ROOT

LEVELS = ("low", "expected", "high")
LABELS = {"low": "low", "expected": "medium", "high": "high"}
VAT_BASES = ("inclusive", "exclusive", "unstated", "none")
STALE_DAYS = 365
COSTS_FILE = Path("estimate/costs.yaml")
OVERRIDES_FILE = Path("estimate/overrides.yaml")


class CostError(ValueError):
    """A costs or overrides file that can't be priced; the message says which entry and why."""


@dataclass(frozen=True)
class Source:
    name: str
    levels: tuple[str, ...]  # which of low / expected / high this source backs
    url: str | None = None
    accessed: date | None = None
    published: date | None = None
    vat: str = "unstated"
    figure: str = ""  # what the page says, e.g. "£85 to £130 per m²"
    working: str = ""  # how the page's figure became the rate used here
    note: str = ""
    calculated: bool = False  # worked out from the other figures, e.g. a midpoint

    @property
    def linked(self) -> bool:
        return self.url is not None

    def is_stale(self, today: date) -> bool:
        return self.accessed is not None and (today - self.accessed).days > STALE_DAYS


@dataclass(frozen=True)
class Override:
    line: str
    vendor: str
    rate: dict[str, float]  # per unit, excluding VAT, including `extra`
    price: dict[str, float]  # as the vendor quotes it
    vat: str
    url: str | None = None
    found: date | None = None
    extra: float = 0.0
    extra_note: str = ""
    note: str = ""


@dataclass(frozen=True)
class Line:
    id: str
    group: str  # "works" or "fees"
    trade: str
    item: str
    qty: float
    unit: str
    sourced: dict[str, float]  # £ per unit, excluding VAT
    sources: tuple[Source, ...]
    options: tuple[str, ...] | None = None  # None = every option
    qty_from: str = ""
    covers: str = ""
    markups: bool = True  # False = statutory fee: no VAT and no contingency
    override: Override | None = None

    @property
    def rate(self) -> dict[str, float]:
        return self.override.rate if self.override else self.sourced

    def amount(self, level: str, sourced: bool = False) -> float:
        return self.qty * (self.sourced if sourced else self.rate)[level]

    def sources_for(self, level: str) -> list[Source]:
        return [s for s in self.sources if level in s.levels]

    def backing(self, level: str) -> str:
        """What stands behind this figure: vendor, linked, calculated, assumption or none."""
        if self.override:
            return "vendor"
        found = self.sources_for(level)
        if any(s.linked for s in found):
            return "linked"
        if any(s.calculated for s in found) and self.backing("low") == self.backing("high") == "linked":
            return "calculated"
        return "assumption" if found else "none"


@dataclass(frozen=True)
class Markup:
    pct: dict[str, float]
    why: str = ""
    url: str | None = None


@dataclass(frozen=True)
class CostOption:
    id: str
    title: str
    pages: tuple[dict, ...] = ()  # presentation pages that show this option's cost


@dataclass
class Costs:
    lines: list[Line]
    options: list[CostOption]
    prelims: Markup
    contingency: Markup
    vat: Markup
    title: str = ""
    unused_overrides: list[str] = field(default_factory=list)
    unpriced_units: list[str] = field(default_factory=list)  # in the kitchen layout, but on no line

    def option(self, option_id: str) -> CostOption:
        for o in self.options:
            if o.id == option_id:
                return o
        raise CostError(f"no cost option '{option_id}'; choose from {', '.join(o.id for o in self.options)}")

    def lines_for(self, option_id: str) -> list[Line]:
        self.option(option_id)
        return [ln for ln in self.lines if ln.options is None or option_id in ln.options]

    def line(self, line_id: str) -> Line:
        for ln in self.lines:
            if ln.id == line_id:
                return ln
        raise CostError(f"no cost line '{line_id}'")

    @property
    def overridden(self) -> list[Line]:
        return [ln for ln in self.lines if ln.override]


def gbp(v: float) -> str:
    """A price as published: pence only when there are some."""
    return f"£{v:,.2f}" if round(v, 2) != round(v) else f"£{v:,.0f}"


# ---------------------------------------------------------------- reading

def _number(value, where: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise CostError(f"{where}: expected a number of 0 or more, got {value!r}")
    return float(value)


def _range(value, where: str) -> dict[str, float]:
    """A single figure, or {low, medium|expected, high}, as low/expected/high in ascending order."""
    if not isinstance(value, dict):
        n = _number(value, where)
        return dict.fromkeys(LEVELS, n)
    data = dict(value)
    if "medium" in data:
        if "expected" in data:
            raise CostError(f"{where}: give medium or expected, not both")
        data["expected"] = data.pop("medium")
    missing = [LABELS[k] for k in LEVELS if k not in data]
    if missing:
        raise CostError(f"{where}: missing {', '.join(missing)}")
    out = {k: _number(data[k], f"{where} {LABELS[k]}") for k in LEVELS}
    if not out["low"] <= out["expected"] <= out["high"]:
        raise CostError(f"{where}: low, medium and high must go up in order "
                        f"({out['low']:g}, {out['expected']:g}, {out['high']:g})")
    return out


def _date(value, where: str) -> date | None:
    if value is None or isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        raise CostError(f"{where}: dates look like 2026-12-27, got {value!r}") from None


def check_url(value, where: str) -> str | None:
    if not value:
        return None
    parts = urlsplit(str(value))
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise CostError(f"{where}: link must start with http:// or https://, got {value!r}")
    return str(value)


def _vat(value, where: str) -> str:
    if value not in VAT_BASES:
        raise CostError(f"{where}: vat must be one of {', '.join(VAT_BASES)}, got {value!r}")
    return value


def _source(data: dict, where: str) -> Source:
    levels = []
    for raw in data.get("for", LEVELS):
        level = "expected" if raw == "medium" else raw
        if level not in LEVELS:
            raise CostError(f"{where}: `for` takes low, medium and high, got {raw!r}")
        levels.append(level)
    url = check_url(data.get("url"), where)
    name = data.get("name") or (urlsplit(url).netloc.removeprefix("www.") if url else None)
    if not name:
        raise CostError(f"{where}: needs a name or a url")
    return Source(name=str(name), levels=tuple(levels), url=url, accessed=_date(data.get("accessed"), where),
                  published=_date(data.get("published"), where), vat=_vat(data.get("vat", "unstated"), where),
                  figure=str(data.get("figure", "")), working=str(data.get("working", "")),
                  note=str(data.get("note", "")))


def _vat_conversion(vat: str, vat_pct: float, markups: bool = True) -> dict[str, float]:
    """Multipliers that take a published price to the rate used here, which has VAT added at the end.

    A price with no VAT is reduced like an inclusive one, so that adding VAT to the whole job brings it back to what
    is actually paid. Lines without markups never get VAT added, so their prices are used as paid.

    When a page doesn't say, low assumes VAT was included, high assumes it wasn't, and medium sits halfway. That
    widens the range instead of hiding the doubt.
    """
    without = 1 / (1 + vat_pct / 100)
    if not markups:
        return dict.fromkeys(LEVELS, 1 / without if vat == "exclusive" else 1.0)
    if vat in ("inclusive", "none"):
        return dict.fromkeys(LEVELS, without)
    if vat == "unstated":
        return {"low": without, "expected": (1 + without) / 2, "high": 1.0}
    return dict.fromkeys(LEVELS, 1.0)


def _priced_sources(data: dict, vat_pct: float, where: str, markups: bool) -> tuple[dict, tuple[Source, ...]]:
    """Work the rates out from each source's published `prices`, recording the working. One source per figure."""
    rate: dict[str, float] = {}
    sources = []
    for i, raw in enumerate(data.get("sources", []), 1):
        at = f"{where} source {i}"
        prices = raw.get("prices")
        if not prices:  # a second opinion: shown, but no figure rests on it
            sources.append(_source({**raw, "for": raw.get("for", [])}, at))
            continue
        if "for" in raw:
            raise CostError(f"{at}: `prices` already says which figures it backs; remove `for`")
        published = {"expected" if k == "medium" else k: _number(v, f"{at} {k}") for k, v in prices.items()}
        vat = _vat(raw.get("vat", "unstated"), at)
        factor = _number(raw.get("factor", 1), f"{at} factor")
        if factor != 1 and not raw.get("factor_why"):
            raise CostError(f"{at}: say why the price is adjusted (factor_why)")
        convert = _vat_conversion(vat, vat_pct, markups)
        steps = [f"× {factor:g} ({raw['factor_why']})"] if factor != 1 else []
        for level, price in published.items():
            if level not in LEVELS:
                raise CostError(f"{at}: prices takes low, medium and high, got {level!r}")
            if level in rate:
                raise CostError(f"{at}: the {LABELS[level]} figure already has a source; use one source per figure")
            rate[level] = price * factor * convert[level]
        if not markups:
            pass
        elif vat == "inclusive":
            steps.append(f"÷ {1 + vat_pct / 100:g} to take VAT off")
        elif vat == "unstated":
            steps.append(", ".join(
                {"low": "low assumes VAT is included", "expected": "medium splits the VAT difference",
                 "high": "high assumes VAT is not included"}[k] for k in LEVELS if k in published))
        shown = [(gbp(published[k]), LABELS[k]) for k in LEVELS if k in published]
        figure = raw.get("figure") or (shown[0][0] if len(shown) == 1 else ", ".join(f"{p} {name}" for p, name in shown))
        sources.append(_source({**raw, "figure": figure, "working": "; ".join(steps), "for": list(published)}, at))
    if data.get("medium") == "midpoint" and "expected" not in rate and {"low", "high"} <= rate.keys():
        rate["expected"] = (rate["low"] + rate["high"]) / 2
        sources.append(Source("Midpoint of the low and high figures", ("expected",), vat="exclusive",
                              note="No typical price published, so this is calculated.", calculated=True))
    missing = [LABELS[k] for k in LEVELS if k not in rate]
    if missing:
        raise CostError(f"{where}: no price for {', '.join(missing)}; add a source with `prices`, "
                        "or `medium: midpoint` when only a range is published")
    return rate, tuple(sources)


def _card_rate(card: dict, key: str, where: str) -> tuple[dict, tuple[Source, ...]]:
    """Rate and source from a rate card entry (data/rate-cards/ or estimate/rate-card-*.yaml)."""
    entry = card.get("rates", {}).get(key) or card.get("fees", {}).get(key)
    if entry is None:
        raise CostError(f"{where}: rate card {card.get('name', '')} has no rate '{key}'")
    start = entry.get("national") or entry.get("basis")
    figure = working = ""
    if start:
        figure = " / ".join(gbp(start[k]) for k in LEVELS)
        factor, conv = entry.get("se_factor", 1.0), entry.get("vat_conversion")
        prem = entry.get("premium")
        steps, check = [], dict(start)
        for label, f in (("region", factor), ("premium", prem), ("VAT", conv)):
            if not f:
                continue
            per = f if isinstance(f, dict) else dict.fromkeys(LEVELS, f)
            check = {k: check[k] * per[k] for k in LEVELS}
            if any(per[k] != 1 for k in LEVELS):
                values = [f"{per[k]:g}" for k in LEVELS]
                steps.append(f"× {values[0] if len(set(values)) == 1 else ' / '.join(values)} {label}")
        # Only show working that really does produce the card's figure.
        if steps and all(abs(check[k] - entry[k]) <= max(0.5, entry[k] * 0.002) for k in LEVELS):
            working = ", ".join(steps)
    raw = str(entry.get("source") or "")
    linked = raw.startswith(("http://", "https://"))
    name = (urlsplit(raw).netloc.removeprefix("www.") if linked
            else "Assumption" if raw == "assumption" else raw or f"Rate card {card.get('name', '')} (no source given)")
    vat = {"outside_scope": "none"}.get(entry.get("vat_basis"), entry.get("vat_basis", "unstated"))
    source = _source({"name": name, "url": raw if linked else None, "vat": vat, "figure": figure, "working": working,
                      "accessed": entry.get("accessed"), "published": entry.get("published"),
                      "note": entry.get("note") or entry.get("reason") or ""}, where)
    return {k: entry[k] for k in LEVELS}, (source,)


def _load_card(project: Path, ref: str) -> dict:
    for base in (project, REPO_ROOT):
        path = base / ref
        if path.is_file():
            return yaml.safe_load(path.read_text(encoding="utf-8"))
    raise CostError(f"rate card not found: {ref} (looked in the project folder and the repo)")


def _kitchen_counts(project: Path, ref: str) -> dict[str, float]:
    path = project / ref
    if not path.is_file():
        raise CostError(f"cost lines count units from a kitchen layout, but {path} does not exist")
    try:
        return kitchen.quantities(kitchen.load_layout(path).runs)
    except walls.LayoutError as exc:
        raise CostError(f"kitchen layout: {exc}") from None


def _kitchen_key(data: dict) -> str | None:
    qty = data.get("qty")
    return qty.removeprefix("kitchen.") if isinstance(qty, str) and qty.startswith("kitchen.") else None


def _count_from_kitchen(data: dict, counts: dict[str, float], ref: str) -> dict:
    """The line with `qty: kitchen.<name>` replaced by the number in the layout."""
    key = _kitchen_key(data)
    if key is None:
        return data
    try:
        qty = kitchen.quantity(counts, key)
    except walls.LayoutError as exc:
        raise CostError(f"line '{data.get('id')}' qty: {exc}") from None
    return {**data, "qty": qty, "qty_from": data.get("qty_from") or f"{key} in {ref}"}


def _line(data: dict, group: str, card: dict | None, option_ids: set[str], vat_pct: float) -> Line:
    line_id = data.get("id")
    if not line_id:
        raise CostError(f"a {group} line has no id: {data.get('item', data)!r}")
    where = f"line '{line_id}'"
    if not data.get("item"):
        raise CostError(f"{where}: missing item")
    if "rate" in data and "card" in data:
        raise CostError(f"{where}: give either a rate or a card key, not both")
    if "card" in data:
        if card is None:
            raise CostError(f"{where}: uses card '{data['card']}' but the file names no rate_card")
        raw_rate, sources = _card_rate(card, data["card"], where)
        if "factor" in data:
            if not data.get("factor_why"):
                raise CostError(f"{where}: say why the card rate is adjusted (factor_why)")
            factor = _range(data["factor"], f"{where} factor")
            raw_rate = {k: raw_rate[k] * factor[k] for k in LEVELS}
            shown = " / ".join(dict.fromkeys(f"{factor[k]:g}" for k in LEVELS))
            step = f"then × {shown} ({data['factor_why']})"
            sources = tuple(replace(s, working="; ".join(filter(None, (s.working, step)))) for s in sources)
        sources += tuple(_source({**s, "for": s.get("for", [])}, f"{where} source {i}")
                         for i, s in enumerate(data.get("sources", []), 1))
    elif "rate" in data:
        raw_rate = data["rate"]
        sources = tuple(_source(s, f"{where} source {i}") for i, s in enumerate(data.get("sources", []), 1))
    else:
        raw_rate, sources = _priced_sources(data, vat_pct, where, bool(data.get("markups", True)))
    options = data.get("options")
    if options is not None:
        unknown = [o for o in options if o not in option_ids]
        if unknown:
            raise CostError(f"{where}: unknown option {', '.join(map(str, unknown))}")
    return Line(id=str(line_id), group=group, trade=str(data.get("trade", "Fees" if group == "fees" else "Other")),
                item=str(data["item"]), qty=_number(data.get("qty", 1), f"{where} qty"), unit=str(data.get("unit", "job")),
                sourced=_range(raw_rate, f"{where} rate"), sources=sources,
                options=None if options is None else tuple(options), qty_from=str(data.get("qty_from", "")),
                covers=str(data.get("covers", "")), markups=bool(data.get("markups", True)))


def _markup(data, where: str) -> Markup:
    if not isinstance(data, dict) or "pct" not in data:
        data = {"pct": data}
    return Markup(_range(data["pct"], where), str(data.get("why", "")), check_url(data.get("url"), where))


def _override(line_id: str, data: dict, vat_pct: float, markups: bool = True) -> Override:
    where = f"override for '{line_id}'"
    if not data.get("vendor"):
        raise CostError(f"{where}: missing vendor")
    if data.get("vat") not in ("inclusive", "exclusive", "none"):
        raise CostError(f"{where}: vat must be inclusive, exclusive or none")
    price = _range(data.get("price"), f"{where} price")
    extra = _number(data.get("extra", 0), f"{where} extra")
    convert = _vat_conversion(data["vat"], vat_pct, markups)
    return Override(line=line_id, vendor=str(data["vendor"]), price=price, vat=data["vat"],
                    rate={k: (price[k] + extra) * convert[k] for k in LEVELS},
                    url=check_url(data.get("url"), where), found=_date(data.get("found"), where), extra=extra,
                    extra_note=str(data.get("extra_note", "")), note=str(data.get("note", "")))


def _read(path: Path) -> dict:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise CostError(f"{path} is not valid YAML: {exc}") from None
    if not isinstance(data, dict):
        raise CostError(f"{path} should hold named fields, not a list or plain text")
    return data


def read_overrides(project: Path) -> dict[str, dict]:
    path = project / OVERRIDES_FILE
    return (_read(path).get("overrides") or {}) if path.is_file() else {}


def load_costs(project: Path, overrides: dict[str, dict] | None = None) -> Costs:
    """Read and price-check a project. `overrides` stands in for overrides.yaml, to preview a change."""
    data = _read(project / COSTS_FILE)
    options = [CostOption(str(o["id"]), str(o.get("title", o["id"])), tuple(o.get("pages", [])))
               for o in data.get("options", [{"id": "all", "title": "Whole project"}])]
    ids = [o.id for o in options]
    card = _load_card(project, data["rate_card"]) if data.get("rate_card") else None
    vat = _markup(data.get("vat_pct", 20), "vat_pct")
    if len(set(vat.pct.values())) != 1:
        raise CostError("vat_pct: give a single rate")
    vat_pct = vat.pct["expected"]
    raw_lines = [(d, group) for group in ("works", "fees") for d in data.get(group) or []]
    counted = {key for d, _ in raw_lines if (key := _kitchen_key(d))}
    layout = str(data.get("kitchen", kitchen.LAYOUT_FILE))
    counts = _kitchen_counts(project, layout) if counted else {}
    lines = [_line(_count_from_kitchen(d, counts, layout), group, card, set(ids), vat_pct) for d, group in raw_lines]
    seen: set[str] = set()
    for name in ids + [ln.id for ln in lines]:
        if name in seen:
            raise CostError(f"id '{name}' is used twice; ids must be unique")
        seen.add(name)
    if not lines:
        raise CostError("no works or fees lines to price")
    costs = Costs(lines, options, _markup(data.get("prelims_pct", 0), "prelims_pct"),
                  _markup(data.get("contingency_pct", 15), "contingency_pct"), vat,
                  title=str(data.get("title", "")), unpriced_units=kitchen.unpriced(counts, counted))
    raw = read_overrides(project) if overrides is None else overrides
    taxed = {ln.id: ln.markups for ln in lines}
    checked = {k: _override(k, v, vat_pct, taxed.get(k, True)) for k, v in raw.items()}
    costs.lines = [ln if ln.id not in checked else
                   replace(ln, override=checked.pop(ln.id)) for ln in lines]
    costs.unused_overrides = list(checked)
    return costs


# ---------------------------------------------------------------- calculating

STEPS = (("works", "Works"), ("prelims", "Site set-up"), ("fees", "Fees"), ("contingency", "Contingency"),
         ("vat", "VAT"), ("statutory", "Fees without VAT"))


def totals(costs: Costs, option_id: str, sourced: bool = False) -> dict[str, dict[str, float]]:
    """{step: {low, expected, high}} plus `total`. `sourced=True` ignores overrides."""
    lines = costs.lines_for(option_id)
    out: dict[str, dict[str, float]] = {key: {} for key, _ in STEPS} | {"total": {}}
    for k in LEVELS:
        def add(group: str, markups: bool) -> float:
            return sum(ln.amount(k, sourced) for ln in lines if ln.group == group and ln.markups == markups)

        works, fees = add("works", True), add("fees", True)
        prelims = works * costs.prelims.pct[k] / 100
        contingency = (works + prelims + fees) * costs.contingency.pct[k] / 100
        vat = (works + prelims + fees + contingency) * costs.vat.pct[k] / 100
        statutory = add("works", False) + add("fees", False)
        parts = dict(works=works, prelims=prelims, fees=fees, contingency=contingency, vat=vat, statutory=statutory)
        for key, value in parts.items():
            out[key][k] = value
        out["total"][k] = sum(parts.values())
    return out


def by_trade(costs: Costs, option_id: str) -> dict[str, float]:
    out: dict[str, float] = {}
    for ln in costs.lines_for(option_id):
        if ln.group == "works":
            out[ln.trade] = out.get(ln.trade, 0) + ln.amount("expected")
    return out


def coverage(costs: Costs, option_id: str) -> dict[str, float]:
    """Share of the medium cost of the lines (before markups) by what backs it. Sums to 1."""
    out = dict.fromkeys(("vendor", "linked", "calculated", "assumption", "none"), 0.0)
    lines = costs.lines_for(option_id)
    whole = sum(ln.amount("expected") for ln in lines)
    for ln in lines:
        out[ln.backing("expected")] += ln.amount("expected") / whole if whole else 0
    return out


def stale_sources(costs: Costs, today: date) -> list[tuple[Line, Source]]:
    return [(ln, s) for ln in costs.lines if not ln.override for s in ln.sources if s.is_stale(today)]


# ---------------------------------------------------------------- feeding the presentation pages

def apply_to_presentation(data: dict, costs: Costs) -> dict:
    """Copy of presentation data whose costs come from here, so an override shows up on every page.

    A cost option's `pages` names the presentation option or phase it prices, e.g. `{phase: "2", minus: stage-1}` for
    a phase that adds to an earlier one. Headline figures can use `estimate: <cost option>` instead of a typed value.
    """
    out = {**data, "options": [dict(o) for o in data.get("options", [])],
           "phases": [dict(p) for p in data.get("phases", [])], "kpis": [dict(k) for k in data.get("kpis", [])]}
    for opt in costs.options:
        full, trades = totals(costs, opt.id), by_trade(costs, opt.id)
        for page in opt.pages:
            kind = "option" if "option" in page else "phase"
            target = next((x for x in out[kind + "s"] if str(x["id"]) == str(page.get(kind))), None)
            if target is None:
                raise CostError(f"cost option '{opt.id}' names {kind} '{page.get(kind)}', "
                                "which is not in presentation.yaml")
            t, tr = full, trades
            if page.get("minus"):
                less, less_tr = totals(costs, page["minus"]), by_trade(costs, page["minus"])
                t = {key: {k: v[k] - less[key][k] for k in LEVELS} for key, v in full.items()}
                tr = {name: trades.get(name, 0) - less_tr.get(name, 0) for name in [*trades, *less_tr]}
            target["cost"] = t["total"]
            target["buildup"] = [{"label": label, "amount": t[key]["expected"]} for key, label in STEPS
                                 if abs(t[key]["expected"]) >= 0.5]
            target["breakdown"] = [{"label": n, "amount": v} for n, v in tr.items() if abs(v) >= 0.5]
            note = "Excluding VAT, before site set-up, fees and contingency."
            if page.get("minus"):
                note = f"Extra cost on top of {costs.option(page['minus']).title}. {note}"
            target["breakdown_note"] = note
            target["cost_page"] = f"costs-{opt.id}.html"
    for item in out["kpis"]:
        if "estimate" in item:
            item["value"] = f"£{totals(costs, item['estimate'])['total']['expected']:,.0f}"
    if (data.get("budget_check") or {}).get("estimate"):
        check = data["budget_check"]
        out["budget_check"] = {**check, "cost": totals(costs, check["estimate"])["total"]}
    return out


def typed_figures(data: dict) -> list[str]:
    """Parts of presentation.yaml whose costs were typed in, so overrides can't reach them."""
    found = []
    if any("estimate" not in k and "£" in str(k.get("value", "")) for k in data.get("kpis", [])):
        found.append("headline figures")
    if data.get("budget_check") and "estimate" not in data["budget_check"]:
        found.append("the budget check")
    return found + [label for key, label in (("running_total", "the running total"), ("savings", "savings"))
                    if data.get(key)]


# ---------------------------------------------------------------- overriding

HEADER = ("# Prices you found that replace the sourced ones in costs.yaml. Written by `reno override`; safe to edit.\n"
          "# price and extra are per unit of the line, on the VAT basis given. Remove an entry to go back.\n")


def write_overrides(project: Path, overrides: dict[str, dict]) -> Path:
    path = project / OVERRIDES_FILE
    path.write_text(HEADER + yaml.safe_dump({"overrides": overrides}, sort_keys=False, allow_unicode=True, width=110),
                    encoding="utf-8")
    return path
