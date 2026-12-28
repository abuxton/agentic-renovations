# Spec Delta

## Purpose
Run `reno` as one command on the `PATH`, without `uv` or a Python environment, while keeping `uv run reno` working for development.

## ADDED Requirements

### Requirement: Build a stand-alone executable
`make build` SHALL produce `dist/reno`, one executable that runs every `reno` command without `uv`, the repo checkout or an installed Python. It SHALL bundle the plan schema, the project template and the `data/` files.

#### Scenario: Runs outside the repo
- **WHEN** `dist/reno validate <project>` runs from a folder outside the repo
- **THEN** it validates the plan against the bundled schema

#### Scenario: Scaffold from the bundle
- **WHEN** the binary runs `reno new my-house` in a folder
- **THEN** it creates `./projects/my-house` from the bundled template

### Requirement: Install and remove
`make install` SHALL copy the executable to `$(BINDIR)` (default `~/.local/bin`) and `make uninstall` SHALL remove it. Both SHALL be safe to re-run. `make clean` SHALL remove build output only.

#### Scenario: Re-install
- **WHEN** `make install` runs twice
- **THEN** the second run replaces the binary and succeeds

### Requirement: Hints match how reno was run
Error hints SHALL suggest `reno …` when run as the binary and `uv run reno …` when run from the source tree.

#### Scenario: Binary hint
- **WHEN** the binary is given a missing project folder
- **THEN** the hint reads `reno <command> …`, not `uv run reno …`
