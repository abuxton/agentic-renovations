import os
import sys
from pathlib import Path

# A PyInstaller build sets sys.frozen and unpacks the bundled schema, template and data to sys._MEIPASS.
FROZEN = bool(getattr(sys, "frozen", False))

REPO_ROOT = Path(getattr(sys, "_MEIPASS", "")) if FROZEN else Path(__file__).resolve().parents[2]
SCHEMA_PATH = REPO_ROOT / "schemas" / "plan.schema.json"
TEMPLATE_DIR = REPO_ROOT / "templates" / "project"
# Where projects live: $RENO_PROJECTS if set; otherwise the repo's projects/, or ./projects for a
# frozen build (its bundle is temporary).
PROJECTS_DIR = (Path(os.environ["RENO_PROJECTS"]).expanduser() if os.environ.get("RENO_PROJECTS")
                else Path("projects") if FROZEN else REPO_ROOT / "projects")
# The household's own standards, for every project. They are private, so a frozen build never bundles them:
# it reads the sources/ folder beside the projects folder.
SHARED_STANDARDS_DIR = (PROJECTS_DIR.parent if FROZEN else REPO_ROOT) / "sources" / "design-docs"
ENERGY_PRICES_PATH = REPO_ROOT / "data" / "energy-prices.yaml"
DATED_FACTS_PATH = REPO_ROOT / "data" / "dated-facts.yaml"

# How to run reno, for copy-pasteable hints.
RUN = "reno" if FROZEN else "uv run reno"
