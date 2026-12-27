# Sourced costs (`reno costs` and `reno override`)

`estimate/costs.yaml` lists every cost line in a project, with a source for its low, medium and high figures. The tool works out the rates, contingency, VAT and totals, and shows where each figure came from. [projects/example/estimate/costs.yaml](../projects/example/estimate/costs.yaml) is a complete example with real prices.

| Command | Does |
|---|---|
| `uv run reno costs projects/<p>` | Every line with its sources, then each step to the total |
| `... --option ID` / `--line ID` / `--brief` | One cost option, one line, or a short table |
| `... --html` | Writes `presentation/costs.html` and a page for each option |
| `uv run reno override projects/<p> LINE ...` | Uses a price you found instead, and shows what it changes |
| `uv run reno present projects/<p>` | Puts the same costs on the presentation pages |

These are planning figures, not quotes.

## `estimate/costs.yaml`

```yaml
title: Kitchen costs
options:                                # alternatives to price. Leave out for a single total
  - { id: tiles-only, title: New floor }
  - { id: with-steel, title: New floor and steel beam }
prelims_pct: { pct: { low: 5, medium: 8, high: 12 }, why: Site set-up. Our assumption. }
contingency_pct: { pct: 15, why: Typical renovation }
vat_pct: 20
works:
  - id: floor-tile                      # used by `reno override`, so keep it short and stable
    trade: Floors
    item: Tile the kitchen floor
    qty: 15.75
    unit: m2
    qty_from: kitchen floor area from `reno areas`
    covers: tiles, adhesive, grout and fitting
    sources:
      - name: less.co.uk, floor tiling supplied and fitted
        url: https://less.co.uk/home-improvements/tiling/cost
        accessed: 2026-12-27            # when someone last opened the page
        published: 2026-12-25           # optional
        vat: unstated                   # inclusive | exclusive | unstated | none
        prices: { low: 85, medium: 105, high: 130 }   # as the page gives them
  - id: steel
    trade: Structure
    item: Steel beam
    options: [with-steel]               # leave out when the line is in every option
    medium: midpoint                    # the source gives only a range
    sources: [...]
fees:
  - { id: planning-fee, item: Planning fee, rate: 575, markups: false, sources: [...] }
```

**A source for each figure.** `prices` can hold one, two or all three figures, so low, medium and high can each come from a different page. Each figure has one source. A source without `prices` is shown as a comparison and isn't used in the sum: put what it says in `figure`.

**VAT.** Record what the page says and let the tool convert it. When a page doesn't say, low assumes VAT was included, high assumes it wasn't and medium sits halfway, so the doubt shows up as a wider range.

**Adjusting a price.** `factor: 1.07` with `factor_why: South East England` scales a source's prices. The adjustment is shown in the breakdown.

**No published price?** Give `rate: { low, medium, high }` excluding VAT, with a source of `name: Assumption` and a `note` saying why. It is marked as an assumption, and the breakdown shows how much of the total rests on them.

**Rate cards.** Name a card with `rate_card: estimate/rate-card-<region>-<yyyy>.yaml` and use `card: <key>` in place of `sources`. The card's source, link and VAT working come with it. A line can add `factor` and `factor_why`.

**Kitchen quantities.** `qty: kitchen.base-600` counts from `design/kitchen.yaml`. See [kitchens](kitchens.md#pricing-from-the-layout).

**Many lines from one shop.** List it once under `suppliers:` with a YAML anchor (`&shop`), then use `{ <<: *shop, prices: { low: 114 } }`. The example does this.

**Fees with no VAT.** `markups: false` leaves a statutory fee out of contingency and VAT.

The middle figure is `medium` here and `expected` in rate cards and `presentation.yaml`. Both names work.

## Using your own price

```bash
uv run reno override projects/my-house floor-tile --vendor "Example Tiles" \
  --price 30 --vat inclusive --extra 60 --extra-note fitting --url https://example.com/tile
```

- `--price` is per unit of the line. Use `--total` for a price that covers the whole line.
- `--vat` is required, because 20% is often the difference between two prices. Use `none` for a trader who doesn't charge VAT.
- **Compare like with like.** Most sourced figures include fitting. If yours is for materials only, add the rest with `--extra`. The command reminds you what the line covers.
- A single price replaces low, medium and high. If it could move, add `--low` and `--high`.
- `--dry-run` shows the effect without saving. `--replace` changes an override and `--remove` goes back to the sourced figures.

Overrides are saved in `estimate/overrides.yaml`. `costs.yaml` isn't changed, and the breakdown keeps showing the sources your price replaced.

## Costs on the presentation pages

Tell each cost option which pages it prices:

```yaml
options:
  - { id: stage-1, title: Kitchen, pages: [{ option: "1" }, { phase: "1" }] }
  - { id: everything, title: Kitchen and garden room, pages: [{ option: "2" }, { phase: "2", minus: stage-1 }] }
```

`minus` prices a phase as what it adds to an earlier option. In `design/presentation.yaml`, `kpis: [{ estimate: everything, label: All in }]` and `budget_check: { label: Now, estimate: stage-1 }` follow the costs too. If figures were typed in and you then override a price, the overview page says which ones don't include it.
