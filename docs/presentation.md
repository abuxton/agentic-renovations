# Presentation pages (`reno present`)

`uv run reno present projects/<p>` builds `projects/<p>/presentation/`:

| Page | Shows |
|---|---|
| `index.html` | KPIs, summary, the finished house with changes highlighted, programme timeline, cost against budget, option cards, risks, document links |
| `option-<id>.html` | Plan with changes vs the existing plan, 3D cutaway, pros/cons, CRs, room-area changes, and the option's phases |
| `phase-<id>.html` | Dates on the timeline, the plan changes made **in that phase** and cumulatively, scope, living-in arrangements, gates and certificates, CRs, cost range, cost build-up (works → total) and cost by trade |

Plans are compared by geometry: **green** = new wall or opening, **red dashed** = wall removed or opening infilled. Keep unchanged walls at identical coordinates across plan files so only real changes show.

## `design/presentation.yaml`

Owned by the project manager. Generate the numbers from `estimate/estimate.yaml` with a script rather than typing them.

```yaml
title: Orangery renovation: options and plan
subtitle: One-paragraph description
disclaimer: Design guidance, not certified drawings...
base_plan: plan.yaml                      # existing layout
budget: {low: 130000, high: 160000}
budget_check: {label: "Now: phases 0 + C + A1", cost: {low: 89558, expected: 158891, high: 284634}}
kpis: [{value: "£158.9k", label: "0 + C + A1 expected"}]
summary: ["Bullet", "..."]
risks: ["..."]
links: [{label: Cost estimate, href: estimate/estimate.md}]   # relative to the project folder
options:
  - id: "2"
    title: Glazed protected hall
    plan: design/plan-option-2.yaml
    status: selected            # selected | recommended | considered
    relative_cost: "££"
    summary: ...
    pros: [...]
    cons: [...]
    crs: [CR-002, ...]
phases:                         # in delivery order
  - id: A1
    name: Ground floor core + heating
    start: 2027-04-12
    end: 2027-08-07
    funded: true                # false = hatched "later" bar, hollow cost dot
    plan: design/plan-option-2-a1.yaml   # plan AFTER this phase (omit if no layout change)
    option: "2"                 # lists the phase on that option's page
    summary: ...
    scope: [...]
    habitability: ...
    gates: [...]
    crs: [...]
    cost: {low: 70327, expected: 126709, high: 224164}        # incl. contingency + VAT
    buildup: [{label: Works, amount: 69700}, {label: VAT, amount: 21100}]   # sums to cost.expected
    breakdown: [{label: kitchen, amount: 13500}]              # ex VAT by trade
    breakdown_note: Ex VAT, before markups.
```
