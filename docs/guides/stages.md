# Stages of a renovation

Each stage ends at a **gate**: the things that should be true before you commit more money. Small jobs pass through some stages in an afternoon, but skipping one usually means paying for it later.

```mermaid
flowchart LR
  S0[0 Discovery] --> S1[1 Survey and<br/>feasibility] --> S2[2 Design and<br/>approvals] --> S3[3 Specify, price<br/>and appoint] --> S4[4 Pre-start]
  S4 --> S5[5 Strip-out<br/>and shell] --> S6[6 First fix] --> S7[7 Close up and<br/>second fix] --> S8[8 Snag and<br/>hand over] --> S9[9 Aftercare]
```

| Stage | RIBA stage (roughly) | `reno` pipeline | Template |
|---|---|---|---|
| 0 Discovery | 0–1 | intake | `brief.md`, `delivery/01-discovery.md` |
| 1 Survey and feasibility | 1–2 | digitise, survey, space-plan | `survey/`, `delivery/01-discovery.md` |
| 2 Design and approvals | 2–4 | space-plan, concept, estimate | `delivery/02-approvals.md` |
| 3 Specify, price and appoint | 4 | estimate, phasing, package | `delivery/03` to `06` |
| 4 Pre-start | 4–5 | after the package | `delivery/06-contract-and-pre-start.md` |
| 5–7 Building work | 5 | after the package | `delivery/07` to `09` |
| 8 Snag and hand over | 6 | after the package | `delivery/10`, `delivery/11` |
| 9 Aftercare | 7 | after the package | `delivery/11-handover.md` |

## 0 Discovery

**Question:** what do we need, what have we got, and is it worth doing?

- Write the brief: ranked goals, rooms in scope, must-keeps, budget limit and deadline.
- Record the facts that decide the rules: UK nation, council, age, tenure, listed status, conservation area, Article 4 direction, covenants.
- Collect what exists: title documents, old plans, past planning and building control records, boiler and electrical certificates, guarantees.
- Decide whether you will live there during the works. It affects cost, sequence and duration.
- Look at local sale prices if the work must pay for itself. Some areas have a ceiling that the work won't lift.

**Gate:** goals ranked, budget limit set, property facts recorded.

## 1 Survey and feasibility

**Question:** what is wrong with the building, and can the idea be built?

| Survey | When | Who |
|---|---|---|
| RICS Home Survey Level 3 | Older, altered, unusual or run-down homes, or before major works | RICS surveyor |
| Structural inspection | Cracks, sagging or bowing, or any plan to remove or load a wall | Structural engineer |
| Damp and timber | Tide marks, musty smells, soft timber | Independent surveyor, not only a firm selling the treatment |
| Asbestos refurbishment and demolition survey | Pre-2000 building where the fabric will be disturbed | UKAS-accredited surveying organisation |
| Electrical condition report (EICR) | Old or unknown wiring | Registered electrician |
| Heating and gas check | Old boiler, or a change of heat source | Gas Safe engineer, or MCS installer for heat pumps |
| CCTV drain survey | Extension, new bathroom, slow drains, or trees near drains | Drainage contractor |
| Measured survey | Any layout change or extension | Measured building surveyor or architect |
| Bat survey | Roof or loft work where bats may be present | Licensed ecologist. Book early because the survey season is limited |

Then test the idea: rough layout, rough cost, and the consents it triggers ([approvals.md](approvals.md)). Fix the cause of damp or movement before designing finishes over it.

**Gate:** no unexplained major defect, a feasible layout, and a cost range within budget including contingency.

## 2 Design and approvals

**Question:** what exactly are we building, and are we allowed to?

- Choose one layout and record why. Moving kitchens, bathrooms or structure later is expensive.
- Get structural calculations and building control drawings where needed.
- Apply for planning permission, or a lawful development certificate if you rely on permitted development.
- Apply for listed building consent, leaseholder or freeholder consent, and sewer build-over approval where relevant.
- Serve party wall notices (England and Wales).
- Put lead times on one list: steel, windows, kitchen, bespoke joinery, heat pump, stone and tiles.

**Gate:** design frozen, consents granted or dated, estimate updated.

## 3 Specify, price and appoint

**Question:** who will do it, for what price, on what terms?

- Write the specification. Anything not written down becomes an assumption in someone's quote.
- Get at least three written quotes against the same documents and compare them line by line.
- Check insurance, registrations and recent similar jobs.
- Agree a written contract with a payment schedule, a change process and a defects period.

**Gate:** price, contingency, fees and VAT fit the budget, and the contract is signed.

## 4 Pre-start

- Building control application accepted, and notice of start agreed.
- Home insurer told **before** work starts. Check cover for the existing building, the works, and an empty house.
- Asbestos results shared with everyone who will disturb the fabric.
- Party wall awards or consents in place, and the neighbours' condition photographed.
- Skip, scaffold and parking licences, site access, storage, toilet, power and water agreed.
- Isolation of services arranged with the right registered person.
- Temporary kitchen and bathroom, or somewhere else to live.
- Dated photos of every room and the outside.

**Gate:** the [pre-start checklist](../../templates/project/delivery/06-contract-and-pre-start.md) has no open "must have" items.

## 5 Strip-out and shell

1. Protect what stays. Licensed or trained removal of any asbestos.
2. Strip out, then **stop and look**. This is when hidden rot, bad wiring and missing lintels appear. Update the scope and cost before going on.
3. Temporary support, foundations, steels and masonry.
4. Roof, windows, external doors, gutters, drainage and external repairs.

**Checks before moving on:** foundations, damp-proof course, drains, steels and padstones inspected by building control and, where they designed them, the engineer.

**Gate:** structurally sound and weathertight.

## 6 First fix

Everything hidden in walls, floors and ceilings: stud walls, pipes, wastes, heating, cables and back boxes, ventilation ducts, data, and support for heavy items such as wall-hung basins.

- Walk every room with the plans **before** first fix starts and mark sockets, switches, lights, radiators and appliances on the walls.
- Settle clashes first: soil pipe falls, duct routes, joist directions and steel positions.
- Pressure-test pipework and complete electrical tests before closing up.
- Photograph every wall and floor with a tape measure in shot.
- Fit insulation and air-tightness measures, and have them inspected.

**Gate:** inspected, tested, photographed, and nothing left to add behind the plaster.

## 7 Close up and second fix

Usual order: boarding → plaster and screed → **drying** → mist coat → kitchen units and sanitaryware → tiling → worktop template, then worktops → second-fix electrics, plumbing and joinery → final decoration → soft floors and carpets.

The order of kitchen, floor and tiling depends on the products. Agree it in writing with the fitters.

- Skim plaster is often ready for paint in about a week, backing coats take longer, and lime can take a month. Go by colour and moisture reading, not the calendar.
- Test screed for moisture before laying timber, vinyl or tile. Follow the floor maker's limit.
- Measure for worktops, shower screens and fitted wardrobes only after the surfaces are finished.

**Gate:** everything works, is commissioned and has a certificate on the way.

## 8 Snag and hand over

- The builder snags first, then you do, room by room, in daylight.
- Agree a date for each fix. Re-inspect before you release the money.
- Get the building control completion certificate, trade certificates, manuals and warranties.
- Tell your insurer the work is finished and update the rebuild value.

**Gate:** snags closed or listed with dates and money held against them, and certificates received.

## 9 Aftercare

- Diary the end of the defects period (often 6 or 12 months) and inspect a few weeks before it ends.
- Expect small shrinkage cracks as new plaster and timber dry. Report anything that grows, leaks or sticks.
- Service the boiler or heat pump as the warranty requires.
- Release any retention when the listed defects are fixed.

## How long does it take?

Published guides give these ranges. Your own programme comes from `estimate/phasing.md` and the builder.

| Item | Typical time |
|---|---|
| Householder planning decision | 8 weeks from a valid application, longer if complex |
| Party wall notice | 2 months for party walls, 1 month for boundary walls and excavation |
| Bathroom refit | 2–4 weeks on site |
| Kitchen replacement, same layout | A few weeks on site |
| Loft conversion | 4–6 weeks (rooflight) to 8–12 weeks (dormer, hip-to-gable, mansard). Which? is more optimistic: about 4 weeks for a rooflight loft and 8 for a mansard |
| Single-storey extension | 3–6 months on site |
| Whole-house renovation or extension | 3–12 months including design and planning, and often longer for large projects |

Sources: [sources.md](sources.md#stages-and-sequence).
