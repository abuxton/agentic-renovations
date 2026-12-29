# Standards check: kitchen

> Synthetic trial of [the kitchen standards](../inputs/standards/kitchen.md). Owned by: project-manager. Format: [docs/standards.md](../../../docs/standards.md)

- Checked: 29 December 2026
- Before: [kitchen.yaml](kitchen.yaml), drawn before there were any standards
- After: [kitchen-standards.yaml](kitchen-standards.yaml) and [concept.md](concept.md)

**Result:** the first layout broke 3 of the 5 "must" rules about what to include. The new one meets them all.

| ID | Rule, in short | Before | After | Evidence |
|---|---|---|---|---|
| K-01 | Raised oven | ✗ | ✓ | Was under the worktop. Now in a tall unit beside the larder |
| K-02 | Drawers in base units of 600 mm or more | ✗ | ✓ | Was 1 of 3 units. Now 3 of 3 |
| K-03 | Larder of 600 mm or more | ✓ | ✓ | 600 mm |
| K-04 | Bins within one unit of the sink | ✗ | ✓ | None before. Now in the 500 mm unit, with only the dishwasher between |
| K-05 | 400 mm of worktop each side of the hob | ✓ | ✓ | 1,100 mm and 600 mm, in both |
| K-06 | 900 mm between sink and hob | ✓ | ✓ | 1,100 mm in both |
| K-07 | Place for dog bowls | ? | ? | In the concept's notes. Check on site that it clears the walkway |
| K-10 | Shaker fronts | – | ✓ | Concept, materials |
| K-11 | Handles you can grip | – | ✓ | Concept, materials |
| K-12 | Hard-wearing floor | – | ✓ | Porcelain tile |
| K-13 | Wood worktops | – | ✓ | Solid oak |
| K-14 | Built-in dishwasher | ✓ | ✓ | In both layouts |
| K-20 | Suits a 1900s terrace | – | ✓ | A judgement. The household should confirm it |
| K-21 | Warm, natural, one real colour | – | ✓ | Green units. A judgement, as above |
| K-22 | Green, off-white, oak, brass | – | ✓ | Concept, palette |
| K-23 | Warm lighting on separate switches | – | ✓ | Concept, lighting |
| K-30 | No gloss or handleless | – | ✓ | Matt, with knobs and cup handles |
| K-31 | No main grey or stark white | – | ✓ | Concept, palette |

✓ met · ✗ broken · ? can't tell yet · – the earlier design didn't cover it

## What it costs
Three units change. At the medium prices in `estimate/costs.yaml` (Kitchen Warehouse, Madison range, including VAT) they come to about **£840 more**:

| Out | Price | In | Price |
|---|---|---|---|
| Base unit, 600 | £227.57 | Three-drawer unit, 600 | £459.54 |
| Base unit, 1000 | £336.30 | Three-drawer unit, 1000 | £596.10 |
| Built-under oven housing | £140.60 | Tall single oven unit, 600 | £488.42 |

[Prices](https://kitchenwarehouseltd.com/complete-kitchen-units/painted-solid-wood/madison-painted-kitchen-units/madison-fir-green-units) read on 29 December 2026. The figure leaves out the bin fittings, four more handles and 0.6 m less worktop. That tall oven unit is 1,970 mm high and the larder is 2,150 mm, so their tops wouldn't line up. `estimate/costs.yaml` still prices the first layout.

## Needs the household's yes
- No "must" rule is broken.
- Gas or induction hob is undecided.
