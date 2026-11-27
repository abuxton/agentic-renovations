## Why

Planning a home renovation means turning a rough floor plan and a phone full of photos into a coherent design, a realistic budget and a build sequence. Today that needs an architect, a builder and an interior designer working together, and homeowners struggle to brief them well. A team of AI agents, each playing one of those roles against a shared, structured project record, can produce a credible first-pass design package and a much better brief for the professionals who will sign it off.

## What Changes

- Add four Claude Code subagents with clear ownership: **project-manager** (orchestrator, brief, budget, schedule), **architect** (plan digitisation, space planning, structural/regulatory flags), **renovation-specialist** (condition survey, scope of works, cost and phasing), **interior-designer** (style concept, palette, materials, furniture and lighting).
- Add a standard **project workspace** (`projects/<name>/`) with inputs, a machine-readable `plan.yaml`, per-stage deliverables and a decision log.
- Add **domain skills** that encode each stage of the pipeline: intake, floor-plan digitisation, site survey from photos, space planning, interior concept, cost estimate, phasing, and design-package assembly.
- Add a **plan data model** (JSON Schema for `plan.yaml`) plus a Python CLI to validate it, compute areas and render it to SVG.
- Add a **tooling catalogue** selecting existing installed skills and evaluating external open-source projects (floor-plan recognition, CAD/BIM export, render pipelines) as optional integrations.
- Add an **example project** that exercises the full pipeline end-to-end with synthetic inputs.
- Add repository docs: README, AGENTS.md, CLAUDE.md.

## Capabilities

### New Capabilities

- `agent-team`: The four role subagents, their responsibilities, hand-offs, deliverable ownership and the professional-boundary rules they all follow.
- `project-workspace`: The per-project directory layout, intake brief, input handling and privacy rules.
- `plan-digitisation`: Converting a floor-plan image/PDF into a validated `plan.yaml` (rooms, walls, openings, dimensions, scale) and rendering it.
- `site-survey`: Analysing room photographs into an existing-condition report with issues, retain/replace calls and professional flags.
- `design-package`: Producing layout options, interior concept, finish/FF&E schedule, cost estimate, phasing plan and the assembled client package.
- `tooling-catalogue`: The selected skills, tools and external projects, how each is used and how the pipeline degrades when one is absent.

### Modified Capabilities

None — this is a new repository.

## Impact

- New directories: `.claude/agents/`, `.claude/skills/<domain-skills>/`, `schemas/`, `tools/`, `projects/example/`, `docs/`.
- New dependency: Python 3.12 managed with `uv`; runtime libraries `pyyaml` and `jsonschema`; `pytest` for tests.
- Optional external tools (not required to run the core pipeline): pandoc, ezdxf, IfcOpenShell, Sweet Home 3D, Blender, image-generation back ends.
- No existing behaviour to break.
