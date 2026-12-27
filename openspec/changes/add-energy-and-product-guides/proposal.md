## Why

The guides say little about energy, heating and buying kitchens, bathrooms or windows, which is where Which?'s home improvement hub is strongest. Energy prices and grants also change often, and nothing tells us when a guide has gone out of date.

## What Changes

- Add `docs/guides/energy-and-heating.md` and `docs/guides/choosing-products.md`, based on Which? and checked against official pages.
- Add `delivery/05b-specialist-quotes.md` for suppliers other than the main builder.
- Add `reno running-costs`, which compares heating costs from `data/energy-prices.yaml`.
- Add `reno sources`, which flags expired and unchecked facts from `data/dated-facts.yaml`.

## Capabilities

### New Capabilities

- `guide-tooling`: Commands that calculate running costs and flag out-of-date facts.

### Modified Capabilities

- `renovation-guides`: Adds energy, heating and product guidance, and a specialist quote template.

## Impact

- No new dependencies. Existing projects gain the new template when `reno new <name>` is run again.
- `data/energy-prices.yaml` needs updating each quarter.
