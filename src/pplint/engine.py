"""Runs the rules and applies configuration."""

from dataclasses import dataclass
from pathlib import Path
from typing import List, Sequence

from . import loader, rules
from .config import Config
from .model import Context, Finding, severity_rank


@dataclass
class Result:
    layout: str
    findings: List[Finding]
    notes: List[str]


def run(root: Path, settings: Sequence[Path], ci: bool, cfg: Config) -> Result:
    ctx = Context(root=root, layout=loader.detect_layout(root), settings_files=list(settings))

    found: List[Finding] = []
    found += rules.check_layout(ctx)
    found += rules.check_manifests(ctx)
    found += rules.check_publishers(ctx)
    found += rules.check_component_paths(ctx)
    found += rules.check_xml_manifest(ctx)
    found += rules.check_env_vars(ctx, include_current_values_rule=cfg.is_enabled("PPL012"))
    found += rules.check_settings(ctx, severity="error" if ci else "warning")

    final: List[Finding] = []
    for f in found:
        if not cfg.is_enabled(f.rule):
            continue
        level = cfg.severity.get(f.rule, f.severity)
        final.append(Finding(f.rule, level, f.message, f.path))

    final = sorted(set(final), key=lambda f: (f.path, f.rule, f.message))
    return Result(layout=ctx.layout, findings=final, notes=ctx.notes)


def should_fail(findings: Sequence[Finding], fail_on: str) -> bool:
    threshold = severity_rank(fail_on)
    return any(severity_rank(f.severity) >= threshold for f in findings)
