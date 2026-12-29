---
name: reno-space-planning
description: Produce 2–3 UK layout options for a renovation from plan.yaml, the brief, the survey and the change-request register, each as plan-option YAML with renders, pros/cons and structural/regulatory flags. Use for the space-plan stage.
---

# Space planning

Owner: **architect**. Output: `design/plan-option-<n>.yaml` (+ `.svg`, `.gltf`, `-3d.svg`), `design/layouts.md`.

## Steps
1. Read the brief goals, survey retain items, accepted/proposed CRs and any design standards for the rooms in scope (`design-standards` in `inputs/manifest.yaml`, shared or the project's own; rules: `docs/standards.md`). Meet every "must", or say in `layouts.md` which one an option breaks and why.
2. Draft options that differ in kind, not tweaks:
   - **A, light touch:** keep the structure, reconfigure fit-out.
   - **B, open up:** remove or widen internal walls.
   - **C, extend or reconfigure:** extension, moved wet rooms, or the boldest response to the CRs.
3. For each option copy `plan.yaml` to `design/plan-option-<n>.yaml`, edit it, then:
   ```bash
   uv run reno validate projects/<p> --option <n>
   uv run reno areas projects/<p> --option <n>
   uv run reno render projects/<p> --option <n>
   uv run reno model projects/<p> --option <n> --preview
   ```
4. Check practical clearances (metric, UK practice): kitchen working aisles ≥ 1.0 m (1.2 m for two cooks), 1.0 m behind dining chairs, door clear widths ≥ 0.775 m where accessibility matters, island ≥ 1.0 m from runs, WC centre ≥ 0.4 m from a side wall.
   For a new kitchen, write `design/kitchen.yaml` once the layout is selected (format: `docs/kitchens.md`) and run `uv run reno kitchen projects/<p>`. Fix what it flags, or explain it. Offer `--draw` for a 3D page, and tell the user to keep that page private.
   For a new bathroom, write `design/bathroom.yaml` (format: `docs/bathrooms.md`) and run `uv run reno bathroom projects/<p>` in the same way. Offer `--draw` to open it in a 3D planner.
5. Write `design/layouts.md`:

```markdown
| | Option A | Option B | Option C |
|---|---|---|---|
| CRs implemented | CR-001 | CR-001, CR-002 | ... |
| Goal 1: ... | ✓/~/✗ | | |
| Floor area change (m²) | | | |
| Structural work | none | remove wall hall-living (unknown) | ... |
| Approvals likely | building control? | + structural calcs, notify BC | + planning/PD check, party wall |
| Relative cost | £ | ££ | £££ |
```
Then pros and cons for each option, a "Requires qualified professional" list, and the statement "Design guidance only — not construction or permit drawings."

6. Hand back to the project manager to get the user's choice into `decisions.md`.

## Regulatory prompts (check by nation)
Structure (removing walls, new openings, steels), fire escape (open-plan with a stair to a floor above 4.5 m, inner rooms), ventilation for new kitchens and bathrooms, thermal upgrades for extensions, permitted development limits for rear/side extensions, Party Wall Act notices, conservation areas and listed buildings.
