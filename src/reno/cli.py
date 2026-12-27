"""`reno` command-line interface."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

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


def _plan_path(project: Path, option: str | None) -> Path:
    return project / (f"design/plan-option-{option}.yaml" if option else "plan.yaml")


def _load_valid(project: Path, option: str | None) -> dict | None:
    path = _plan_path(project, option)
    if not path.exists():
        log_error(f"{path} not found")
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
    if _load_valid(args.project, args.option) is None:
        return 1
    log_success(f"{_plan_path(args.project, args.option)} is valid")
    return 0


def cmd_areas(args: argparse.Namespace) -> int:
    plan = _load_valid(args.project, args.option)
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
    plan = _load_valid(args.project, args.option)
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
    plan = _load_valid(args.project, args.option)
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
    if not (args.project / "inputs").is_dir():
        log_error(f"{args.project / 'inputs'} not found; run `reno new` first")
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
    plan = _load_valid(args.project, args.option)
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
    data = args.project / "design" / "presentation.yaml"
    if not data.exists():
        log_error(f"{data} not found; see docs/presentation.md for its format")
        return 1
    out = args.project / "presentation"
    if args.dry_run:
        log_info(f"[DRY-RUN] Would write presentation pages to {out}/")
        return 0
    for path in write_presentation(args.project, data, out):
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


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="reno", description="Renovation project tooling")
    sub = p.add_subparsers(dest="command", required=True)

    def project_cmd(name: str, help_: str, fn) -> argparse.ArgumentParser:
        sp = sub.add_parser(name, help=help_)
        sp.add_argument("project", type=Path, help="project directory, e.g. projects/example")
        sp.add_argument("--option", help="use design/plan-option-<N>.yaml instead of plan.yaml")
        sp.set_defaults(func=fn)
        return sp

    project_cmd("validate", "validate plan.yaml against the schema", cmd_validate)
    project_cmd("areas", "print room areas and perimeters", cmd_areas)
    r = project_cmd("render", "render plan.yaml to SVG", cmd_render)
    r.add_argument("--out", type=Path)
    r.add_argument("--dry-run", action="store_true")

    m = project_cmd("model", "extrude plan.yaml into a 3D model (glTF / OBJ)", cmd_model)
    m.add_argument("--format", choices=["gltf", "obj", "all"], default="gltf")
    m.add_argument("--out", type=Path, help="output path stem (extension is added)")
    m.add_argument("--preview", action="store_true", help="also write an isometric <stem>-3d.svg")
    m.add_argument("--level", help="export one level only (outputs get a -<level> suffix)")
    m.add_argument("--dry-run", action="store_true")

    rv = project_cmd("review", "write an HTML page to check the plan against its source", cmd_review)
    rv.add_argument("--dry-run", action="store_true")

    pr = sub.add_parser("present", help="build presentation pages (overview, options, phases) from design/presentation.yaml")
    pr.add_argument("project", type=Path)
    pr.add_argument("--dry-run", action="store_true")
    pr.set_defaults(func=cmd_present)

    i = sub.add_parser("inputs", help="classify inputs and build agent-readable derivatives")
    i.add_argument("project", type=Path)
    i.add_argument("--dry-run", action="store_true")
    i.set_defaults(func=cmd_inputs)

    s = sub.add_parser("status", help="show pipeline stage status")
    s.add_argument("project", type=Path)
    s.set_defaults(func=cmd_status)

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

    n = sub.add_parser("new", help="scaffold a project workspace (idempotent)")
    n.add_argument("name")
    n.add_argument("--projects-dir", type=Path, default=PROJECTS_DIR)
    n.add_argument("--dry-run", action="store_true")
    n.set_defaults(func=cmd_new)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
