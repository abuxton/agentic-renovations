---
name: reno-phasing
description: Sequence UK renovation works by trade dependency with durations, inspections and habitability, as a phasing plan with a Mermaid Gantt chart. Use for the phasing stage.
---

# Phasing plan

Owner: **renovation-specialist**. Output: `estimate/phasing.md`.

## Standard UK sequence
1. Pre-start: surveys (asbestos R&D, structural, party wall notices in England and Wales: 2 months for party structures, 1 month for boundary walls and excavation), building-control application or building notice, skip/scaffold licences, lead times for kitchens (6–10 weeks) and steels.
2. Strip-out and soft demolition.
3. Structural: propping, openings, steels, padstones. **Building-control inspection.**
4. **First fix:** electrics (cables, back boxes), plumbing (supply and waste), heating pipework, gas runs (Gas Safe), ventilation ducting. Inspections before covering.
5. Insulation, boarding, plastering, then drying time (allow 1 day per mm of skim, more for backing coats).
6. Floors (screed drying ~1 day per mm for the first 40 mm), tiling.
7. **Second fix:** kitchen fit, sanitaryware, sockets and switches, radiators, appliances, joinery. Certification: Part P/EIC, Gas Safe commissioning, building-control completion.
8. Decoration, final floor finishes, snagging, furnishing.

## phasing.md
- Phase table: phase, weeks, rooms affected, trades, inspections, **habitable?** (kitchen facility, working WC/shower, heating). If the household is living in, keep one bathroom and a temporary kitchen working in every phase, or flag the gap with dates.
- A Mermaid `gantt` chart (use the `workflow-diagram` skill conventions).
- Critical path and lead-time risks.
