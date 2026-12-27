## ADDED Requirements

### Requirement: Layout checks
`reno kitchen` SHALL check the units in `design/kitchen.yaml` against the walls, doors and windows of the plan it names, and list what there is to price.

#### Scenario: Unit doesn't fit
- **WHEN** a unit runs past its wall, covers a door or window, overlaps another or leaves less than 1.0 m between facing runs
- **THEN** the unit and the size of the problem are reported

### Requirement: Quantities from the layout
A cost line SHALL be able to take its quantity from the kitchen layout.

#### Scenario: Layout changes
- **WHEN** a unit is added to the layout
- **THEN** `reno costs` prices it without a change to `costs.yaml`, or warns that no line prices it

#### Scenario: Name not recognised
- **WHEN** a line asks for a quantity that doesn't exist
- **THEN** pricing stops with a message listing the names that do

### Requirement: Optional 3D drawing
`reno kitchen --draw` SHALL fetch KitchenBuilder from its own repository, at a reviewed commit, only when a drawing is asked for.

#### Scenario: Not asked for
- **WHEN** `--draw` isn't used
- **THEN** nothing is downloaded and every other command works

#### Scenario: Download fails or was changed
- **WHEN** the tool can't be downloaded, or the cached copy differs from the reviewed commit
- **THEN** nothing from it is run and the message says what to do

#### Scenario: No licence
- **WHEN** a page is written
- **THEN** the user is told not to publish it, and git ignores it
