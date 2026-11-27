from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = REPO_ROOT / "schemas" / "plan.schema.json"
TEMPLATE_DIR = REPO_ROOT / "templates" / "project"
PROJECTS_DIR = REPO_ROOT / "projects"
