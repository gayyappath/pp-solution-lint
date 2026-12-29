"""Rule implementations. Each returns a list of Finding."""

import re
from pathlib import Path, PurePosixPath
from typing import Dict, List

from . import loader
from .model import Context, Finding

MAX_VALUE_LEN = 2000  # environment variable current/default values
MAX_NAME_LEN = 100  # environment variable schema and display names
RESERVED_NAMES = ("$authentication", "$connection")


def _f(rule: str, severity: str, message: str, path: str = "") -> Finding:
    return Finding(rule, severity, message, path)


# ---- layout ---------------------------------------------------------------


def check_layout(ctx: Context) -> List[Finding]:
    root = ctx.root
    out: List[Finding] = []
    stray = [n for n in loader.YAML_MANIFESTS if (root / n).is_file()]
    if ctx.layout != "yaml" and stray:
        out.append(
            _f(
                "PPL001",
                "error",
                "YAML manifest files found at the folder root ("
                + ", ".join(stray)
                + "). They must sit under solutions/<SolutionUniqueName>/ or the pack tools "
                "fall back to the XML layout and report a misleading missing Customizations.xml error.",
                stray[0],
            )
        )
    elif ctx.layout == "none":
        out.append(
            _f(
                "PPL000",
                "error",
                "No solution layout found. Expected solutions/<name>/solution.yml (YAML format) "
                "or Other/Solution.xml and Other/Customizations.xml (XML format).",
            )
        )
    return out


def check_manifests(ctx: Context) -> List[Finding]:
    root = ctx.root
    out: List[Finding] = []
    if ctx.layout == "yaml":
        for sol_dir in sorted(p for p in (root / "solutions").iterdir() if p.is_dir() and not p.is_symlink()):
            if not any(sol_dir.glob("*solution.yml")):
                continue  # not a solution folder
            for name in loader.YAML_MANIFESTS:
                if not (sol_dir / name).is_file():
                    out.append(
                        _f("PPL002", "error", f"Required manifest file missing: {name}", loader.rel(root, sol_dir / name))
                    )
    elif ctx.layout == "xml":
        for name in ("Solution.xml", "Customizations.xml"):
            if not (root / "Other" / name).is_file():
                out.append(_f("PPL002", "error", f"Required file missing: Other/{name}", f"Other/{name}"))
    return out


def check_publishers(ctx: Context) -> List[Finding]:
    if ctx.layout != "yaml":
        return []
    root = ctx.root
    pubs = root / "publishers"
    if not pubs.is_dir() or pubs.is_symlink():
        return [_f("PPL003", "error", "publishers/ folder is required in the YAML layout", "publishers")]
    out: List[Finding] = []
    with_manifest = 0
    for d in sorted(p for p in pubs.iterdir() if p.is_dir() and not p.is_symlink()):
        if (d / "publisher.yml").is_file():
            with_manifest += 1
        else:
            out.append(_f("PPL003", "error", "publisher.yml missing", loader.rel(root, d / "publisher.yml")))
    if with_manifest == 0 and not out:
        out.append(_f("PPL003", "error", "No publisher found under publishers/", "publishers"))
    if with_manifest > 1:
        out.append(
            _f(
                "PPL006",
                "info",
                f"{with_manifest} publishers found. Keeping the number of publishers to a minimum is the documented best practice.",
                "publishers",
            )
        )
    return out


def _safe_rel(raw: str) -> bool:
    p = PurePosixPath(raw.replace("\\", "/"))
    return bool(raw) and not p.is_absolute() and ".." not in p.parts


def check_component_paths(ctx: Context) -> List[Finding]:
    if ctx.layout != "yaml":
        return []
    root = ctx.root
    out: List[Finding] = []
    for sol_dir in sorted(p for p in (root / "solutions").iterdir() if p.is_dir() and not p.is_symlink()):
        f = sol_dir / "solutioncomponents.yml"
        if not f.is_file():
            continue  # PPL002 reports this
        relf = loader.rel(root, f)
        try:
            data = loader.load_yaml(ctx, f)
        except ValueError as exc:
            out.append(_f("PPL004", "error", f"Could not read {relf}: {exc}", relf))
            continue
        if data is None:
            continue
        if not isinstance(data, list):
            out.append(_f("PPL004", "error", "solutioncomponents.yml should be a list of 'Path:' entries", relf))
            continue
        for item in data:
            raw = item.get("Path") if isinstance(item, dict) else None
            if not isinstance(raw, str):
                continue
            if not _safe_rel(raw):
                out.append(_f("PPL004", "error", f"Path leaves the solution folder or is not relative: {raw}", relf))
                continue
            if not (root / Path(*PurePosixPath(raw.replace("\\", "/")).parts)).exists():
                out.append(
                    _f(
                        "PPL004",
                        "error",
                        f"Listed path does not exist: {raw}. Packing still succeeds but silently omits this component.",
                        relf,
                    )
                )
    return out


# ---- environment variables ------------------------------------------------


def check_env_vars(ctx: Context, include_current_values_rule: bool) -> List[Finding]:
    out: List[Finding] = []
    defs = loader.parse_env_defs(ctx)
    values = loader.parse_env_values(ctx)

    seen: Dict[str, List[str]] = {}
    for d in defs:
        label = d.schema or d.display or "(unnamed)"
        if len(d.schema) > MAX_NAME_LEN:
            out.append(_f("PPL007", "error", f"Schema name of {label[:40]}... is {len(d.schema)} characters (limit {MAX_NAME_LEN})", d.path))
        if len(d.display) > MAX_NAME_LEN:
            out.append(_f("PPL007", "error", f"Display name of {label} is {len(d.display)} characters (limit {MAX_NAME_LEN})", d.path))
        if len(d.default) > MAX_VALUE_LEN:
            out.append(_f("PPL007", "error", f"Default value of {label} is {len(d.default)} characters (limit {MAX_VALUE_LEN})", d.path))
        for name in (d.schema, d.display):
            if name.strip().lower() in RESERVED_NAMES:
                out.append(_f("PPL008", "error", f"{label} uses the reserved name {name.strip()}. Flow save is blocked for it.", d.path))
                break
        if d.default:
            out.append(_f("PPL010", "info", f"{label} has a default value. Most ALM scenarios don't need one, and with only a default set the import does not prompt for a value.", d.path))
        if d.display.strip():
            seen.setdefault(d.display.strip().lower(), []).append(label)

    for disp, labels in sorted(seen.items()):
        if len(labels) > 1:
            out.append(_f("PPL009", "warning", f"Display name '{disp}' is used by {len(labels)} environment variables: {', '.join(labels)}", "environmentvariabledefinitions"))

    for v in values:
        if len(v.value) > MAX_VALUE_LEN:
            out.append(_f("PPL007", "error", f"Current value of {v.schema} is {len(v.value)} characters (limit {MAX_VALUE_LEN})", v.path))
        if include_current_values_rule and v.value.strip():
            out.append(_f("PPL012", "warning", f"Current value of {v.schema} is committed to source control. Target values are normally supplied per environment at deployment.", v.path))
    return out


# ---- solution manifest (XML layout) ----------------------------------------

_VERSION_RE = re.compile(r"^\d+\.\d+\.\d+\.\d+$")


def check_xml_manifest(ctx: Context) -> List[Finding]:
    if ctx.layout != "xml":
        return []
    m = loader.parse_xml_manifest(ctx)
    if m is None:
        return []
    out: List[Finding] = []
    if m.version and not _VERSION_RE.match(m.version):
        out.append(_f("PPL013", "warning", f"Solution version '{m.version[:40]}' is not in the documented major.minor.build.revision format, for example 1.0.0.0", m.path))
    is_default = m.publisher_unique.lower().startswith("defaultpublisher") or any(n.lower().startswith("default publisher for") for n in m.publisher_names)
    if is_default:
        out.append(_f("PPL014", "warning", "Solution uses the environment's default publisher. Microsoft recommends your own publisher for solutions you deploy.", m.path))
    return out


# ---- deployment settings --------------------------------------------------


def _ci_get(d: dict, key: str):
    for k, v in d.items():
        if str(k).lower() == key.lower():
            return v
    return None


def _empty(v) -> bool:
    return v is None or (isinstance(v, str) and not v.strip())


def check_settings(ctx: Context, severity: str) -> List[Finding]:
    out: List[Finding] = []
    known_defs = {d.schema.strip().lower() for d in loader.parse_env_defs(ctx) if d.schema.strip()}
    for p in ctx.settings_files:
        shown = loader.rel(ctx.root, p) if str(p).startswith(str(ctx.root)) else str(p)
        try:
            data = loader.load_json(ctx, p)
        except ValueError as exc:
            out.append(_f("PPL011", "error", f"Could not read settings file: {exc}", shown))
            continue
        if not isinstance(data, dict):
            out.append(_f("PPL011", "error", "Settings file should be a JSON object with EnvironmentVariables and ConnectionReferences", shown))
            continue
        for item in _ci_get(data, "EnvironmentVariables") or []:
            if isinstance(item, dict) and _empty(_ci_get(item, "Value")):
                out.append(_f("PPL011", severity, f"Environment variable {_ci_get(item, 'SchemaName')} has an empty Value", shown))
            if isinstance(item, dict) and known_defs:
                sn = _ci_get(item, "SchemaName")
                if isinstance(sn, str) and sn.strip() and sn.strip().lower() not in known_defs:
                    out.append(_f("PPL015", "info", f"Settings entry {sn[:80]} matches no environment variable definition in this folder. It may belong to another solution, or the name may be misspelled.", shown))
        for item in _ci_get(data, "ConnectionReferences") or []:
            if isinstance(item, dict) and _empty(_ci_get(item, "ConnectionId")):
                out.append(_f("PPL011", severity, f"Connection reference {_ci_get(item, 'LogicalName')} has an empty ConnectionId", shown))
    return out
