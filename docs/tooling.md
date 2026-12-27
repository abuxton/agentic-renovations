# Tooling catalogue

Status: **adopted** (used now), **evaluate** (spike in [spikes.md](spikes.md)), **rejected**.
The core pipeline needs only Claude Code, git, Python 3.12 and uv. Everything else is optional, with a fallback.

## Agent skills (from `~/.agents/skills`, no install needed)

| Skill | Stage | Use | Status |
|---|---|---|---|
| openspec-* | all | Spec-driven changes to this repo | adopted |
| git-workflow, git-commit | all | Branching and Conventional Commits | adopted |
| to-questionnaire, grilling | intake | Fill gaps in the brief, stress-test goals vs budget | adopted |
| document-conversion | intake | PDF and other formats → Markdown/images | adopted |
| create-architectural-decision-record | all | Format for `decisions.md` entries | adopted |
| war-room-checkpoint | space-plan | Irreversible decisions (structure, wet-room moves) | adopted |
| research, doublecheck | space-plan, estimate | Check regulation and product claims against sources | adopted |
| playwright-cli | concept | Product sourcing (optional, links marked unverified) | adopted (optional) |
| workflow-diagram | phasing | Mermaid Gantt/flow conventions | adopted |
| dataviz | estimate | Budget charts | adopted |
| frontend-slides | package | Client presentation | adopted (optional) |
| agentic-eval | package | Rubric quality gate | adopted |
| writing-skills, skill-creator | repo | Authoring `reno-*` skills | adopted |
| agent-teams | — | Parallel stages via filesystem protocol | evaluate later (pipeline is mostly sequential) |

## Project tools

| Tool | Stage | Use | Required | Fallback | Status |
|---|---|---|---|---|---|
| `reno` CLI (this repo) | all | validate, areas, render, model, inputs, status | yes | — | adopted |
| `reno running-costs` | energy choices | Compare heating running costs from dated price cap rates or your own | no | Installer's calculation | adopted |
| `reno sources` | repo | Flag expired or unchecked facts in the guides | no | "Known dates" in `docs/guides/sources.md` | adopted |
| Claude vision | intake, digitise, survey | Read plans, markups and photos | yes | — | adopted |
| librsvg `rsvg-convert` | intake | SVG → PNG | no | macOS `qlmanage`, then labels only | adopted (optional) |
| macOS `sips` | intake | HEIC → JPEG | no | ask user to export JPEG | adopted (optional) |
| pandoc | package | Markdown → PDF/DOCX | no | Markdown package | adopted (optional) |

## 3D and CAD

| Project | Use | Status | Reason |
|---|---|---|---|
| `reno model` (glTF/OBJ) | Massing model from plan.yaml | adopted | Zero deps; opens in Blender, web viewers, Reality Converter (→ USDZ/AR) |
| Blender (+ an MCP bridge) | Photoreal renders, materials from schedule | evaluate — [S-01](spikes.md#s-01-blender-renders) | Powerful but heavy; renders are optional |
| Sweet Home 3D | Homeowner-friendly furnishing of the OBJ model | evaluate — [S-02](spikes.md#s-02-sweet-home-3d) | Free, approachable; check OBJ import fidelity |
| ezdxf | DXF export for architects/CAD | evaluate — [S-03](spikes.md#s-03-dxf-and-ifc-export) | Lets professionals start from our geometry |
| IfcOpenShell | IFC/BIM export | evaluate — [S-03](spikes.md#s-03-dxf-and-ifc-export) | Rich semantics; heavy for this scale |
| KitchenBuilder | Clickable 3D kitchen from `kitchen.yaml` | optional — `reno kitchen --draw`, [docs](kitchens.md) | Fetched when first used. It has no licence, so never copy it here or publish its pages. Findings: [S-07](spikes.md#s-07-kitchenbuilder) |
| Floorcery | 3D room planner for `bathroom.yaml` | optional — `reno bathroom --draw`, [docs](bathrooms.md) | MIT licence. Fetched when first used; needs Node. Findings: [S-08](spikes.md#s-08-floorcery) |
| FloorplanToBlender3d | Plan image → 3D directly | rejected (as primary) | Skips validated plan.yaml; measurements can't be checked |

## Plan and photo AI

| Project | Use | Status | Reason |
|---|---|---|---|
| CubiCasa5k | Floor-plan segmentation model | evaluate — [S-04](spikes.md#s-04-floor-plan-recognition) | May improve wall/room extraction on clean agent plans |
| Stable Diffusion + ControlNet (MLSD/depth) | Restyle room photos keeping geometry | evaluate — [S-05](spikes.md#s-05-photo-restyling) | Strong client value; needs a GPU or hosted API |
| Monocular depth (e.g. Depth Anything) | Rough measurements from photos | evaluate — [S-06](spikes.md#s-06-photo-measurement) | Hints only; never replaces a tape |
