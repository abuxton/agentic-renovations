---
name: reno-cost-estimate
description: Build an indicative UK renovation cost estimate in GBP from plan quantities, the scope of works and the FF&E schedule, using a dated rate card, with contingency, fees, VAT, low/expected/high totals and value-engineering options. Use for the estimate stage.
---

# Indicative cost estimate

Owner: **renovation-specialist**. Output: `estimate/estimate.yaml`, `estimate/estimate.md`.

## Inputs
- Quantities: `uv run reno areas projects/<p> --option <selected>`. Wall lengths and opening counts come from the option YAML.
- Scope: survey calls (refurbish/replace) and the selected layout's changes.
- Finishes: `design/schedule.yaml` bands.
- Rates: `data/rate-cards/<card>.yaml`. Print the card name, region and date. If the card is more than 12 months old or for another region, say so and widen the range.
- **No suitable card?** (The sample card is illustrative only.) Build `estimate/rate-card-<region>-<yyyy>.yaml` in the project from published UK cost guidance. Open each page you take a figure from and record `source` (URL) and `accessed` on every rate. Apply a stated regional factor to national figures. Mark anything unsourced `source: assumption` with a reason and a wider range.
- **VAT basis:** record `vat_basis: inclusive | exclusive | unstated` on every rate. Homeowner cost guides often quote VAT-inclusive prices: convert them to ex-VAT before the VAT step so VAT isn't counted twice. State the total effect of `unstated` rates.
- **Reduced VAT rates:** check energy-saving materials (e.g. heat pumps, insulation) against the current gov.uk VAT Notice 708/6. Rates and end dates change (0% is due to end on 31 March 2027). Published ranges, fees and grants with sources are in `docs/guides/costs.md`: use them as a sense-check, not as rates. Run `uv run reno sources` first and re-check anything it flags.

## estimate.yaml
```yaml
rate_card: uk-sample-2026
vat_rate: 0.20
lines:
  - trade: strip-out
    item: Remove kitchen units and floor finishes
    qty: 15.75
    unit: m2
    rate: {low: 18, expected: 25, high: 35}
    source: rate-card:strip_out_kitchen_m2
provisional_sums:
  - item: Structural engineer design + calcs (wall hall-living)
    amount: {low: 600, expected: 900, high: 1500}
contingency_pct: 15
fees:
  - Building control (local authority or registered building control approver): from rate card
```

## estimate.md
1. Banner: **Indicative estimate for briefing only. Not a quote. Rates: <card>, <date>.**
2. Summary table by trade with low, expected and high.
3. Subtotal → contingency → fees and provisional sums → VAT → totals. Compare against the brief budget.
4. Over budget: give value-engineering options with savings (keep the structure, supply-only finishes, phase the work, reuse retained items).
5. Exclusions (furniture unless scheduled, garden, unknowns behind walls) and a "Requires qualified professional" list.

Use the `dataviz` skill for a budget chart if the user wants one. Do arithmetic in code (a short script in `./tmp/`, run with `uv run python` so pyyaml is available), not by hand.
