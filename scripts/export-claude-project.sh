#!/usr/bin/env bash
# Collect the files a claude.ai Project needs as knowledge into one flat folder for upload.
# Idempotent: rebuilds the output folder each run. Usage: scripts/export-claude-project.sh [--dry-run] [out_dir]
set -euo pipefail

log_info() { echo "ℹ $*"; }
log_success() { echo "✓ $*"; }

DRY_RUN=false
if [[ "${1:-}" == "--dry-run" ]]; then DRY_RUN=true; shift; fi
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$ROOT/tmp/claude-project}"

# source → flat name in the project knowledge
declare -a FILES=(
  "README.md:README.md"
  "AGENTS.md:AGENTS.md"
  "docs/workflow.md:workflow.md"
  "docs/inputs.md:inputs.md"
  "docs/standards.md:standards.md"
  "docs/tooling.md:tooling.md"
  "schemas/plan.schema.json:plan.schema.json"
  "projects/example/plan.yaml:example-plan.yaml"
  "projects/example/brief.md:example-brief.md"
  "templates/project/brief.md:template-brief.md"
  "templates/standards.md:template-standards.md"
  "templates/project/changes.md:template-changes.md"
  "templates/project/decisions.md:template-decisions.md"
  "data/rate-cards/uk-sample-2026.yaml:rate-card-uk-sample-2026.yaml"
)
for f in "$ROOT"/docs/guides/*.md; do FILES+=("docs/guides/$(basename "$f"):guide-$(basename "$f")"); done
for f in "$ROOT"/templates/project/delivery/*; do FILES+=("templates/project/delivery/$(basename "$f"):template-delivery-$(basename "$f")"); done
for f in "$ROOT"/.claude/agents/*.md; do FILES+=(".claude/agents/$(basename "$f"):agent-$(basename "$f")"); done
for d in "$ROOT"/.claude/skills/reno-*/; do n="$(basename "$d")"; FILES+=(".claude/skills/$n/SKILL.md:skill-$n.md"); done

if [[ "$DRY_RUN" == "true" ]]; then
  for entry in "${FILES[@]}"; do log_info "[DRY-RUN] Would copy ${entry%%:*} → $OUT/${entry##*:}"; done
  exit 0
fi

rm -rf "$OUT" && mkdir -p "$OUT"
for entry in "${FILES[@]}"; do cp "$ROOT/${entry%%:*}" "$OUT/${entry##*:}"; done
sed '1d' "$ROOT/docs/claude-project/instructions.md" > "$OUT/_PROJECT_INSTRUCTIONS.txt"
log_success "${#FILES[@]} knowledge files in $OUT"
log_info "Upload them in the claude.ai Project (+ Add content → Upload files)."
log_info "Paste _PROJECT_INSTRUCTIONS.txt into the Project's custom instructions (don't upload it as knowledge)."
