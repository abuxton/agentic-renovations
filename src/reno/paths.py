from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = REPO_ROOT / "schemas" / "plan.schema.json"
TEMPLATE_DIR = REPO_ROOT / "templates" / "project"
SHARED_STANDARDS_DIR = REPO_ROOT / "sources" / "design-docs"
PROJECTS_DIR = REPO_ROOT / "projects"
ENERGY_PRICES_PATH = REPO_ROOT / "data" / "energy-prices.yaml"
DATED_FACTS_PATH = REPO_ROOT / "data" / "dated-facts.yaml"
