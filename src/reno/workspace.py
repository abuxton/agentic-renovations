"""Create and inspect project workspaces."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

from reno.paths import TEMPLATE_DIR

NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def scaffold(name: str, projects_dir: Path, dry_run: bool = False) -> list[Path]:
    """Copy the project template; never overwrite existing files. Returns paths created."""
    if not NAME_RE.match(name):
        raise ValueError(f"project name must be kebab-case: {name!r}")
    dest = projects_dir / name
    created: list[Path] = []
    for src in sorted(TEMPLATE_DIR.rglob("*")):
        target = dest / src.relative_to(TEMPLATE_DIR)
        if target.exists():
            continue
        created.append(target)
        if dry_run:
            continue
        if src.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(src.read_text().replace("{{project}}", name))
    return created


def load_status(project: Path) -> dict:
    return yaml.safe_load((project / "status.yaml").read_text())
