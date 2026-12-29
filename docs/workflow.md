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
| estimate | renovation-specialist | option, schedule, rate card, published prices | estimate/costs.yaml, estimate.md | within budget or VE agreed |
| phasing | renovation-specialist | estimate, brief | estimate/phasing.md | — |
| package | project-manager | everything | package/README.md | rubric ≥ 4 on every criterion |

State lives in `status.yaml`; decisions in `decisions.md`; requested changes in `changes.md`. Hand-offs are files, never chat-only context.

**Design standards** (optional) are the household's own rules, in `sources/design-docs/` for every project or `inputs/standards/` for one. When there are any, the architect and interior designer follow them, and the project manager checks each layout and the concept against them in `design/standards-check.md`. See [standards.md](standards.md).

## After the package

The pipeline ends with a design package. Approvals, pricing, building work and handover are run by the household and its professionals, using the templates in `delivery/` and the [UK renovation guides](guides/README.md). The project manager agent helps fill them in and keeps them consistent with `decisions.md`, `changes.md` and `estimate/`.

| Stage | Owner | Reads | Writes in `delivery/` | Gate |
|---|---|---|---|---|
| discovery and approvals | project-manager | brief, survey, layouts | `01-discovery.md`, `02-approvals.md` | consents granted or dated |
| specification | renovation-specialist | option, schedule, survey, estimate | `04-specification.md` | a builder could price it without guessing |
| quotes and contract | project-manager | specification, estimate | `03-cost-tracker.csv`, `05-quotes.md`, `05b-specialist-quotes.md`, `06-contract-and-pre-start.md` | user signs contract |
| on site | project-manager | phasing, contract | `07-site-log.md`, `08-variations.md`, `09-inspections-and-sign-offs.md` | hold points passed |
| snagging and handover | project-manager | sign-offs | `10-snag-list.md`, `11-handover.md` | snags closed, certificates received |

Discovery and approvals start during intake and design. These stages aren't tracked in `status.yaml`.

**Phase 2** (`openspec/changes/add-first-fix-trade-agents`) adds electrician, plumber and gas-engineer agents between space-plan and estimate for first-fix services planning.
