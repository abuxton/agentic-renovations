# Presentation pages (`reno present`)

`uv run reno present projects/<p>` builds `projects/<p>/presentation/`:

| Page | Shows |
|---|---|
| `index.html` | KPIs, summary, the finished house with changes highlighted, programme timeline, cost against budget, option cards, risks, document links |
| `option-<id>.html` | Plan with changes vs the existing plan, 3D cutaway, pros/cons, CRs, room-area changes, and the option's phases |
| `phase-<id>.html` | Dates on the timeline, the plan changes made **in that phase** and cumulatively, scope, living-in arrangements, gates and certificates, CRs, cost range, cost build-up (works → total) and cost by trade |

Plans are compared by geometry: **green** = new wall or opening, **red dashed** = wall removed or opening infilled. Keep unchanged walls at identical coordinates across plan files so only real changes show.

## `design/presentation.yaml`

Owned by the project manager. When the project has `estimate/costs.yaml`, `reno present` fills in `cost`, `buildup` and `breakdown` for the options and phases it names, applies any overrides, and adds `costs.html` with every line and its sources. Use `estimate: <cost option>` in `kpis` and `budget_check` in place of a typed figure. See [costs](costs.md#costs-on-the-presentation-pages). Without that file, generate the numbers with a script rather than typing them.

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

### Costed alternatives, running total and savings

Options can carry their own cost so alternatives for one phase (for example three ways to build a rear room) are compared side by side:

```yaml
options_heading: "Rear room: three ways to build it"   # default "Layout options"
options_intro: Same footprint; walls, roof, heating and approvals differ.
options:
  - id: 7b
    title: Orangery
    plan: design/plan-option-r3-7b-orangery.yaml
    status: recommended
    funded: false                     # hollow dot in the comparison chart
    cost: {low: 50624, expected: 81988, high: 126741}
    facts:                            # rows of the comparison table, in order
      - {label: Weeks on site, value: "4-6"}
      - {label: Approvals, value: Building regulations}
    buildup: [...]                    # optional, as for phases
    breakdown: [...]
phases:
  - id: "7"
    name: Rear room
    variants: ["7a", "7b", "7c"]      # phase page shows the comparison and each variant's plan
running_total:                        # cumulative cost after each phase, drawn against the budget band
  - {label: "0 Preparation", cost: {low: 5124, expected: 8907, high: 15132}}
savings:
  intro: Ways to close the gap
  items: [{option: Smaller drive, saving: 7300, cost_to_brief: Loses the wider frontage}]
```

The overview shows the comparison (cost-range chart and facts table) above the option cards; each costed option page shows its cost KPIs, build-up and facts.
