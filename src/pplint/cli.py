"""Command-line interface."""

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from . import __version__
from .config import CONFIG_NAME, ConfigError, load_config
from .engine import run, should_fail
from .model import DEFERRED, OFF_BY_DEFAULT, RULES, SEVERITIES

EXIT_OK, EXIT_FINDINGS, EXIT_USAGE = 0, 1, 2


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="pplint",
        description="Offline ALM checks for unpacked Power Platform solution folders. "
        "Independent project; not affiliated with or endorsed by Microsoft.",
    )
    p.add_argument("--version", action="version", version=f"pplint {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    c = sub.add_parser("check", help="check an unpacked solution folder")
    c.add_argument("folder", help="root of the unpacked solution folder")
    c.add_argument("--settings", action="append", default=[], metavar="FILE", help="deployment settings JSON to check (repeatable)")
    c.add_argument("--ci", action="store_true", help="treat empty deployment settings values as errors")
    c.add_argument("--format", choices=("text", "json"), default="text")
    c.add_argument("--config", metavar="FILE", help=f"config file (default: {CONFIG_NAME} in the folder, if present)")
    c.add_argument("--fail-on", choices=SEVERITIES, help="lowest severity that fails the run (default: error)")

    sub.add_parser("rules", help="list rules")
    return p


def _usage_error(msg: str) -> int:
    print(f"pplint: error: {msg}", file=sys.stderr)
    return EXIT_USAGE


def _list_rules() -> int:
    for rid, (sev, title) in sorted(RULES.items()):
        tag = " (off by default)" if rid in OFF_BY_DEFAULT else ""
        print(f"{rid}  {sev:<7}  {title}{tag}")
    for rid, title in sorted(DEFERRED.items()):
        print(f"{rid}  deferred  {title}")
    return EXIT_OK


def _check(args: argparse.Namespace) -> int:
    root = Path(args.folder)
    if not root.is_dir():
        return _usage_error(f"not a folder: {args.folder}")
    root = root.resolve()

    settings: List[Path] = []
    for s in args.settings:
        sp = Path(s)
        if not sp.is_file():
            return _usage_error(f"settings file not found: {s}")
        settings.append(sp.resolve())

    cfg_path: Optional[Path] = None
    if args.config:
        cfg_path = Path(args.config)
        if not cfg_path.is_file():
            return _usage_error(f"config file not found: {args.config}")
    elif (root / CONFIG_NAME).is_file():
        cfg_path = root / CONFIG_NAME
    try:
        cfg = load_config(cfg_path)
    except ConfigError as exc:
        return _usage_error(str(exc))

    fail_on = args.fail_on or cfg.fail_on
    result = run(root, settings, args.ci, cfg)
    failed = should_fail(result.findings, fail_on)

    counts = {s: sum(1 for f in result.findings if f.severity == s) for s in SEVERITIES}
    if args.format == "json":
        print(
            json.dumps(
                {
                    "tool": "pplint",
                    "version": __version__,
                    "layout": result.layout,
                    "summary": {**counts, "failed": failed},
                    "findings": [f.to_dict() for f in result.findings],
                    "notes": result.notes,
                },
                indent=2,
            )
        )
    else:
        for f in result.findings:
            where = f"{f.path}: " if f.path else ""
            print(f"{where}{f.severity.upper()} {f.rule} {f.message}")
        for n in result.notes:
            print(f"note: {n}", file=sys.stderr)
        print(
            f"\nlayout: {result.layout} | {counts['error']} error(s), {counts['warning']} warning(s), {counts['info']} info"
        )
    return EXIT_FINDINGS if failed else EXIT_OK


def main(argv: Optional[List[str]] = None) -> int:
    try:
        args = _parser().parse_args(argv)
    except SystemExit as exc:  # argparse exits with 2 on bad usage, 0 on --help/--version
        return int(exc.code) if isinstance(exc.code, int) else EXIT_USAGE
    if args.command == "rules":
        return _list_rules()
    return _check(args)


if __name__ == "__main__":
    sys.exit(main())
