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
4. **Disclaimer:** design guidance for briefing professionals in the UK. Not certified drawings, structural advice, a quote, or legal/regulatory advice.

## Quality gate (use `agentic-eval` style rubric, score 1–5, fix anything < 4)
| Criterion | Check |
|---|---|
| Traceability | Every CR is accepted/rejected/done; the selected option cites its CRs |
| Numbers | Areas and quantities match `reno areas`; estimate totals reproduce |
| Honesty | Estimates labelled indicative; hazards "suspected"; unknown walls flagged |
| UK fit | Nation-specific regulatory references; metric; GBP incl. VAT |
| Coherence | Concept, schedule and estimate all use the selected option |
| Links | Every relative link resolves: `uv run python scripts/check_links.py package/README.md` (run from the repo root with the project path) |

Then set `status.yaml` → `state: package-ready`, package stage `done`.
