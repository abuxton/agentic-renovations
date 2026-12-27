## Why

`reno` can't draw sanitaryware, so nobody can see whether a bath, basin and toilet fit a bathroom, or look round it, before choosing. [Floorcery](https://github.com/kafk3d/floorcery) does this well. On a made-up 2.1 × 2.5 m bathroom its floor area and perimeter matched `reno areas`, and it flagged a cramped toilet and a missing window.

## What Changes

- Add `design/bathroom.yaml`: the fittings on each wall of a room, left to right, in millimetres.
- Add `reno bathroom`, which checks that fittings fit and writes a Floorcery project file with the room taken from the plan.
- Fetch and start Floorcery only when asked, at a pinned commit, outside this repository.
- Add a bathroom to the example project.

## Approaches considered

- **Copy Floorcery into this repository.** Rejected: its MIT licence allows it, but we would have to maintain it. It is better pulled when needed.
- **Use a bathroom-only planner.** Rejected: those found on GitHub mostly show no licence.
- **Use a retailer's planner.** Kept as advice for choosing products. We found no documented way to send them our plan.
- **Drive the open editor through its agent link.** Left for later: a project file is simpler, and the link is untested.

## Capabilities

### New Capabilities

- `bathroom-planner`: Bathroom layouts checked against the plan, and viewed in an optional external planner.

## Impact

- `reno` works as before without Floorcery. Viewing needs Node 22.18 or newer, and network access the first time.
- The download step is shared with the KitchenBuilder integration, which owns it.
- Fittings are generic shapes. Clearance messages are guidance, not building control approval.
