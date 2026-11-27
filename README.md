# agentic-renovations

A team of AI agents (project manager, architect, renovation specialist and interior designer) that turns a **house floor plan and room photos** into a **first-pass renovation design package**: a measured plan, 2D and 3D models, a condition survey, layout options, an interior concept, finish schedule, indicative cost estimate and phased build plan.

> **Design guidance, not professional sign-off.** Outputs help you brief and challenge professionals. Anything involving structure, gas, electrics, drainage, hazardous materials, fire safety or permits must be checked by a qualified person. Every deliverable lists these under *Requires qualified professional*.

## How it works

```mermaid
flowchart LR
  A[Floor plan + photos] --> I[Intake<br/>project-manager]
  I --> D[Digitise plan<br/>architect]
  D --> M[(plan.yaml<br/>SVG + 3D model)]
  I --> S[Site survey<br/>renovation-specialist]
  M --> L[Layout options<br/>architect]
  S --> L
  L -->|user picks option| C[Interior concept<br/>interior-designer]
  C --> E[Cost estimate<br/>renovation-specialist]
  E --> P[Phasing<br/>renovation-specialist]
  P --> K[Design package<br/>project-manager]
```

- **Agents** live in [`.claude/agents/`](.claude/agents/). Each owns specific deliverables.
- **Stage procedures** are skills in [`.claude/skills/reno-*`](.claude/skills/).
- **`plan.yaml`** is the shared source of truth for geometry, validated by [`schemas/plan.schema.json`](schemas/plan.schema.json). All areas and quantities come from code, not LLM arithmetic.
- **Projects** live in `projects/<name>/`. Real client inputs are git-ignored.

See [docs/workflow.md](docs/workflow.md) for stages and hand-offs, and [docs/tooling.md](docs/tooling.md) for the selected skills, tools and external projects.

## Quick start

Requires [Claude Code](https://claude.com/claude-code), Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run reno new my-house              # scaffold projects/my-house/
# drop plans into projects/my-house/inputs/plans/ and photos into inputs/photos/
claude                                # then: "Use the project-manager agent to start projects/my-house"
```

### `reno` CLI

| Command | Purpose |
|---|---|
| `reno new <name> [--dry-run]` | Scaffold a project workspace (idempotent, never overwrites) |
| `reno validate <project> [--option N]` | Validate `plan.yaml` (schema + reference checks) |
| `reno areas <project>` | Room areas, perimeters and total floor area |
| `reno render <project>` | Render the plan to SVG for checking against the source |
| `reno model <project> [--format gltf\|obj\|all]` | Extrude the plan to a 3D model |
| `reno status <project>` | Show pipeline stage status |

The 3D model is built from `plan.yaml`: walls are extruded with door and window openings cut out, floors are shaded by room type, windows are glazed, and walls whose load-bearing status is **unknown** are shown in rust so they stand out. Open the `.gltf` in Blender, Sweet Home 3D (via OBJ), macOS Reality Converter, or any web glTF viewer.

Try it on the synthetic example:

```bash
uv run reno validate projects/example
uv run reno areas projects/example
uv run reno render projects/example
uv run reno model projects/example --format all
```

## Development

This repo uses [OpenSpec](https://github.com/Fission-AI/OpenSpec) for spec-driven changes (`openspec/`) and Conventional Commits.

```bash
uv run pytest
openspec list
```

## License

MIT
