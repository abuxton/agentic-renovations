## ADDED Requirements

### Requirement: Renovation guides
The repo SHALL provide UK renovation guides in `docs/guides/` organised by stage, project type and room, covering approvals, costs, hiring, site management, snagging and handover.

#### Scenario: Reader needs a document for a task
- **WHEN** a reader opens `docs/guides/README.md`
- **THEN** it maps each task to a template and the guide that explains it

### Requirement: Dated sources
Fees, VAT rates, grants, regulatory limits and cost ranges SHALL be traceable to a source in `docs/guides/sources.md` with the date checked. Cost ranges MUST state the VAT basis, or say that the source doesn't.

#### Scenario: Unofficial source
- **WHEN** a figure comes from an unofficial site
- **THEN** the guide marks it so the reader confirms it first

### Requirement: Delivery templates
`reno new` SHALL scaffold `delivery/` with documents for discovery, approvals, cost tracking, specification, quotes, contract and pre-start, site log, variations, inspections and sign-offs, snagging and handover.

#### Scenario: Existing project
- **WHEN** `reno new <name>` is run for a project without `delivery/`
- **THEN** the missing files are added and existing files are unchanged

### Requirement: Professional boundary in delivery documents
Delivery documents SHALL assign technical checks to the qualified person responsible and MUST NOT present a client sign-off as confirmation of compliance.

#### Scenario: Client signs off a stage
- **WHEN** a client completes the stage sign-off
- **THEN** the document states that it releases payment only
