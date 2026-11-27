## 1. Repository foundation

- [x] 1.1 Add README.md describing purpose, pipeline, quick start and professional-boundary disclaimer
- [x] 1.2 Add AGENTS.md (project-local overrides) and CLAUDE.md pointing agents to roles, skills and workspace conventions
- [x] 1.3 Add pyproject.toml (uv, Python 3.12, pyyaml, jsonschema, pytest) with a `reno` console script

## 2. Plan data model and CLI

- [x] 2.1 Write `schemas/plan.schema.json` covering units, scale, levels, rooms, walls, openings
- [x] 2.2 Implement `reno validate` (schema + semantic reference checks)
- [x] 2.3 Implement `reno areas` (room area/perimeter via shoelace formula, total)
- [x] 2.4 Implement `reno render` (plan.yaml → SVG with rooms, labels, walls, openings)
- [x] 2.5 Implement `reno new <name>` (idempotent workspace scaffold, `--dry-run`)
- [x] 2.6 Implement `reno status <project>` (print stage table from status.yaml)
- [x] 2.7 Add pytest coverage for validation, areas, render and scaffolding

- [x] 2.8 Implement `reno model` (glTF + OBJ/MTL, openings cut, unknown walls highlighted, `--preview` isometric SVG)
- [x] 2.9 Add tests for 3D mesh, glTF buffer consistency, OBJ indices and cutaway preview

## 2a. Input ingestion

- [x] 2a.1 Extend workspace template with `inputs/notes/`, `inputs/changes/` and `changes.md`
- [x] 2a.2 Implement `reno inputs` manifest (folder/extension/keyword classification, preserve user edits, flag missing, report unsupported)
- [x] 2a.3 DOCX → Markdown derivative (standard library only)
- [x] 2a.4 SVG → PNG (rsvg-convert, then qlmanage) and SVG text-label extraction; HEIC → JPEG via sips; warn when converters are absent
- [x] 2a.5 Tests for classification, preservation, DOCX extraction and SVG labels
- [x] 2a.6 Tighten `.gitignore` so `projects/*/` is ignored except `projects/example/`

## 3. Agent team

- [x] 3.1 Create `.claude/agents/project-manager.md`
- [x] 3.2 Create `.claude/agents/architect.md`
- [x] 3.3 Create `.claude/agents/renovation-specialist.md`
- [x] 3.4 Create `.claude/agents/interior-designer.md`

## 4. Domain skills

- [x] 4.1 `reno-intake` (brief questionnaire, photo index, `reno inputs`, markup legend, change-request register)
- [x] 4.2 `reno-digitise-plan` (vision extraction incl. multi-level sheets, scale calibration, 2D + 3D verify loop)
- [x] 4.3 `reno-site-survey` (per-room condition report, red flags, retain/refurbish/replace)
- [x] 4.4 `reno-space-planning` (layout options, clearances, structural flags)
- [x] 4.5 `reno-interior-concept` (style, palette, materials, lighting, FF&E schedule)
- [x] 4.6 `reno-cost-estimate` (rate card, quantities, contingency, value engineering)
- [x] 4.7 `reno-phasing` (trade sequence, habitability, Mermaid Gantt)
- [x] 4.8 `reno-design-package` (assembly, executive summary, link check, rubric)

## 5. Templates, data and catalogue

- [x] 5.1 Add workspace templates (`templates/project/`) used by `reno new`
- [x] 5.2 Add sample rate card `data/rate-cards/uk-sample-2026.yaml` labelled as illustrative
- [x] 5.3 Write `docs/tooling.md` (skills, tools, external projects with stage/status/reason)
- [x] 5.4 Write `docs/spikes.md` with a spike entry per `evaluate` item
- [x] 5.5 Write `docs/workflow.md` with a Mermaid diagram of stages, owners and hand-offs

## 6. Example project and verification

- [x] 6.1 Create `projects/example/` with synthetic brief, plan.yaml, photo index and status
- [x] 6.2 Validate, compute areas and render the example plan; commit the SVG
- [x] 6.3 Run the test suite and `openspec validate`
- [x] 6.4 Run the agent pipeline end-to-end (intake → package) and fix gaps found. Done on a private real project (git-ignored); fixes committed: `reno model --level`, `reno review`, label fitting, manifest `superseded` role, intake markup extents, listing URLs, VAT basis in estimates, `scripts/check_links.py`
- [ ] 6.5 Sync `reno-*` skills and agents to `.github/` and `.opencode/` for Copilot/OpenCode

## 7. Follow-ups from the first real run

- [ ] 7.1 Add fixtures to the plan schema (WC, shower, kitchen runs, cupboards) so layouts and renders show them instead of notes
- [ ] 7.2 Add an optional `orientation` (north bearing) to the plan schema and show a north arrow in renders
- [ ] 7.3 `reno estimate`: compute totals from a rate card + quantities YAML (prelims, escalation, contingency, VAT basis) instead of per-project scripts
- [ ] 7.4 Package export to HTML/PDF (pandoc) with embedded plans
- [ ] 7.5 Add a `phase` field to change requests in a machine-readable register (changes.yaml) for validation
- [ ] 7.6 Mid-run guidance: re-brief running agents when the user adds requirements (the pattern used repeatedly in the first run)
