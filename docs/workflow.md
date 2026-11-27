# Workflow

```mermaid
flowchart TD
  subgraph PM[project-manager]
    I[intake<br/>reno-intake]
    K[package<br/>reno-design-package]
  end
  subgraph AR[architect]
    D[digitise<br/>reno-digitise-plan]
    L[space-plan<br/>reno-space-planning]
  end
  subgraph RS[renovation-specialist]
    S[survey<br/>reno-site-survey]
    E[estimate<br/>reno-cost-estimate]
    P[phasing<br/>reno-phasing]
  end
  subgraph ID[interior-designer]
    C[concept<br/>reno-interior-concept]
  end
  I --> D & S
  D --> L
  S --> L
  L -->|user selects option<br/>decisions.md| C
  C --> E
  E -->|over budget → value engineering| L
  E --> P --> K
```

| Stage | Owner | Reads | Writes | Gate |
|---|---|---|---|---|
| intake | project-manager | inputs/* | brief.md, manifest.yaml, changes.md | markup legends confirmed |
| digitise | architect | plans, notes | plan.yaml, plan.svg, plan.gltf, plan-3d.svg | user confirms plan |
| survey | renovation-specialist | photos, index.yaml, brief | survey/*.md | — |
| space-plan | architect | plan, survey, CRs | design/plan-option-*.yaml, layouts.md | user selects option |
| concept | interior-designer | selected option, survey, brief | design/concept.md, schedule.yaml | — |
| estimate | renovation-specialist | option, schedule, rate card | estimate/estimate.* | within budget or VE agreed |
| phasing | renovation-specialist | estimate, brief | estimate/phasing.md | — |
| package | project-manager | everything | package/README.md | rubric ≥ 4 on every criterion |

State lives in `status.yaml`; decisions in `decisions.md`; requested changes in `changes.md`. Hand-offs are files, never chat-only context.

**Phase 2** (`openspec/changes/add-first-fix-trade-agents`) adds electrician, plumber and gas-engineer agents between space-plan and estimate for first-fix services planning.
