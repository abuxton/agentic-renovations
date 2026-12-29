# AGENTS.md — agentic-renovations

Local overrides to `~/AGENTS.md`. This repo uses OpenSpec (`openspec/`) and Conventional Commits.

## What this repo is
An agent team that turns a UK house floor plan and photos into a renovation design package. Read [README.md](README.md), then [docs/workflow.md](docs/workflow.md).

## Hard rules
- **UK only, metric only, GBP.** Regulations depend on the UK nation recorded in the brief (England, Wales, Scotland or Northern Ireland).
- **Design guidance, not sign-off.** Structural, gas, electrical, drainage, asbestos, fire and permit matters go under "Requires qualified professional". Never write DIY gas or electrical instructions.
- **Numbers come from code.** Use `uv run reno areas` and scripts in `./tmp/` run with `uv run python` (the system python lacks pyyaml), not mental arithmetic.
- **Never guess markup meanings.** Confirm a legend with the user first.
- **Privacy.** Real projects under `projects/` are git-ignored. Don't commit them or copy their content into tracked files. No street addresses.
- **One owner per deliverable** (see `.claude/agents/*.md`). Cross-role disagreements go in `decisions.md`.

## Where things are
| Path | What |
|---|---|
| `.claude/agents/` | project-manager, architect, renovation-specialist, interior-designer |
| `.claude/skills/reno-*/` | Stage procedures |
| `schemas/plan.schema.json` | Geometry model |
| `src/reno/` | CLI: `new`, `inputs`, `validate`, `areas`, `render`, `model`, `status`, `list`, `show`, `summary`, `kitchen`, `bathroom`, `costs`, `override`, `running-costs`, `sources` |
| `templates/project/` | Workspace template, including `delivery/` (approvals to handover) |
| `data/rate-cards/` | Cost rates (sample is illustrative only) |
| `data/energy-prices.yaml`, `data/dated-facts.yaml` | Dated energy rates, and guide facts that expire. Update both when `uv run reno sources` flags them |
| `docs/kitchens.md` | Kitchen layouts, their quantities, and the optional 3D drawing. Never commit or publish `*-3d.html` |
| `docs/bathrooms.md` | Bathroom layouts and the optional 3D planner |
| `sources/design-docs/` | The household's own design rules for every project, one file per room. Private and git-ignored. A project's `inputs/standards/` overrides them. Guide: `docs/standards.md`. Never build one household's rules into `reno` or the skills |
| `docs/` | Workflow, inputs, tooling catalogue, spikes |
| `docs/guides/` | UK renovation guides for homeowners, with dated sources. Re-check fees, VAT and regulations before quoting them |
| `openspec/changes/` | Active changes. Phase 1: `establish-renovation-agent-team`; Phase 2: `add-first-fix-trade-agents` |

## Developing
`uv sync && make test`; `make install` puts a compiled `reno` on the PATH. Scripts are idempotent; anything that writes supports `--dry-run`. Temporary files go in `./tmp/` (git-ignored).
