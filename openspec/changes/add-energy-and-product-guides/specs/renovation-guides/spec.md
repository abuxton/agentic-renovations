## ADDED Requirements

### Requirement: Energy and product guidance
The guides SHALL cover insulation, windows, heating, solar, stoves and choosing kitchens and bathrooms, and MUST say which source material could not be read.

#### Scenario: Source conflicts with an official page
- **WHEN** a consumer guide conflicts with an official page
- **THEN** the guide follows the official page and `sources.md` records the difference

### Requirement: Specialist quote template
`reno new` SHALL scaffold a comparison sheet for specialist suppliers alongside the main builder's quote sheet.

#### Scenario: Comparing window suppliers
- **WHEN** a homeowner opens `delivery/05b-specialist-quotes.md`
- **THEN** it gives a like-for-like cost table and the questions for that type of purchase
