# Spec Delta

## Purpose
Let a person or agent find the renovation projects in a folder and see how far each has got, without knowing their folder names in advance.

## ADDED Requirements

### Requirement: Projects folder
`reno new`, `reno list`, `reno show`, `reno summary` and every command that takes a project SHALL take `--path DIR` naming the folder that holds project workspaces. It SHALL default to `$RENO_PROJECTS` when set, otherwise the repo's `projects/` folder, or `./projects` when run as the compiled binary. A project is a direct sub-folder (or a symlink to one) that holds at least one project marker (`status.yaml`, `brief.md`, `plan.yaml`, `inputs/` or `design/`).

#### Scenario: Default folder
- **WHEN** `reno list` runs without `--path`
- **THEN** it lists the projects in the same folder `reno new` creates them in

### Requirement: Project by name
Where a command takes a project, it SHALL accept a bare project name and use `<--path>/<name>` when that folder exists. Otherwise the argument SHALL be treated as a path relative to the current directory, so `projects/example` and `.` keep working.

#### Scenario: Name from anywhere
- **WHEN** `reno validate example` runs from any folder
- **THEN** it validates the `example` project in the projects folder

#### Scenario: Name in another folder
- **WHEN** `reno status my-house --path ~/houses` runs
- **THEN** it shows `~/houses/my-house`

#### Scenario: Unknown name
- **WHEN** the name matches no project and no folder
- **THEN** it exits 1, names the projects folder it looked in, lists the projects there and suggests `reno list`, `--path` and `RENO_PROJECTS`

#### Scenario: Folder missing
- **WHEN** `--path` names a folder that does not exist
- **THEN** the command exits 1, says which folder it looked in and suggests `--path`

### Requirement: List projects
`reno list` SHALL print one line per project, sorted by name, giving the name and its state from `status.yaml` (or `no status.yaml`).

#### Scenario: Broken symlink
- **WHEN** an entry in the folder is a symlink whose target cannot be read
- **THEN** it is listed as unreadable, with its target, and the other projects are still listed

#### Scenario: Not a project
- **WHEN** a sub-folder has none of the project markers
- **THEN** it is not listed

### Requirement: Show a project
`reno show NAME` SHALL print one project's path, state, each stage with its owner, status and note, whether each output listed for the stage exists, and the layout options in `design/`. NAME MAY be a project name inside `--path` or a path to a project folder.

#### Scenario: Unknown name
- **WHEN** NAME matches no project
- **THEN** it exits 1 and lists the projects that do exist

#### Scenario: Outputs checked
- **WHEN** a stage lists `plan.yaml` and the file exists
- **THEN** that output is marked present; a missing one is marked missing

### Requirement: Summarise projects
`reno summary` SHALL print one row per project with its state, stages done out of total, stages in progress, stages blocked and the next stage that is not done.

#### Scenario: All done
- **WHEN** every stage of a project is done
- **THEN** its next stage reads `complete`
