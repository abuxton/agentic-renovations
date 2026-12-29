# agentic-renovations

A team of AI agents (project manager, architect, renovation specialist and interior designer) that turns a **UK house floor plan and room photos** into a **first-pass renovation design package**: a measured plan, 2D and 3D models, a condition survey, layout options, an interior concept, finish schedule, indicative cost estimate and phased build plan.

Alongside the agents, the [UK renovation guides](docs/guides/README.md) and [templates](#renovation-guides-and-templates) help you run the job itself: approvals, costs, hiring, site work, sign-offs and snagging.

**UK only, metric only.** Regulations follow the nation recorded in the brief (England, Wales, Scotland or Northern Ireland). Costs are in GBP with VAT.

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
- **Projects** live in `projects/<name>/`. Real client projects are git-ignored wholesale; only `projects/example/` is tracked.

See [docs/inputs.md](docs/inputs.md) for accepted files and marked-up plans, [docs/standards.md](docs/standards.md) for giving the team your own design rules, [docs/workflow.md](docs/workflow.md) for stages and hand-offs, and [docs/tooling.md](docs/tooling.md) for the selected skills, tools and external projects.

## Quick start

Requires [Claude Code](https://claude.com/claude-code), Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run reno new my-house              # scaffold projects/my-house/ (git-ignored)
# plans (jpg/png/gif/svg) → inputs/plans/   photos → inputs/photos/
# descriptions (txt/md/docx) → inputs/notes/   requested changes → inputs/changes/
# your own design rules (optional) → sources/design-docs/ for every project, inputs/standards/ for this one
uv run reno inputs projects/my-house  # classify inputs, convert docx/svg/heic
claude                                # then: "Use the project-manager agent to start projects/my-house"
```

### `reno` CLI

| Command | Purpose |
|---|---|
| `reno new <name> [--dry-run]` | Scaffold a project workspace (idempotent, never overwrites) |
| `reno inputs <project>` | Classify inputs into `inputs/manifest.yaml`; DOCX→MD, SVG→PNG, HEIC→JPEG |
| `reno validate <project> [--option N]` | Validate `plan.yaml` (schema + reference checks) |
| `reno areas <project>` | Room areas, perimeters and total floor area |
| `reno render <project>` | Render the plan to SVG for checking against the source |
| `reno model <project> [--format gltf\|obj\|all] [--level ID] [--preview]` | Extrude the plan to a 3D model (one level with `--level`) |
| `reno review <project> [--option N]` | HTML page to check the digitised plan against the source sheet, floor by floor |
| `reno present <project>` | Presentation site: overview, option and phase pages with change-highlighted plans, timeline and costs ([docs](docs/presentation.md)) |
| `reno kitchen <project> [--draw]` | Check a kitchen layout and count its units. `--draw` fetches an optional tool and makes a 3D page ([docs](docs/kitchens.md)) |
| `reno bathroom <project> [--draw]` | Check a bathroom layout. `--draw` fetches an optional 3D planner and starts it ([docs](docs/bathrooms.md)) |
| `reno status <project>` | Show pipeline stage status |
| `reno running-costs --gas-used KWH` or `--heat KWH` | Compare yearly heating costs for gas, a heat pump and direct electric. Add `--gas` and `--electricity` for your own rates |
| `reno sources [--within DAYS] [--strict]` | List guide facts that have expired, end soon or need re-checking |

Where a command takes `<project>`, it is always the project folder itself, the one holding `status.yaml` and `design/` (e.g. `projects/my-house`). It is never a sub-folder like `design/` or a file inside it. The path is relative to your current directory. A project folder symlinked into `projects/` works. Run `uv run reno` from the repo root, or use `uv run --project <repo> reno …` from elsewhere: `uv` resolves a symlink to its real location, outside the repo, and then cannot find `reno`. If you get the path wrong, the error says what was expected and gives the command to run. `uv run reno -h` and `uv run reno <command> -h` show examples and options.

The 3D model is built from `plan.yaml`: walls are extruded with door and window openings cut out, floors are shaded by room type, windows are glazed, and walls whose load-bearing status is **unknown** are shown in rust so they stand out. Open the `.gltf` in Blender, Sweet Home 3D (via OBJ), macOS Reality Converter, or any web glTF viewer.

Try it on the synthetic example:

```bash
uv run reno validate projects/example
uv run reno areas projects/example
uv run reno render projects/example
uv run reno model projects/example --format all --preview
```

## Renovation guides and templates

The agents take you as far as a design package. The **[UK renovation guides](docs/guides/README.md)** cover the whole job, from first idea to the end of the defects period. Start with that index: it matches each task to a guide and a template.

| Guide | Covers |
|---|---|
| [Stages](docs/guides/stages.md) | What happens when, and what must be true before you move on |
| [Project types](docs/guides/project-types.md) | Kitchens, lofts, extensions, whole-house, period homes, flats and more |
| [Rooms](docs/guides/rooms.md) | What to decide, specify and check in each room |
| [Approvals](docs/guides/approvals.md) | Planning, building control and party wall rules by UK nation |
| [Costs](docs/guides/costs.md) | Price ranges, contingency, VAT and grants |
| [Energy and heating](docs/guides/energy-and-heating.md) | Insulation, windows, heating, solar and stoves |
| [Choosing products](docs/guides/choosing-products.md) | Comparing kitchens, bathrooms, worktops and suppliers |
| [Hiring and contracts](docs/guides/hiring-and-contracts.md) | Quotes, builder checks, contracts and stage payments |
| [Running the job](docs/guides/running-the-job.md) | Changes, inspections, snagging and handover |
| [Sources](docs/guides/sources.md) | Where the facts came from and when to re-check them |

`reno new` puts twelve [fill-in templates](templates/project/delivery/) in each project's `delivery/` folder, including a cost tracker, specification, sign-off sheets and snag list. Run it again on an older project to add them. It never overwrites your files.

## Roadmap

- **Phase 1** (`establish-renovation-agent-team`): core team, CLI, 2D/3D models, input ingestion.
- **Phase 2** (`add-first-fix-trade-agents`): electrician, plumber and gas-engineer agents for first-fix services planning, a services model and a clash register.
- Spikes: Blender renders, Sweet Home 3D, DXF/IFC export, floor-plan recognition, photo restyling ([docs/spikes.md](docs/spikes.md)).

## Costs you can check

`uv run reno costs projects/example` breaks a project's costs down line by line. Each line shows its low, medium and high figures, the page each one came from, and how that price became the figure used. Assumptions are marked.

Found a better price? Replace the sourced one and see what it does to the total:

```bash
uv run reno override projects/my-house floor-tile --vendor "Example Tiles" --price 62 --vat inclusive --url https://example.com/tile
```

The sourced figures are kept, and `--remove` goes back to them. Add `--html` to `reno costs` for a web page. See [docs/costs.md](docs/costs.md).

## Development

This repo uses [OpenSpec](https://github.com/Fission-AI/OpenSpec) for spec-driven changes (`openspec/`) and Conventional Commits.

```bash
uv run pytest
openspec list
```

## Using it in a claude.ai Project

Claude Projects can't run the `reno` CLI, but they can work through the same team and procedures in chat.

- **Preferred:** add this GitHub repo to the Project with **+ Add content → GitHub**.
- **Without GitHub:** run `scripts/export-claude-project.sh`. Upload the files in `tmp/claude-project/` as Project knowledge, and paste `_PROJECT_INSTRUCTIONS.txt` (from [docs/claude-project/instructions.md](docs/claude-project/instructions.md)) into the Project's custom instructions. Re-run the script and re-upload after changes.

## License

MIT
