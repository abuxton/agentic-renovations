---
name: reno-cost-estimate
description: Build an indicative UK renovation cost estimate in GBP from plan quantities, the scope of works and the FF&E schedule, using a dated rate card, with contingency, fees, VAT, low/expected/high totals and value-engineering options. Use for the estimate stage.
---

# Indicative cost estimate

Owner: **renovation-specialist**. Output: `estimate/costs.yaml` (format: `docs/costs.md`, worked example: `projects/example/estimate/costs.yaml`), `estimate/estimate.md`.

## Inputs
- Quantities: `uv run reno areas projects/<p> --option <selected>`. Wall lengths and opening counts come from the option YAML.
- Scope: survey calls (refurbish/replace) and the selected layout's changes.
- Finishes: `design/schedule.yaml` bands.
- Rates: `data/rate-cards/<card>.yaml`. Print the card name, region and date. If the card is more than 12 months old or for another region, say so and widen the range.
- **Source low, medium and high.** Open each page you take a figure from; a search snippet isn't a source. Record its name, `url`, `accessed` date and `prices` as published. Use different pages for low, medium and high when that fits the job better, and add a second opinion without `prices` when pages disagree. Prefer local prices. Apply a stated regional `factor` to national ones.
- **No published price?** Mark it `name: Assumption` with a reason and a wider range. Never attach a link that doesn't show the figure.
- **Rate cards** still work: `card: <key>` brings the card's source and link. The sample card has no sources, so don't use it for a real project.
- **Kitchens:** price unit by unit, not as one job, when `design/kitchen.yaml` exists. Use `qty: kitchen.<name>` (see `docs/kitchens.md`), and add lines for end panels, plinth, handles, delivery, fitting, worktop, sink, plumbing, appliances and removal. Compare the result with a whole-kitchen price guide.
- **What it covers:** fill in `covers` on every line, so the user can compare a vendor's price like for like. Check that two lines don't price the same work.
- **VAT basis:** record `vat: inclusive | exclusive | unstated` on every source. `reno costs` converts the prices, so don't do it by hand.
- **Reduced VAT rates:** check energy-saving materials (e.g. heat pumps, insulation) against the current gov.uk VAT Notice 708/6. Rates and end dates change (0% is due to end on 31 March 2027). Published ranges, fees and grants with sources are in `docs/guides/costs.md`: use them as a sense-check, not as rates. Run `uv run reno sources` first and re-check anything it flags.

## costs.yaml
Write the lines, options and percentages in the format in `docs/costs.md`, then run:

```bash
uv run reno costs projects/<p>           # every line, its sources and the steps to the total
uv run reno costs projects/<p> --html    # the same as web pages
```

Fix anything shown as `no source recorded`. Tell the user how much of the medium cost rests on assumptions, and which lines those are.

## When the user finds a price
Run `uv run reno override projects/<p> <line> --vendor ... --price ... --vat ...`. Check what the price covers first, and use `--extra` for anything it leaves out, such as fitting. Don't edit the sourced figure. Report the change in the total.

## estimate.md
1. Banner: **Indicative estimate for briefing only. Not a quote. Rates: <card>, <date>.**
2. Summary table by trade with low, medium and high from `reno costs`, and a link to `../presentation/costs.html`.
3. Subtotal → contingency → fees and provisional sums → VAT → totals. Compare against the brief budget.
4. Over budget: give value-engineering options with savings (keep the structure, supply-only finishes, phase the work, reuse retained items).
5. Exclusions (furniture unless scheduled, garden, unknowns behind walls) and a "Requires qualified professional" list.

Use the `dataviz` skill for a budget chart if the user wants one. `reno costs` does the arithmetic. Don't do it by hand.
