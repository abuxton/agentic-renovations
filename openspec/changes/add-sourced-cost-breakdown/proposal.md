## Why

Estimates give totals and a cost by trade, but not why a figure is what it is. Some lines only say `card` or `assumption`, and a price the household finds can't be used without editing the estimate and losing the original.

## What Changes

- Add `estimate/costs.yaml`: cost lines whose low, medium and high figures each name a source, link and VAT basis.
- Add `reno costs`, which shows every line, its sources and each step to the total, as text or web pages.
- Add `reno override`, which uses a vendor's price in place of the sourced one and keeps both.
- `reno present` uses the same costs, so overrides reach the option and phase pages.
- Add real, dated prices to the example project.

## Approaches considered

- **Extend `estimate.yaml`.** Rejected: existing projects hold it in different shapes, written by one-off scripts.
- **Put overrides in the cost lines.** Rejected: it would overwrite the sourced figure. A separate file keeps it and makes removal safe.
- **Have the tool fetch prices.** Rejected: many price guides block automated requests, and someone must judge whether a price matches the job. The estimate skill does that research and the tool records it.

## Capabilities

### New Capabilities

- `sourced-costs`: Cost breakdowns with sources for low, medium and high figures, and vendor overrides.

## Impact

- No new dependencies. Projects without `estimate/costs.yaml` behave as before.
- The estimate skill now writes `costs.yaml` in place of `estimate.yaml`.
