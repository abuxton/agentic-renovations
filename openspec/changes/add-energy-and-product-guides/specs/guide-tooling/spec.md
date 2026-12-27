## ADDED Requirements

### Requirement: Running cost comparison
`reno running-costs` SHALL compare yearly fuel cost for a gas boiler, heat pump and direct electric heating from heat demand or gas use, showing a range and the source of the rates.

#### Scenario: Default rates don't apply yet or have ended
- **WHEN** the default rates don't cover today
- **THEN** the command warns the user

#### Scenario: User's own tariff
- **WHEN** `--gas` or `--electricity` is given
- **THEN** that rate replaces the default

### Requirement: Out-of-date facts
`reno sources` SHALL list facts that have expired, end within a set number of days, or haven't been checked within the review period.

#### Scenario: Strict check
- **WHEN** `--strict` is used and a fact has expired or is stale
- **THEN** the command exits with status 1
