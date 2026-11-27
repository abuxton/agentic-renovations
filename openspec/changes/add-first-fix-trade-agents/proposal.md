## Why

Phase 1 gives a homeowner a layout, a look and a budget, but the riskiest and most disruptive part of a UK renovation is the services: where cables, pipes, drains and gas runs go before the plaster goes on. Getting first fix wrong means chasing out new plaster, failed building-control inspections or unsafe installations. Adding trade-specialist agents for electrics, plumbing/heating and gas turns the selected layout into a coordinated first-fix services plan that a contractor can price and the trades can check, and catches clashes (a soil stack where the new island goes, a boiler flue under a new window) before work starts.

## What Changes

- Add three trade subagents, coordinated by the `renovation-specialist`:
  - **electrician**: circuit schedule, consumer unit capacity and RCD/RCBO protection, socket/switch/lighting/data point layout per room, bathroom zones, kitchen appliance circuits, smoke/heat alarm positions, EV charger and solar/battery readiness, BS 7671 and Part P notification (England) or the equivalent in Wales, Scotland or Northern Ireland.
  - **plumber**: hot/cold supply routes, waste and soil connections with falls, soil stack and drainage position constraints (Part H), heating emitter layout and indicative heat-loss sizing, cylinder/boiler type implications, underfloor heating zones, water regulations (Water Fittings Regulations 1999).
  - **gas-engineer**: meter and supply route, appliance positions (hob, boiler), flue terminal clearances against new openings, ventilation requirements, pipe sizing flags, and heat-pump alternatives. Strictly a planning role: all gas work is flagged "Gas Safe registered engineer only".
- Add a **first-fix services plan** deliverable per project (`services/`): per-trade schedules, marked-up service layers rendered on the plan SVG and 3D model, and a clash register.
- Extend `plan.yaml` (or a sibling `services.yaml`) with service points and runs (sockets, switches, lights, outlets, wastes, radiators, gas points), validated by schema.
- Extend phasing so first fix, inspections (building control, NICEIC/NAPIT or equivalent sign-off, Gas Safe commissioning) and second fix are sequenced by trade.
- Extend the cost estimate with trade line items from the services schedules.

## Capabilities

### New Capabilities

- `trade-agents`: The electrician, plumber and gas-engineer subagents, their scope, UK standards references and hard safety boundaries.
- `services-model`: The schema for service points and runs, validation, and rendering on 2D and 3D outputs.
- `first-fix-plan`: Per-trade first-fix schedules, the clash register and inspection/certification checkpoints.

### Modified Capabilities

- `design-package`: Phasing gains first-fix/second-fix trade sequencing and certification gates; the estimate gains trade line items; the package includes the services plan.
- `agent-team`: The renovation specialist coordinates the trade agents; deliverable ownership extends to `services/`.

## Impact

- Depends on Phase 1 (`establish-renovation-agent-team`) being implemented and archived so `design-package` and `agent-team` exist as main specs.
- New: `.claude/agents/{electrician,plumber,gas-engineer}.md`, `reno-first-fix-*` skills, `schemas/services.schema.json`, `reno` services render/validate support.
- No new required dependencies.
