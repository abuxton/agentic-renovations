## ADDED Requirements

### Requirement: Line-by-line breakdown
`reno costs` SHALL show every cost line with its quantity, its low, medium and high amounts and their sources, followed by each step from the works to the total.

#### Scenario: Different sources for each figure
- **WHEN** low, medium and high come from different pages
- **THEN** each figure shows its own source, link and working

#### Scenario: No published price
- **WHEN** a figure rests on an assumption or has no source
- **THEN** it is marked, and the share of the medium cost that rests on assumptions is shown

#### Scenario: Page doesn't state VAT
- **WHEN** a source's VAT basis is unstated
- **THEN** low is treated as including VAT, high as excluding it and medium as halfway between

### Requirement: Vendor overrides
`reno override` SHALL replace a line's figures with a vendor's price without changing the sourced figures.

#### Scenario: Override saved
- **WHEN** a price, vendor and VAT basis are given
- **THEN** the effect on the line and on each affected total is shown, and the breakdown shows both prices

#### Scenario: Price covers less than the line
- **WHEN** the line says what it covers and no extra cost is given
- **THEN** the command warns the user

#### Scenario: Override removed
- **WHEN** `--remove` is used
- **THEN** the sourced figures apply again

### Requirement: Costs on presentation pages
`reno present` SHALL use the sourced costs and overrides for the options and phases that `costs.yaml` names, and link to the breakdown.

#### Scenario: Typed figures remain
- **WHEN** a price is overridden and the page still has typed figures
- **THEN** the overview names the parts that don't include the override
