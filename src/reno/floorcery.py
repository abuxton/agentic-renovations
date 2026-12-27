"""Floorcery, an optional room planner (MIT licence), downloaded and started only when asked. See docs/bathrooms.md."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from reno.external import ExternalToolError, Tool, fetch

TOOL = Tool("Floorcery", "https://github.com/kafk3d/floorcery", "0869446f57ebba41e70ad33c13ef6a252a9bc936")
NODE = (22, 18)  # oldest version it runs on
PORT = 5276


def app_folder() -> Path:
    """Where it is installed. Kept apart from the download, which has to stay unchanged."""
    return TOOL.folder.with_name(TOOL.folder.name + "-app")


def check_node() -> None:
    try:
        version = subprocess.run(["node", "--version"], capture_output=True, text=True, check=True).stdout
    except (FileNotFoundError, subprocess.CalledProcessError):
        version = ""
    found = re.match(r"v(\d+)\.(\d+)", version)
    if not found or tuple(map(int, found.groups())) < NODE or not shutil.which("npm"):
        raise ExternalToolError(f"Floorcery needs Node {NODE[0]}.{NODE[1]} or newer, with npm (https://nodejs.org); "
                                f"found {version.strip() or 'none'}")


def install() -> Path:
    """Download Floorcery and its packages on first use. Package install scripts are not run."""
    app = app_folder()
    if app.is_dir():
        return app
    source = fetch(TOOL)
    # Install elsewhere first, so a failed install is never mistaken for a good one.
    with tempfile.TemporaryDirectory(dir=app.parent) as tmp:
        new = Path(tmp) / "app"
        shutil.copytree(source, new, ignore=shutil.ignore_patterns(".git"))
        done = subprocess.run(["npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund"], cwd=new,
                              capture_output=True, text=True)
        if done.returncode:
            reason = (done.stderr.strip().splitlines() or ["npm gave no reason"])[-1]
            raise ExternalToolError(f"couldn't install Floorcery's packages: {reason}")
        new.rename(app)
    return app


def serve(app: Path) -> int:
    """Run it on this computer only, until Ctrl+C."""
    try:
        return subprocess.run(["npm", "run", "dev", "--", "--host", "localhost", "--port", str(PORT), "--strictPort"],
                              cwd=app).returncode
    except KeyboardInterrupt:
        return 0
