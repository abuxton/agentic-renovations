---
name: reno-design-package
description: Assemble the renovation client package. Executive summary, links to every deliverable, professional referrals list, link check and quality rubric. Use for the final package stage.
---

# Design package

Owner: **project-manager**. Output: `package/README.md` (optionally a PDF via pandoc, or slides via `frontend-slides`).

## package/README.md
1. **Executive summary (one page):** what we're proposing, why it answers the brief, the cost range against budget, programme length, top 3 risks, and decisions still needed.
2. **Contents** with relative links: brief, plan (SVG and 3D), survey summary, layouts and selected option, concept, schedule, estimate, phasing, decisions, change register.
3. **Requires qualified professional:** deduplicated list from all deliverables, each with why and when (before design freeze, before start, during works).
4. **Next steps:** link `delivery/` and say which template to start with (usually approvals, then specification and quotes).
5. **Disclaimer:** design guidance for briefing professionals in the UK. Not certified drawings, structural advice, a quote, or legal/regulatory advice.

## Presentation pages
Write `design/presentation.yaml` (format: `docs/presentation.md`). Link each option and phase to its cost option with `pages` in `estimate/costs.yaml` (see `docs/costs.md`), so its costs, sources and overrides are filled in for you. Give each phase the plan that exists *after* it. If a phase changes the layout and has no plan yet (e.g. an interim after a split phase), ask the architect for one. Then run `uv run reno present projects/<p>`, screenshot the pages, check plans, timeline and charts, and link `presentation/index.html` from `package/README.md`.

## Quality gate (use `agentic-eval` style rubric, score 1–5, fix anything < 4)
| Criterion | Check |
|---|---|
| Traceability | Every CR is accepted/rejected/done; the selected option cites its CRs |
| Numbers | Areas and quantities match `reno areas`; `reno costs` totals match every page |
| Honesty | Estimates labelled indicative; hazards "suspected"; unknown walls flagged |
| UK fit | Nation-specific regulatory references; metric; GBP incl. VAT |
| Coherence | Concept, schedule and estimate all use the selected option |
| Standards | If the manifest lists design standards, `design/standards-check.md` covers every rule, and each broken "must" is approved in `decisions.md` |
| Links | Every relative link resolves: `uv run python scripts/check_links.py package/README.md` (run from the repo root with the project path) |

Then set `status.yaml` → `state: package-ready`, package stage `done`.
