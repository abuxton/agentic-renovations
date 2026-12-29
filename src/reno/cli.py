"""`reno` command-line interface."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

import yaml

from reno import costs as costs_mod
from reno import bathroom, costs_report, energy, external, facts, floorcery, kitchen, kitchenbuilder, walls
from reno import plan as plan_mod
from reno.ingest import ingest
from reno import projects, workspace
from reno.paths import PROJECTS_DIR, RUN, SHARED_STANDARDS_DIR
from reno.model3d import build_mesh, to_gltf, to_isometric_svg, to_obj
from reno.render import render_svg
from reno.review import build_review
from reno.present import write_pages, write_presentation


def log_info(msg: str) -> None:
    print(f"ℹ {msg}")


def log_success(msg: str) -> None:
    print(f"✓ {msg}")


def log_error(msg: str) -> None:
    print(f"✗ {msg}", file=sys.stderr)


def log_hint(msg: str) -> None:
    print(f"  → {msg}", file=sys.stderr)


PROJECT_MARKERS = projects.PROJECT_MARKERS
_is_project = projects.is_project


def _enclosing_project(path: Path) -> Path | None:
    """The nearest parent of `path` that holds a status.yaml, if any (keeps symlinked paths)."""
    # abspath collapses `..` without following symlinks, so ../other is not seen as inside the cwd.
    for parent in Path(os.path.abspath(path)).parents:
        if (parent / "status.yaml").is_file():
            return parent
    return None


def resolve_project(arg: Path, folder: Path) -> Path:
    """`folder/arg` when `arg` is a bare project name found there, otherwise `arg` as given."""
    if len(arg.parts) == 1 and arg.name not in (".", "..") and (folder / arg).is_dir():
        return folder / arg
    return arg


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
            log_hint(f"did you mean: {RUN} {command} {_rel(guess)}")
        else:
            log_hint(f"pass a project name or folder, e.g. {RUN} {command} example")
            log_hint(f"see the projects with: {RUN} list")
            log_hint(f"create a new one with: {RUN} new <name>")
        return False
    if not project.is_dir():
        log_error(f"{project} is a file; `reno {command}` needs the project folder")
        parent = _enclosing_project(project)
        if parent:
            log_hint(f"try: {RUN} {command} {_rel(parent)}")
        return False
    if (project / "status.yaml").is_file():
        return True
    parent = _enclosing_project(project)
    if parent:
        log_error(f"{project} is a folder inside a project, not the project folder itself")
        log_hint(f"commands take the project root ({_rel(parent)}) and find design/, inputs/ etc. inside it")
        log_hint(f"try: {RUN} {command} {_rel(parent)}")
        return False
    if _is_project(project):
        return True  # a project without status.yaml, e.g. a bare folder holding plan.yaml
    log_error(f"{project} does not look like a project folder")
    log_hint(f"expected at least one of: {', '.join(PROJECT_MARKERS)}")
    log_hint(f"create one with: {RUN} new <name>   (or point at an existing project folder)")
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
        log_hint(f"re-run `{RUN} new {args.project.name}` to add missing template folders, "
                 "then put plans, photos and notes in inputs/")
        return 1
    result = ingest(args.project, dry_run=args.dry_run, shared=SHARED_STANDARDS_DIR)
    prefix = "[DRY-RUN] " if args.dry_run else ""
    for e in result.entries:
        if e["status"] == "present":
            extra = f"  → {', '.join(e['derived'])}" if e["derived"] else ""
            log_info(f"{prefix}{e['role']:<17} {e['file']}{extra}")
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
    except costs_mod.CostError as exc:
        log_error(f"can't use {costs_mod.COSTS_FILE}: {exc}")
        log_hint("format: docs/costs.md")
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
        log_hint(f"re-run `{RUN} new {args.project.name}` to add it from the template")
        return 1
    status = workspace.load_status(args.project)
    print(f"Project: {status.get('project')}  —  {status.get('state', 'unknown')}")
    for stage in status.get("stages", []):
        mark = {"done": "[x]", "in-progress": "[-]", "blocked": "[!]"}.get(stage["status"], "[ ]")
        note = f"  ({stage['note']})" if stage.get("note") else ""
        print(f"  {mark} {stage['id']:<16} {stage['owner']:<22} {stage['status']}{note}")
    return 0


def _projects_folder(folder: Path) -> list[dict] | None:
    if not folder.is_dir():
        log_error(f"projects folder not found: {folder}")
        log_hint(f"looked in {folder.absolute()}")
        log_hint("pass the folder that holds your projects with --path DIR")
        return None
    return projects.discover(folder)


def cmd_list(args: argparse.Namespace) -> int:
    found = _projects_folder(args.path)
    if found is None:
        return 1
    if not found:
        log_info(f"no projects in {_rel(args.path)}; create one with: {RUN} new <name>")
        return 0
    width = max(len(p["name"]) for p in found)
    for p in found:
        state = p.get("error") or projects.summarise(p["status"])["state"]
        print(f"{p['name']:<{width}}  {state}")
    return 0


def cmd_summary(args: argparse.Namespace) -> int:
    found = _projects_folder(args.path)
    if found is None:
        return 1
    if not found:
        log_info(f"no projects in {_rel(args.path)}")
        return 0
    rows = [("PROJECT", "STATE", "DONE", "IN PROGRESS", "BLOCKED", "NEXT")]
    for p in found:
        if "error" in p:
            rows.append((p["name"], p["error"], "", "", "", ""))
            continue
        s = projects.summarise(p["status"])
        rows.append((p["name"], s["state"], f"{s['done']}/{s['total']}",
                     ", ".join(s["in_progress"]) or "-", ", ".join(s["blocked"]) or "-", s["next"]))
    widths = [max(len(r[i]) for r in rows if r[2] or i == 0) for i in range(len(rows[0]))]
    for r in rows:
        print("  ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip())
    return 0


def _find_project(name: str, folder: Path) -> Path | None:
    candidate = resolve_project(Path(name), folder)
    if candidate.is_dir() and _is_project(candidate):
        return candidate
    log_error(f"no project '{name}' in {_rel(folder)}" + ("" if folder.is_dir() else " (folder not found)"))
    if folder.is_dir():
        names = [p["name"] for p in projects.discover(folder) if "error" not in p]
        if names:
            log_hint(f"projects there: {', '.join(names)}")
    log_hint(f"see them all with: {RUN} list --path {_rel(folder)}")
    log_hint("pass --path DIR, or set RENO_PROJECTS, to look in another folder")
    return None


def cmd_show(args: argparse.Namespace) -> int:
    project = _find_project(args.name, args.path)
    if project is None:
        return 1
    status = projects.load_status(project)
    summary = projects.summarise(status)
    where = _rel(project)
    if project.is_symlink():
        where += f" -> {os.readlink(project)}"
    print(f"Project: {(status or {}).get('project') or project.name}")
    print(f"Path:    {where}")
    print(f"State:   {summary['state']}   ({summary['done']}/{summary['total']} stages done, next: {summary['next']})")
    for stage in (status or {}).get("stages") or []:
        mark = projects.MARKS.get(stage.get("status"), "[ ]")
        note = f"  ({stage['note']})" if stage.get("note") else ""
        print(f"  {mark} {stage['id']:<16} {stage.get('owner', ''):<22} {stage.get('status', '')}{note}")
        for path, present in projects.outputs(project, stage):
            print(f"        {'✓' if present else '·'} {path}{'' if present else '  (missing)'}")
    options = projects.layout_options(project)
    print(f"Plan:    {'plan.yaml' if (project / 'plan.yaml').is_file() else 'no plan.yaml yet'}")
    print(f"Options: {', '.join(options) if options else 'none yet'}")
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


def cmd_kitchen(args: argparse.Namespace) -> int:
    if not check_project(args.project, args.command):
        return 1
    path = args.project / (args.layout or kitchen.LAYOUT_FILE)
    if not path.is_file():
        log_error(f"no kitchen layout: {path} does not exist")
        log_hint("list the units on each wall in it; format: docs/kitchens.md")
        log_hint(f"for a worked example: {RUN} kitchen projects/example")
        return 1
    try:
        layout = kitchen.load_layout(path)
        print(kitchen.schedule(layout) + "\n")
        problems = kitchen.check(layout.runs)
        for problem in problems:
            print(f"⚠ {problem}", file=sys.stderr)
        if not problems:
            log_success("the units fit the walls, clear the doors and windows, and leave room to work")
        if not args.draw:
            return 0
        out = args.out or path.with_name(f"{path.stem}-3d.html")
        tool = kitchenbuilder.TOOL
        download = not args.kitchenbuilder and not tool.downloaded
        if args.dry_run:
            if download:
                log_info(f"[DRY-RUN] Would download {tool.repo} to {tool.folder}")
            log_info(f"[DRY-RUN] Would write {out}")
            return 0
        if download:
            log_info(f"downloading {tool.name} from {tool.repo} (first time only)")
        kitchenbuilder.write_page(layout, args.kitchenbuilder or external.fetch(tool), out)
    except (walls.LayoutError, external.ExternalToolError, OSError) as exc:
        log_error(str(exc))
        return 1
    log_success(f"open {out} (needs the internet to show the drawing)")
    log_info("For your own use: KitchenBuilder has no licence, and the page contains its code. Don't publish it.")
    return 0


def cmd_bathroom(args: argparse.Namespace) -> int:
    if not check_project(args.project, args.command):
        return 1
    path = args.project / (args.layout or bathroom.LAYOUT_FILE)
    if not path.is_file():
        log_error(f"no bathroom layout: {path} does not exist")
        log_hint("list the fittings on each wall in it; format: docs/bathrooms.md")
        log_hint(f"for a worked example: {RUN} bathroom projects/example")
        return 1
    try:
        layout = bathroom.load_layout(path)
        problems = bathroom.check(layout)
        for problem in problems:
            print(f"⚠ {problem}", file=sys.stderr)
        if not problems:
            log_success(f"{layout.title}: the fittings fit the walls and clear the doors and windows")
        if not (args.save or args.draw):
            return 0
        out = args.out or path.with_name(f"{path.stem}-floorcery.json")
        tool, app = floorcery.TOOL, floorcery.app_folder()
        if args.dry_run:
            log_info(f"[DRY-RUN] Would write {out}")
            if args.draw and not app.is_dir():
                log_info(f"[DRY-RUN] Would download {tool.repo} and its npm packages to {app.parent}")
            if args.draw:
                log_info(f"[DRY-RUN] Would start {tool.name} at http://localhost:{floorcery.PORT}")
            return 0
        if args.draw:
            floorcery.check_node()
        out.write_text(json.dumps(bathroom.to_floorcery(layout), indent=1) + "\n", encoding="utf-8")
        log_success(f"wrote {out}")
        if not args.draw:
            return 0
        if not app.is_dir():
            log_info(f"downloading {tool.name} from {tool.repo}, with its npm packages (first time only)")
        app = floorcery.install()
    except (walls.LayoutError, external.ExternalToolError, OSError) as exc:
        log_error(str(exc))
        return 1
    log_info(f"open http://localhost:{floorcery.PORT}, choose File > Import plan, and pick {out.resolve()}")
    log_info("then press T for 3D and click the room's name to zoom in. Press Ctrl+C here to stop")
    return floorcery.serve(app)


def _load_costs(project: Path, command: str) -> costs_mod.Costs | None:
    if not check_project(project, command):
        return None
    path = project / costs_mod.COSTS_FILE
    if not path.is_file():
        log_error(f"no cost lines: {path} does not exist")
        log_hint("it is written in the estimate stage (renovation-specialist, reno-cost-estimate skill); "
                 "format: docs/costs.md")
        log_hint(f"for a worked example: {RUN} costs projects/example")
        return None
    try:
        costs = costs_mod.load_costs(project)
    except costs_mod.CostError as exc:
        log_error(f"can't price {project}: {exc}")
        log_hint("format: docs/costs.md")
        return None
    for name in costs.unused_overrides:
        print(f"⚠ override for '{name}' matches no line in {costs_mod.COSTS_FILE}, so it is not used", file=sys.stderr)
    if costs.unpriced_units:
        print(f"⚠ in the kitchen layout but not priced: {', '.join(costs.unpriced_units)}", file=sys.stderr)
    return costs


def cmd_costs(args: argparse.Namespace) -> int:
    costs = _load_costs(args.project, args.command)
    if costs is None:
        return 1
    try:
        if args.line:
            costs.line(args.line)
        chosen = [costs.option(args.option)] if args.option else costs.options
    except costs_mod.CostError as exc:
        log_error(str(exc))
        if args.line:
            log_hint(f"lines: {', '.join(ln.id for ln in costs.lines)}")
        return 2
    if args.html:
        out = args.project / "presentation"
        if args.dry_run:
            log_info(f"[DRY-RUN] Would write cost pages to {out}/")
            return 0
        pages = costs_report.build_cost_pages(costs, args.today, has_overview=(out / "index.html").is_file())
        for path in write_pages(pages, out):
            log_info(f"wrote {path}")
        log_success(f"open {out / 'costs.html'}")
        return 0
    if args.line:
        print(costs_report.breakdown_text(costs, chosen[0].id, only=args.line))
        return 0
    print("\n\n".join(costs_report.breakdown_text(costs, o.id, brief=args.brief) for o in chosen))
    print()
    if args.brief and costs.overridden:
        log_info("* your own price")
    stale = costs_mod.stale_sources(costs, args.today)
    if stale:
        print(f"⚠ {len(stale)} sources were last checked over a year ago: "
              f"{', '.join(dict.fromkeys(ln.id for ln, _ in stale))}", file=sys.stderr)
    log_info("Indicative, for planning only. Not a quote. Line amounts exclude VAT.")
    return 0


def _print_effect(before: costs_mod.Costs, after: costs_mod.Costs, line_id: str) -> None:
    old, new = before.line(line_id), after.line(line_id)
    print(f"{'':<40}{'low':>11}{'medium':>11}{'high':>11}")
    rows = [("this line before, excluding VAT", {k: old.amount(k) for k in costs_mod.LEVELS}),
            ("this line now, excluding VAT", {k: new.amount(k) for k in costs_mod.LEVELS})]
    for o in after.options:
        if new.options is None or o.id in new.options:
            was, now = (costs_mod.totals(c, o.id)["total"] for c in (before, after))
            rows += [(f"total [{o.id}]", now), ("  change", {k: now[k] - was[k] for k in costs_mod.LEVELS})]
    for label, amounts in rows:
        print(f"{label:<40}" + "".join(f"{costs_report.pounds(amounts[k]):>11}" for k in costs_mod.LEVELS))


def cmd_override(args: argparse.Namespace) -> int:
    costs = _load_costs(args.project, args.command)
    if costs is None:
        return 1
    try:
        line = costs.line(args.line)
    except costs_mod.CostError as exc:
        log_error(str(exc))
        log_hint(f"lines: {', '.join(ln.id for ln in costs.lines)}")
        return 2
    saved = costs_mod.read_overrides(args.project)
    if args.remove:
        if args.line not in saved:
            log_info(f"'{args.line}' has no override; nothing to do")
            return 0
        entry = None
    else:
        problem = None
        if not args.vendor or not args.vat or (args.price is None) == (args.total is None):
            problem = "an override needs --vendor, --vat and either --price or --total"
        elif args.total is not None and line.qty == 0:
            problem = f"'{args.line}' has a quantity of 0, so use --price"
        elif args.line in saved and not args.replace:
            problem = f"'{args.line}' already uses {saved[args.line].get('vendor')}; add --replace to change it"
        if problem:
            log_error(problem)
            return 2
        per = 1 if args.total is None else line.qty
        price = args.price if args.total is None else args.total

        def unit_price(value: float) -> float:
            return round(value / per, 4)

        entry = {"vendor": args.vendor, "vat": args.vat, "price": unit_price(price)}
        if args.low is not None or args.high is not None:
            entry["price"] = {"low": unit_price(price if args.low is None else args.low), "medium": unit_price(price),
                              "high": unit_price(price if args.high is None else args.high)}
        if args.extra:
            entry["extra"] = unit_price(args.extra)
        entry |= {k: v for k, v in (("extra_note", args.extra_note), ("url", args.url), ("note", args.note)) if v}
        entry["found"] = args.today
    changed = {k: v for k, v in saved.items() if k != args.line} | ({args.line: entry} if entry else {})
    try:
        after = costs_mod.load_costs(args.project, overrides=changed)
    except costs_mod.CostError as exc:
        log_error(str(exc))
        return 2
    _print_effect(costs, after, args.line)
    if entry and line.covers and not args.extra:
        print(f"⚠ this line covers {line.covers}. If your price leaves any of that out, add it with --extra",
              file=sys.stderr)
    path = args.project / costs_mod.OVERRIDES_FILE
    if args.dry_run:
        log_info(f"[DRY-RUN] Would write {path}")
        return 0
    costs_mod.write_overrides(args.project, changed)
    log_success(f"{'removed the override from' if args.remove else 'saved to'} {path}")
    log_hint(f"to update the pages: {RUN} costs {_rel(args.project)} --html, or reno present")
    return 0


def positive(value: str) -> float:
    number = float(value)
    if not 0 < number < float("inf"):
        raise argparse.ArgumentTypeError("must be more than 0")
    return number


PROJECT_HELP = ("project name in --path, e.g. example, or a path to the project folder: the one holding "
                "status.yaml, plan.yaml and design/, e.g. projects/example (not its design/ "
                "sub-folder). A path is relative to the current "
                "directory; symlinked projects work")

EPILOG = """\
examples (a project is named by its folder in projects/, or given as a path):
  uv run reno areas example                      room areas and perimeters
  uv run reno bathroom example --draw            check a bathroom layout and open it in 3D
  uv run reno costs example                      every cost line with its sources
  uv run reno inputs my-house                    classify inputs, write inputs/manifest.yaml
  uv run reno kitchen example --draw             check a kitchen layout and draw it in 3D
  uv run reno list                               the projects in projects/
  uv run reno model my-house --preview           3D model + isometric preview
  uv run reno new my-house                       scaffold projects/my-house
  uv run reno override my-house floor-tile --vendor "My Tiles" --price 62 --vat inclusive
                                                 use a price you found instead
  uv run reno present my-house                   build presentation/ from design/presentation.yaml
  uv run reno render my-house --option 2         render design/plan-option-2.yaml to SVG
  uv run reno review my-house                    check the plan against its source image
  uv run reno running-costs --gas-used 12000     compare yearly heating costs
  uv run reno show my-house                      one project's stages, outputs and options
  uv run reno sources                            list guide facts that need re-checking
  uv run reno status my-house                    show stage progress
  uv run reno summary                            progress of every project in projects/
  uv run reno validate my-house                  check plan.yaml
  uv run reno validate projects/my-house         a path works too (relative to the current directory)
  uv run reno validate my-house --path ~/houses  look for projects in another folder

a project is the project folder itself, never a sub-folder or a file. every command
except `running-costs` and `sources` takes --path DIR, the folder holding the projects.
run `uv run reno <command> -h` for a command's options. workflow: docs/workflow.md
"""


PATH_HELP = ("folder that holds the projects (default: $RENO_PROJECTS if set, otherwise the repo's "
             "projects/, or ./projects for the compiled reno)")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="reno", description="Renovation project tooling for a project "
                                "workspace under projects/<name>/.", epilog=EPILOG.replace("uv run reno", RUN),
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True, metavar="<command>")

    def add(name: str, help_: str, fn, desc: str, project: bool = True) -> argparse.ArgumentParser:
        sp = sub.add_parser(name, help=help_, description=desc,
                            formatter_class=argparse.RawDescriptionHelpFormatter)
        if project:
            sp.add_argument("project", type=Path, help=PROJECT_HELP)
        if project or name in ("list", "show", "summary"):
            sp.add_argument("--path", type=Path, default=PROJECTS_DIR, metavar="DIR", help=PATH_HELP)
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

    li = add("list", "list the projects in a folder", cmd_list,
             "list each project in --path with its state.", project=False)
    sh = add("show", "show one project: stages, outputs and layout options", cmd_show,
             "show a project's stages, whether each stage's outputs exist, and its layout options.\n"
             "NAME is a project in --path, or a path to a project folder.", project=False)
    sh.add_argument("name", metavar="NAME", help="project name, e.g. example")
    su = add("summary", "one line of stage progress per project", cmd_summary,
             "show each project's state, stages done, in progress and blocked, and the next stage.",
             project=False)

    co = add("costs", "break costs down line by line, with sources for low, medium and high", cmd_costs,
             "price <project>/estimate/costs.yaml, with any overrides, and show where every figure comes from.\n"
             "format: docs/costs.md")
    co.add_argument("--option", metavar="ID", help="show one cost option only (default: all)")
    co.add_argument("--line", metavar="ID", help="show one line only")
    co.add_argument("--brief", action="store_true", help="one row per line, without sources")
    co.add_argument("--html", action="store_true", help="write <project>/presentation/costs.html and a page per option")
    co.add_argument("--dry-run", action="store_true", help="with --html, show what would be written")
    co.add_argument("--today", type=date.fromisoformat, default=date.today(), help=argparse.SUPPRESS)

    ki = add("kitchen", "check a kitchen layout, count its units and optionally draw it in 3D", cmd_kitchen,
             "check <project>/design/kitchen.yaml against the plan and count the units, worktop and plinth.\n"
             "--draw downloads KitchenBuilder from its own repository the first time. format: docs/kitchens.md")
    ki.add_argument("--layout", type=Path, help="another layout, relative to the project (default: design/kitchen.yaml)")
    ki.add_argument("--draw", action="store_true", help="also write a 3D page next to the layout")
    ki.add_argument("--out", type=Path, help="with --draw, where to write the page")
    ki.add_argument("--kitchenbuilder", type=Path, metavar="FOLDER", help="with --draw, use your own copy of "
                    "KitchenBuilder instead of downloading the version we checked")
    ki.add_argument("--dry-run", action="store_true", help="with --draw, show what would be downloaded and written")

    ba = add("bathroom", "check a bathroom layout and optionally open it in a 3D planner", cmd_bathroom,
             "check <project>/design/bathroom.yaml against the plan.\n"
             "--draw downloads Floorcery from its own repository the first time. format: docs/bathrooms.md")
    ba.add_argument("--layout", type=Path, help="another layout, relative to the project (default: design/bathroom.yaml)")
    ba.add_argument("--save", action="store_true", help="write a Floorcery project file next to the layout, without starting it")
    ba.add_argument("--draw", action="store_true", help="write the file and start Floorcery to open it in")
    ba.add_argument("--out", type=Path, help="with --save or --draw, where to write the file")
    ba.add_argument("--dry-run", action="store_true", help="show what would be written, downloaded and started")

    ov = add("override", "replace a sourced price with one from a vendor you found", cmd_override,
             "record your own price for a cost line in <project>/estimate/overrides.yaml and show what it changes.\n"
             "the sourced figures are kept, and --remove goes back to them.")
    ov.add_argument("line", help="line id, shown in brackets by `reno costs`")
    ov.add_argument("--vendor", help="who quoted the price")
    ov.add_argument("--price", type=positive, metavar="GBP", help="price per unit of the line (m2, job and so on)")
    ov.add_argument("--total", type=positive, metavar="GBP", help="price for the whole line instead")
    ov.add_argument("--low", type=positive, metavar="GBP", help="lowest price, if it could vary (same basis as the price)")
    ov.add_argument("--high", type=positive, metavar="GBP", help="highest price, if it could vary")
    ov.add_argument("--vat", choices=["inclusive", "exclusive", "none"],
                    help="does the price include VAT? (none: the vendor doesn't charge it)")
    ov.add_argument("--extra", type=positive, metavar="GBP", help="add what the price leaves out, such as fitting "
                    "(same basis as the price)")
    ov.add_argument("--extra-note", metavar="TEXT", help="what the extra is for")
    ov.add_argument("--url", help="link to the product or quote")
    ov.add_argument("--note", help="anything else to remember")
    ov.add_argument("--replace", action="store_true", help="change an override that is already there")
    ov.add_argument("--remove", action="store_true", help="go back to the sourced figures")
    ov.add_argument("--dry-run", action="store_true", help="show the effect without saving it")
    ov.add_argument("--today", type=date.fromisoformat, default=date.today(), help=argparse.SUPPRESS)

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
    n.add_argument("--path", "--projects-dir", dest="projects_dir", type=Path, default=PROJECTS_DIR,
                   metavar="DIR", help=PATH_HELP)
    n.add_argument("--dry-run", action="store_true", help="show what would be created")
    # List the commands alphabetically in --help, whatever order they are added in above.
    sub._choices_actions.sort(key=lambda a: a.dest)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if getattr(args, "project", None) is not None:
        bare = len(args.project.parts) == 1 and args.project.name not in (".", "..")
        args.project = resolve_project(args.project, args.path)
        if bare and not args.project.exists() and _find_project(str(args.project), args.path) is None:
            return 1
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
