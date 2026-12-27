## Why

A new kitchen was priced as one job, so the household couldn't see what drives the cost or try a different unit. Nothing checked that the units fit the room, and there was no 3D view of a kitchen. Spike S-07 showed that KitchenBuilder can draw one from our plan, but it has no licence.

## What Changes

- Add `design/kitchen.yaml`: the units on each wall, tied to the plan.
- Add `reno kitchen`, which checks the layout and counts units, worktop and plinth.
- Cost lines can count from the layout with `qty: kitchen.<name>`.
- Add `reno kitchen --draw`, which fetches KitchenBuilder from its own repository on first use and writes a 3D page.
- Price the example kitchen unit by unit with real, dated sources.

## Approaches considered

- **Copy KitchenBuilder into this repo, or add it as a submodule or dependency.** Rejected: it has no licence, and it would be needed even by people who never draw a kitchen.
- **Follow its latest version.** Rejected: fetched code runs on the user's computer, so only a commit someone has read is used.
- **Have the user clone it.** Kept as `--kitchenbuilder FOLDER`, but not required.

## Capabilities

### New Capabilities

- `kitchen-layouts`: Layout checks, quantities for costs, and an optional 3D drawing.

## Impact

- No new dependencies. `--draw` needs git, and the internet the first time.
- `src/reno/external.py` can fetch other optional tools, and `src/reno/walls.py` can serve other rooms.
