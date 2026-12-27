"""`reno` command-line interface."""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date
from pathlib import Path

import yaml

from reno import energy, facts
from reno import plan as plan_mod
from reno.ingest import ingest
from reno import workspace
from reno.paths import PROJECTS_DIR
from reno.model3d import build_mesh, to_gltf, to_isometric_svg, to_obj
from reno.render import render_svg
from reno.review import build_review
from reno.present import write_presentation


def log_info(msg: str) -> None:
    print(f"ℹ {msg}")


def log_success(msg: str) -> None:
    print(f"✓ {msg}")


def log_error(msg: str) -> None:
    print(f"✗ {msg}", file=sys.stderr)


def log_hint(msg: str) -> None:
    print(f"  → {msg}", file=sys.stderr)


# Files or folders whose presence marks a directory as a project workspace.
PROJECT_MARKERS = ("status.yaml", "brief.md", "plan.yaml", "inputs", "design")


def _is_project(path: Path) -> bool:
    return path.is_dir() and any((path / m).exists() for m in PROJECT_MARKERS)


def _enclosing_project(path: Path) -> Path | None:
    """The nearest parent of `path` that holds a status.yaml, if any (keeps symlinked paths)."""
    # abspath collapses `..` without following symlinks, so ../other is not seen as inside the cwd.
    for parent in Path(os.path.abspath(path)).parents:
        if (parent / "status.yaml").is_file():
            return parent
    return None


def _rel(path: Path) -> str:
    """`path` relative to the current directory where possible, for copy-pasteable hints."""
    try:
        return str(path.absolute().relative_to(Path.cwd().absolute()))
    except ValueError:
        return str(path)


def check_project(project: Path, command: str) -> bool:
    """Explain, and return False, when `project` is not a usable project folder."""
    if not project.exists():
        log_error(f"project folder not found: {project}")
        log_hint(f"looked in {project.absolute()}")
        guess = PROJECTS_DIR / project.name
        if project.name and _is_project(guess) and guess.absolute() != project.absolute():
            log_hint(f"did you mean: uv run reno {command} {_rel(guess)}")
        else:
            log_hint(f"pass the project folder, e.g. uv run reno {command} projects/example")
            log_hint("create a new one with: uv run reno new <name>")
        return False
    if not project.is_dir():
        log_error(f"{project} is a file; `reno {command}` needs the project folder")
        parent = _enclosing_project(project)
        if parent:
            log_hint(f"try: uv run reno {command} {_rel(parent)}")
        return False
    if (project / "status.yaml").is_file():
        return True
    parent = _enclosing_project(project)
    if parent:
        log_error(f"{project} is a folder inside a project, not the project folder itself")
        log_hint(f"commands take the project root ({_rel(parent)}) and find design/, inputs/ etc. inside it")
        log_hint(f"try: uv run reno {command} {_rel(parent)}")
        return False
    if _is_project(project):
        return True  # a project without status.yaml, e.g. a bare folder holding plan.yaml
    log_error(f"{project} does not look like a project folder")
    log_hint(f"expected at least one of: {', '.join(PROJECT_MARKERS)}")
    log_hint("create one with: uv run reno new <name>   (or point at an existing project folder)")
    return False


def _plan_path(project: Path, option: str | None) -> Path:
    return project / (f"design/plan-option-{option}.yaml" if option else "plan.yaml")


def _available_options(project: Path) -> list[str]:
    return sorted(p.stem.removeprefix("plan-option-")
                  for p in (project / "design").glob("plan-option-*.yaml"))


def _report_missing_plan(project: Path, option: str | None) -> None:
    path = _plan_path(project, option)
    options = _available_options(project)
    if option:
        log_error(f"layout option '{option}' not found: {path} does not exist")
        if options:
            log_hint(f"options in this project: {', '.join(options)}")
            log_hint(f"pass the part after 'plan-option-', e.g. --option {options[0]}")
        else:
            log_hint("this project has no design/plan-option-*.yaml files yet "
                     "(written in the space-plan stage by the architect)")
    else:
        log_error(f"no existing-layout plan: {path} does not exist")
        log_hint("plan.yaml is written in the digitise stage (architect, reno-digitise-plan skill)")
        if options:
            log_hint(f"to use a layout option instead, add --option <id>; available: {', '.join(options)}")


def _load_valid(project: Path, option: str | None, command: str) -> dict | None:
    if not check_project(project, command):
        return None
    path = _plan_path(project, option)
    if not path.exists():
        _report_missing_plan(project, option)
        return None
    plan = plan_mod.load_plan(path)
    errors = plan_mod.validate_plan(plan)
    if errors:
        log_error(f"{path} is invalid:")
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return None
    return plan


def cmd_validate(args: argparse.Namespace) -> int:
    if _load_valid(args.project, args.option, args.command) is None:
        return 1
    log_success(f"{_plan_path(args.project, args.option)} is valid")
    return 0


def cmd_areas(args: argparse.Namespace) -> int:
    plan = _load_valid(args.project, args.option, args.command)
    if plan is None:
        return 1
    unit = plan_mod.area_unit(plan["units"])
    rows = plan_mod.room_metrics(plan)
    print(f"{'level':<10} {'room':<22} {'area (' + unit + ')':>12} {'perimeter (' + plan['units'] + ')':>16}")
    for r in rows:
        print(f"{r.level:<10} {r.name:<22} {r.area:>12.2f} {r.perimeter:>16.2f}")
    print(f"{'':<10} {'TOTAL':<22} {sum(r.area for r in rows):>12.2f}")
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    plan = _load_valid(args.project, args.option, args.command)
    if plan is None:
        return 1
    out = args.out or _plan_path(args.project, args.option).with_suffix(".svg")
    if args.dry_run:
        log_info(f"[DRY-RUN] Would write {out}")
        return 0
    out.write_text(render_svg(plan))
    log_success(f"wrote {out}")
    return 0


def cmd_model(args: argparse.Namespace) -> int:
    plan = _load_valid(args.project, args.option, args.command)
    if plan is None:
        return 1
    if args.level:
        ids = [lvl["id"] for lvl in plan["levels"]]
        if args.level not in ids:
            log_error(f"unknown level '{args.level}'; choose from {', '.join(ids)}")
            return 2
        plan = {**plan, "levels": [lvl for lvl in plan["levels"] if lvl["id"] == args.level]}
    stem = args.out or _plan_path(args.project, args.option).with_suffix("")
    if args.level and not args.out:
        stem = stem.with_name(f"{stem.name}-{args.level}")
    outputs = [stem.with_suffix(".gltf")] if args.format in ("gltf", "all") else []
    if args.format in ("obj", "all"):
        outputs += [stem.with_suffix(".obj"), stem.with_suffix(".mtl")]
    preview = stem.with_name(stem.name + "-3d.svg")
    if args.preview:
        outputs.append(preview)
    if args.dry_run:
        for out in outputs:
            log_info(f"[DRY-RUN] Would write {out}")
        return 0
    mesh = build_mesh(plan)
    if args.format in ("gltf", "all"):
        stem.with_suffix(".gltf").write_text(to_gltf(mesh))
    if args.format in ("obj", "all"):
        obj, mtl = to_obj(mesh, stem.with_suffix(".mtl").name)
        stem.with_suffix(".obj").write_text(obj)
        stem.with_suffix(".mtl").write_text(mtl)
    if args.preview:
        preview.write_text(to_isometric_svg(build_mesh(plan, cutaway=1.2)))
    for out in outputs:
        log_success(f"wrote {out}")
    return 0


def cmd_inputs(args: argparse.Namespace) -> int:
    if not check_project(args.project, "inputs"):
        return 1
    if not (args.project / "inputs").is_dir():
        log_error(f"no inputs folder: {args.project / 'inputs'} does not exist")
        log_hint(f"re-run `uv run reno new {args.project.name}` to add missing template folders, "
                 "then put plans, photos and notes in inputs/")
        return 1
    result = ingest(args.project, dry_run=args.dry_run)
    prefix = "[DRY-RUN] " if args.dry_run else ""
    for e in result.entries:
        if e["status"] == "present":
            extra = f"  → {', '.join(e['derived'])}" if e["derived"] else ""
            log_info(f"{prefix}{e['role']:<15} {e['file']}{extra}")
    for key in result.missing:
        print(f"⚠ missing (listed in manifest, not on disk): {key}", file=sys.stderr)
    for key, hint in result.unsupported:
        print(f"⚠ unsupported: {key} — {hint}", file=sys.stderr)
    for warning in result.warnings:
        print(f"⚠ {warning}", file=sys.stderr)
    markups = [e["file"] for e in result.entries if e["role"] == "plan-markup"
               and str(e.get("legend", "")).startswith("UNCONFIRMED")]
    if markups:
        print(f"⚠ marked-up plans need a confirmed legend before use: {', '.join(markups)}",
              file=sys.stderr)
    if not args.dry_run:
        log_success(f"wrote {args.project / 'inputs' / 'manifest.yaml'}")
    return 0


def cmd_review(args: argparse.Namespace) -> int:
    plan = _load_valid(args.project, args.option, args.command)
    if plan is None:
        return 1
    path = _plan_path(args.project, args.option)
    out = args.project / f"{path.stem}-review.html"
    if args.dry_run:
        log_info(f"[DRY-RUN] Would write {out}")
        return 0
    out.write_text(build_review(args.project, plan, path.name))
    log_success(f"wrote {out} — open it in a browser")
    return 0


def cmd_present(args: argparse.Namespace) -> int:
    if not check_project(args.project, "present"):
        return 1
    data = args.project / "design" / "presentation.yaml"
    if not data.exists():
        log_error(f"no presentation content: {data} does not exist")
        log_hint(f"looked in {data.absolute()}")
        found = sorted(p for p in args.project.rglob("presentation*.yaml") if p != data)
        if found:
            log_hint(f"similar files in the project: {', '.join(_rel(p) for p in found)}")
            log_hint("the command only reads design/presentation.yaml; copy or rename one there")
        log_hint("it is written in the package stage (project-manager, reno-design-package skill); "
                 "format: docs/presentation.md")
        return 1
    out = args.project / "presentation"
    if args.dry_run:
        log_info(f"[DRY-RUN] Would write presentation pages to {out}/")
        return 0
    try:
        written = write_presentation(args.project, data, out)
    except yaml.YAMLError as exc:
        log_error(f"{data} is not valid YAML:")
        print(f"  {exc}", file=sys.stderr)
        return 1
    except FileNotFoundError as exc:
        log_error(f"{data.name} refers to a file that does not exist: {exc.filename}")
        log_hint("plan paths in presentation.yaml (base_plan, options[].plan, phases[].plan) "
                 "are relative to the project folder, e.g. design/plan-option-2.yaml")
        return 1
    except KeyError as exc:
        log_error(f"{data.name} is missing a required field: {exc.args[0]!r}")
        log_hint("check the top level and each options[] / phases[] entry against docs/presentation.md")
        return 1
    for path in written:
        log_info(f"wrote {path}")
    log_success(f"open {out / 'index.html'}")
    return 0


def cmd_new(args: argparse.Namespace) -> int:
    try:
        created = workspace.scaffold(args.name, args.projects_dir, dry_run=args.dry_run)
    except ValueError as exc:
        log_error(str(exc))
        return 2
    prefix = "[DRY-RUN] Would create" if args.dry_run else "created"
    for path in created:
        log_info(f"{prefix} {path}")
    if not created:
        log_info(f"{args.projects_dir / args.name} already complete; nothing to do")
    else:
        log_success(f"project '{args.name}' ready at {args.projects_dir / args.name}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    if not check_project(args.project, "status"):
        return 1
    if not (args.project / "status.yaml").exists():
        log_error(f"no stage tracker: {args.project / 'status.yaml'} does not exist")
        log_hint(f"re-run `uv run reno new {args.project.name}` to add it from the template")
        return 1
    status = workspace.load_status(args.project)
    print(f"Project: {status.get('project')}  —  {status.get('state', 'unknown')}")
    for stage in status.get("stages", []):
        mark = {"done": "[x]", "in-progress": "[-]", "blocked": "[!]"}.get(stage["status"], "[ ]")
        note = f"  ({stage['note']})" if stage.get("note") else ""
        print(f"  {mark} {stage['id']:<16} {stage['owner']:<22} {stage['status']}{note}")
    return 0


def cmd_running_costs(args: argparse.Namespace) -> int:
    prices = energy.load_prices()
    heat = args.heat if args.heat is not None else args.gas_used * energy.boiler_efficiency(prices)
    rates = {"gas": args.gas, "electricity": args.electricity}
    print(f"Heat needed: {heat:,.0f} kWh a year")
    print(f"{'system':<52} {'p/kWh':>7} {'low £':>8} {'typical £':>10} {'high £':>8}")
    for r in energy.running_costs(heat, prices, **rates):
        print(f"{r.name:<52} {r.pence:>7.2f} {r.low:>8,.0f} {r.typical:>10,.0f} {r.high:>8,.0f}")
    print(f"A heat pump matches a typical gas boiler at an efficiency of {energy.breakeven_efficiency(prices, **rates):.2f}")
    print(f"Leaving gas altogether also saves its standing charge: "
          f"£{prices['gas']['standing_pence_per_day'] * 365 / 100:,.0f} a year")
    if None in rates.values():
        log_info(f"Price cap rates for {prices['region']}, {prices['valid_from']} to {prices['valid_to']}: {prices['source']}")
        if args.today < prices["valid_from"]:
            print(f"⚠ these rates start on {prices['valid_from']}", file=sys.stderr)
        elif args.today > prices["valid_to"]:
            print("⚠ these rates have ended; update data/energy-prices.yaml or pass --gas and --electricity",
                  file=sys.stderr)
    log_info("Fuel only: excludes installation, servicing and standing charges. A guide, not a heat-loss survey.")
    return 0


def cmd_sources(args: argparse.Namespace) -> int:
    results = facts.check_facts(facts.load_facts(), args.today, args.within)
    shown = results if args.all else [r for r in results if r.state != "ok"]
    for r in shown:
        print(f"{r.state:<9} {r.detail:<24} {r.fact['fact']}")
        print(f"{'':<9} used in {', '.join(r.fact['used_in'])}")
        print(f"{'':<9} {r.fact['source']}")
    due = sum(r.state != "ok" for r in results)
    if due:
        log_info(f"{due} of {len(results)} dated facts need checking")
    else:
        log_success(f"all {len(results)} dated facts are current")
    return 1 if args.strict and any(r.state in ("expired", "stale") for r in results) else 0


def positive(value: str) -> float:
    number = float(value)
    if not 0 < number < float("inf"):
        raise argparse.ArgumentTypeError("must be more than 0")
    return number


PROJECT_HELP = ("path to the project folder: the one holding status.yaml, plan.yaml and design/, "
                "e.g. projects/example (not its design/ sub-folder). Relative to the current "
                "directory; symlinked projects work")

EPILOG = """\
examples (run from the repo root):
  uv run reno new my-house                          scaffold projects/my-house
  uv run reno inputs projects/my-house              classify inputs, write inputs/manifest.yaml
  uv run reno validate projects/my-house            check plan.yaml
  uv run reno render projects/my-house --option 2   render design/plan-option-2.yaml to SVG
  uv run reno model projects/my-house --preview     3D model + isometric preview
  uv run reno present projects/my-house             build presentation/ from design/presentation.yaml
  uv run reno status projects/my-house              show stage progress
  uv run reno running-costs --gas-used 12000        compare yearly heating costs
  uv run reno sources                               list guide facts that need re-checking

every command except `new`, `running-costs` and `sources` takes the project folder,
never a sub-folder or a file.
run `uv run reno <command> -h` for a command's options. workflow: docs/workflow.md
"""


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="reno", description="Renovation project tooling for a project "
                                "workspace under projects/<name>/.", epilog=EPILOG,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True, metavar="<command>")

    def add(name: str, help_: str, fn, desc: str, project: bool = True) -> argparse.ArgumentParser:
        sp = sub.add_parser(name, help=help_, description=desc,
                            formatter_class=argparse.RawDescriptionHelpFormatter)
        if project:
            sp.add_argument("project", type=Path, help=PROJECT_HELP)
        sp.set_defaults(func=fn)
        return sp

    def plan_cmd(name: str, help_: str, fn, desc: str) -> argparse.ArgumentParser:
        sp = add(name, help_, fn, desc + "\n\nreads <project>/plan.yaml, or "
                 "<project>/design/plan-option-<ID>.yaml with --option <ID>.")
        sp.add_argument("--option", metavar="ID", help="use design/plan-option-<ID>.yaml instead of "
                        "plan.yaml, e.g. --option 2 or --option r3-7a-glass")
        return sp

    plan_cmd("validate", "validate a plan against the schema", cmd_validate,
             "check a plan file against schemas/plan.schema.json and geometry rules.")
    plan_cmd("areas", "print room areas and perimeters", cmd_areas,
             "print each room's area and perimeter; use these numbers rather than calculating by hand.")
    r = plan_cmd("render", "render a plan to SVG", cmd_render,
                 "draw the plan as an SVG next to the plan file (plan.yaml -> plan.svg).")
    r.add_argument("--out", type=Path, help="output file (default: the plan path with .svg)")
    r.add_argument("--dry-run", action="store_true", help="show what would be written")

    m = plan_cmd("model", "extrude a plan into a 3D model (glTF / OBJ)", cmd_model,
                 "extrude walls to storey height and write a 3D model next to the plan file.")
    m.add_argument("--format", choices=["gltf", "obj", "all"], default="gltf", help="default: gltf")
    m.add_argument("--out", type=Path, help="output path stem (extension is added)")
    m.add_argument("--preview", action="store_true", help="also write an isometric <stem>-3d.svg")
    m.add_argument("--level", help="export one level only, by level id (outputs get a -<level> suffix)")
    m.add_argument("--dry-run", action="store_true", help="show what would be written")

    rv = plan_cmd("review", "write an HTML page to check a plan against its source image", cmd_review,
                  "write <project>/<plan>-review.html showing the source image beside the render.")
    rv.add_argument("--dry-run", action="store_true", help="show what would be written")

    pr = add("present", "build the presentation site from design/presentation.yaml", cmd_present,
             "build <project>/presentation/ (overview, option and phase pages) from\n"
             "<project>/design/presentation.yaml. format: docs/presentation.md")
    pr.add_argument("--dry-run", action="store_true", help="show what would be written")

    i = add("inputs", "classify inputs and build agent-readable derivatives", cmd_inputs,
            "classify files in <project>/inputs/, write inputs/manifest.yaml and convert DOCX/SVG\n"
            "into inputs/derived/.")
    i.add_argument("--dry-run", action="store_true", help="show what would be written")

    add("status", "show pipeline stage status", cmd_status, "print the stages in <project>/status.yaml.")

    rc = sub.add_parser("running-costs", help="compare yearly heating costs for gas, heat pump and direct electric")
    need = rc.add_mutually_exclusive_group(required=True)
    need.add_argument("--heat", type=positive, metavar="KWH", help="useful heat needed a year, from an EPC or heat-loss survey")
    need.add_argument("--gas-used", type=positive, metavar="KWH", help="gas used a year, from your bills")
    rc.add_argument("--gas", type=positive, metavar="PENCE", help="your gas rate per kWh (default: price cap)")
    rc.add_argument("--electricity", type=positive, metavar="PENCE", help="your electricity rate per kWh (default: price cap)")
    rc.add_argument("--today", type=date.fromisoformat, default=date.today(), help=argparse.SUPPRESS)
    rc.set_defaults(func=cmd_running_costs)

    so = sub.add_parser("sources", help="list guide facts that have expired, end soon or need re-checking")
    so.add_argument("--within", type=int, default=90, metavar="DAYS", help="warn this many days before a fact ends (default 90)")
    so.add_argument("--all", action="store_true", help="also list facts that are current")
    so.add_argument("--strict", action="store_true", help="exit 1 if anything has expired or is stale")
    so.add_argument("--today", type=date.fromisoformat, default=date.today(), help="check as of this date (YYYY-MM-DD)")
    so.set_defaults(func=cmd_sources)

    n = add("new", "scaffold a project workspace (idempotent)", cmd_new,
            "create projects/<name>/ from templates/project/. safe to re-run: existing files are kept\n"
            "and only missing ones are added.", project=False)
    n.add_argument("name", help="kebab-case project name, e.g. my-house")
    n.add_argument("--projects-dir", type=Path, default=PROJECTS_DIR,
                   help="where to create it (default: the repo's projects/)")
    n.add_argument("--dry-run", action="store_true", help="show what would be created")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
