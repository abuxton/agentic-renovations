## Context

This is a new repository. The goal is a reusable agent toolkit, run from Claude Code (with Copilot/OpenCode able to read the same skills), that takes a homeowner's floor plan and photos to a first-pass renovation design package. The user's environment already has a large library of general skills in `~/.agents/skills/` (OpenSpec, git, research, ADRs, questionnaires, war-room, dataviz, slides, Playwright). What is missing is the domain knowledge: how an architect, builder and interior designer would work through a renovation, and a shared data model they can all read.

Stakeholders: the homeowner (primary user), and the professionals who later receive the package (architect, structural engineer, contractor).

## Goals / Non-Goals

**Goals:**
- A role-based agent team with clear ownership and hand-offs.
- One structured source of truth for the building geometry (`plan.yaml`) so every agent computes from the same numbers.
- Repeatable, inspectable stages whose outputs are plain files in git.
- Honest outputs: assumptions, estimates and hazards are labelled as such.
- A minimal required stack; richer tools plug in optionally.

**Non-Goals:**
- Producing permit or construction drawings, structural calculations or regulatory sign-off.
- Live product pricing or supplier integration.
- A web UI. The interface is Claude Code plus files; a viewer can come later.
- Photorealistic rendering in the core pipeline (kept as an optional integration).

## Decisions

### D1. Roles as Claude Code subagents, stages as skills
Each role is a subagent in `.claude/agents/` with a narrow tool list and a system prompt carrying its professional perspective. Each pipeline stage is a skill in `.claude/skills/reno-*/SKILL.md` containing the procedure, checklists and output templates. Roles reference the skills they own.

- *Why*: Subagents give separate context windows and a distinct voice per discipline; skills keep procedures reusable by any agent (including Copilot/OpenCode via `.github/skills`, `.opencode/skills` copies later).
- *Alternatives*: One mega-agent with a long prompt (context bloat, no separation of concerns); an external framework such as CrewAI/LangGraph (extra runtime and API keys, duplicates what Claude Code already provides).

### D2. Project manager as orchestrator with file-based state
`project-manager` reads and writes `status.yaml` (stage → `todo|in-progress|blocked|done`, owner, outputs) and delegates via the Agent tool. All hand-offs happen through files in the workspace, never through chat-only context.

- *Why*: Any session can resume a project; git history is the audit trail.
- *Alternative*: The `agent-teams` filesystem protocol skill — considered for parallel stages later; overkill for a mostly sequential pipeline now.

### D3. `plan.yaml` + JSON Schema as the geometry model
Plan coordinates in metres (or millimetres, declared by `units`), origin top-left of level, rooms as polygons, walls as centre-line segments with thickness, openings positioned by wall id + offset. Validated by `schemas/plan.schema.json` plus semantic checks (references resolve, polygons closed and non-self-intersecting enough to compute area).

- *Why*: YAML is readable and diffable for humans and agents; a schema catches agent hallucination early; area/quantity maths is deterministic code, not LLM arithmetic.
- *Alternatives*: IFC (accurate but heavy and hard for agents to edit by hand — kept as export target); DXF (geometry without semantics); free-text descriptions (no reliable maths).

### D4. Vision-first digitisation with human verification
The architect uses Claude's vision on the plan image to extract rooms, dimensions and openings into `plan.yaml`, then renders an SVG for side-by-side checking. Scale is calibrated from a printed dimension or one user measurement.

- *Why*: Works on scans, estate-agent plans and hand sketches without training models.
- *Evaluate later*: CubiCasa5k (deep-learning floor-plan parsing) and FloorplanToBlender3d (plan image → 3D) as accuracy boosters for clean estate-agent plans.

### D5. Python CLI `reno` managed by uv
Commands: `new`, `validate`, `areas`, `render`, `status`. Dependencies: `pyyaml`, `jsonschema`; SVG is written directly (no rendering library). Tests in `tests/` with pytest.

- *Why*: Deterministic maths and validation; uv gives reproducible envs with one command. Matches the user's idempotent-script convention (`--dry-run` on writes).
- *Alternative*: Node/TypeScript — equally viable, but the optional CAD/BIM libraries (ezdxf, IfcOpenShell) are Python.

### D6. Skill and tool selection
Adopted from the existing skill library (no new install needed):

| Stage | Skills |
|---|---|
| Workflow | `openspec-*`, `git-workflow`, `git-commit` |
| Intake | `to-questionnaire`, `grilling` (stress-test the brief), `document-conversion` (PDF plans) |
| Decisions | `create-architectural-decision-record` (decision log format), `war-room-checkpoint` (irreversible decisions) |
| Research | `research`, `doublecheck` (regulation/product claims), `playwright-cli` (product sourcing, optional) |
| Outputs | `workflow-diagram` (phasing), `dataviz` (budget charts), `frontend-slides` (client presentation) |
| Quality | `agentic-eval` (rubric scoring of design package), `verification-before-completion` |
| Authoring | `writing-skills`, `skill-creator` (for the new `reno-*` skills) |

New domain skills: `reno-intake`, `reno-digitise-plan`, `reno-site-survey`, `reno-space-planning`, `reno-interior-concept`, `reno-cost-estimate`, `reno-phasing`, `reno-design-package`.

External projects (all optional, listed in `docs/tooling.md`): pandoc (package → PDF/DOCX, adopted-optional), ezdxf (DXF export, evaluate), IfcOpenShell (IFC export, evaluate), Sweet Home 3D (homeowner-friendly 3D model from the plan, evaluate), Blender + an MCP bridge (3D massing/renders, evaluate), CubiCasa5k and FloorplanToBlender3d (plan recognition, evaluate), Stable Diffusion + ControlNet (MLSD/depth) for restyling room photos while preserving geometry (evaluate), monocular depth models such as Depth Anything (photo-based measurement hints, evaluate).

### D7. Cost data as user-owned rate cards
`data/rate-cards/<region>-<yyyy>.yaml` holds unit rates; a clearly-labelled sample card ships with the repo. Estimates print which card and date they used.

- *Why*: Construction costs vary hugely by region and year; hard-coding or LLM-recalled rates would be misleading.

### D8. Dependency-free 3D export (glTF + OBJ)
`reno model` builds a triangle mesh from `plan.yaml` in pure Python and writes glTF 2.0 (embedded base64 buffer) and OBJ/MTL. Walls are boxes split around openings; floors are ear-clipped room polygons; glTF clients compute flat normals. An isometric cutaway SVG preview uses a painter's algorithm.

- *Why*: glTF opens in Blender, web viewers and Apple Reality Converter (→ USDZ for AR on a phone); OBJ imports into Sweet Home 3D and most CAD tools. Zero dependencies keeps the core stack minimal, and the preview lets a vision model check its own digitisation.
- *Alternatives*: trimesh/pygltflib (extra deps for simple geometry); Blender scripting (heavy install; kept as an optional spike for photoreal renders); FloorplanToBlender3d (image → 3D directly, skipping the validated `plan.yaml`, so measurements can't be checked).

### D9. Input ingestion with a manifest and derivatives
Inputs are sorted into `inputs/plans|photos|notes|changes/`. `reno inputs` writes `inputs/manifest.yaml` (role per file, user edits preserved) and puts agent-readable derivatives in `inputs/derived/`: DOCX → Markdown via `zipfile` + XML parsing, SVG → PNG via `rsvg-convert` or macOS `qlmanage` (plus extracted `<text>` labels), HEIC → JPEG via macOS `sips`.

- *Why*: Claude reads JPG/PNG/GIF natively but not DOCX, HEIC or (visually) SVG. Doing conversion in code means every agent sees the same text and images. Folder-first classification is predictable; filename keywords (`markup`, `annotated`, `changes`) catch marked-up plans dropped in `plans/`.
- *Alternatives*: python-docx/cairosvg/pillow-heif (more deps for small gains; can be added later); the `document-conversion` skill (still recommended for PDF and other formats).

### D10. Marked-up plans become change requests via a confirmed legend
Hand-drawn colour strokes on a plan are ambiguous (a purple line could mean a new wall, an extension line or a note). The project manager describes each mark by location, proposes a meaning, and records CRs in `changes.md` only after the user confirms the legend.

- *Why*: Guessing what a mark means could send a wall removal or extension through costing as if agreed.

### D11. Real projects are git-ignored wholesale
`.gitignore` excludes `projects/*/` except `projects/example/`. Real projects are kept local or in a separate private repository.

- *Why*: Generated deliverables (survey, brief, plan.yaml) contain as much personal detail as the inputs.

### D12. UK-only, metric-only
Every project is in the UK. The schema allows only metric units; prompts, skills and templates use UK terms (first fix / second fix, consumer unit, building control, Approved Documents) and the brief records the nation so the right building-control regime is used. Rate cards are GBP with VAT shown separately.

- *Why*: A single jurisdiction keeps guidance concrete and avoids hedged, multi-country answers.

## Risks / Trade-offs

- [Vision misreads dimensions] → Scale calibration, schema validation, SVG overlay review, mandatory user confirmation before the plan stage closes.
- [Agents present guesses as facts about structure or hazards] → Professional-boundary rule in every agent prompt, a "Requires qualified professional" section in every deliverable, and a rubric check in `agentic-eval`.
- [Cost estimates taken as quotes] → Indicative labelling, low/expected/high range, rate-card provenance, contingency line.
- [Privacy of client photos/plans] → `projects/*/inputs/` git-ignored; briefs store region not address.
- [Skill drift between `.claude`, `.github`, `.opencode`] → `.claude/skills` is canonical; a later task syncs copies.
- [Scope creep into rendering] → Photoreal rendering stays optional and behind spikes; the core 3D model is massing only.
- [Painter's-algorithm preview artefacts on complex plans] → The preview is for checking only; glTF in a real viewer is the source of truth.
- [Watermarks and dual metric/imperial labels on agent plans confuse extraction] → The digitisation skill tells agents to prefer metric, treat "max" dimensions as bounding sizes, and cross-check against the sheet's stated floor areas.

## Migration Plan

Greenfield. Rollout is incremental commits on `main` until first publish; then GitHub Flow with feature branches.

## Open Questions

- Should the client package also be published as a shareable web page (artifact) or kept to Markdown/PDF?
- Which optional integration to spike first: Sweet Home 3D export or photo restyling?
- Services design by trade (electrical, plumbing, gas) is deferred to Phase 2: `add-first-fix-trade-agents`.
