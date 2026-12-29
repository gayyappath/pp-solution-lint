"""File discovery and tolerant parsing helpers.

The parsers here read only the documented names (schemaname, defaultvalue and so on)
and ignore everything else, so unknown extra fields never break a run. Symlinks are
never followed and files over MAX_BYTES are skipped with a note.
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator, List, Optional

import yaml
from defusedxml import ElementTree as SafeET

from .model import Context

MAX_BYTES = 20 * 1024 * 1024

YAML_MANIFESTS = (
    "solution.yml",
    "solutioncomponents.yml",
    "rootcomponents.yml",
    "missingdependencies.yml",
)


def rel(root: Path, p: Path) -> str:
    try:
        return p.relative_to(root).as_posix()
    except ValueError:
        return p.as_posix()


def read_text(ctx: Context, p: Path) -> Optional[str]:
    """Read a file, refusing symlinks and oversized files."""
    if p.is_symlink():
        ctx.notes.append(f"skipped symlink: {rel(ctx.root, p)}")
        return None
    try:
        if p.stat().st_size > MAX_BYTES:
            ctx.notes.append(f"skipped file over {MAX_BYTES // (1024 * 1024)} MB: {rel(ctx.root, p)}")
            return None
        return p.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        ctx.notes.append(f"could not read {rel(ctx.root, p)}: {exc}")
        return None


def iter_files(root: Path, pattern: str) -> Iterator[Path]:
    """rglob that skips symlinks."""
    for p in sorted(root.rglob(pattern)):
        if p.is_file() and not p.is_symlink():
            yield p


def yaml_solution_files(root: Path) -> List[Path]:
    sol = root / "solutions"
    if not sol.is_dir() or sol.is_symlink():
        return []
    return sorted(p for p in sol.glob("*/*solution.yml") if p.is_file() and not p.is_symlink())


def detect_layout(root: Path) -> str:
    if yaml_solution_files(root):
        return "yaml"
    if (root / "Other" / "Solution.xml").exists() or (root / "Other" / "Customizations.xml").exists():
        return "xml"
    return "none"


def load_yaml(ctx: Context, p: Path) -> Any:
    text = read_text(ctx, p)
    if text is None:
        return None
    try:
        return yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise ValueError(f"invalid YAML: {str(exc).splitlines()[0]}") from exc


def load_json(ctx: Context, p: Path) -> Any:
    text = read_text(ctx, p)
    if text is None:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON: {exc.msg} (line {exc.lineno})") from exc


# ---- environment variables -------------------------------------------------


@dataclass
class EnvDef:
    schema: str
    display: str
    default: str
    path: str


@dataclass
class EnvValue:
    schema: str
    value: str
    path: str


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _text(el: Any) -> str:
    return (el.text or "").strip() if el is not None else ""


def parse_env_defs(ctx: Context) -> List[EnvDef]:
    base = ctx.root / "environmentvariabledefinitions"
    out: List[EnvDef] = []
    if not base.is_dir() or base.is_symlink():
        return out
    for p in iter_files(base, "*.xml"):
        text = read_text(ctx, p)
        if text is None:
            continue
        try:
            tree = SafeET.fromstring(text)
        except Exception as exc:  # defusedxml raises several types
            ctx.notes.append(f"could not parse XML {rel(ctx.root, p)}: {type(exc).__name__}")
            continue
        for el in tree.iter():
            if _local(el.tag) != "environmentvariabledefinition":
                continue
            schema = el.attrib.get("schemaname", "")
            default = ""
            display = ""
            for child in el:
                name = _local(child.tag)
                if name == "schemaname" and not schema:
                    schema = _text(child)
                elif name == "defaultvalue":
                    default = _text(child)
                elif name == "displayname":
                    display = child.attrib.get("default", "") or _text(child)
                    if not display:
                        for lab in child:
                            display = lab.attrib.get("description", "")
                            if display:
                                break
            out.append(EnvDef(schema=schema, display=display, default=default, path=rel(ctx.root, p)))
    return out


@dataclass
class XmlManifest:
    version: str
    publisher_unique: str
    publisher_names: List[str]
    path: str


def parse_xml_manifest(ctx: Context) -> Optional[XmlManifest]:
    """Read Other/Solution.xml (XML layout). Returns None if absent or unreadable.

    Field names (SolutionManifest/Version, Publisher/UniqueName, Publisher/LocalizedNames)
    were confirmed against unpacked public sample solutions.
    """
    p = ctx.root / "Other" / "Solution.xml"
    if not p.is_file() or p.is_symlink():
        return None
    text = read_text(ctx, p)
    if text is None:
        return None
    try:
        tree = SafeET.fromstring(text)
    except Exception as exc:
        ctx.notes.append(f"could not parse XML {rel(ctx.root, p)}: {type(exc).__name__}")
        return None
    manifest = next((el for el in tree.iter() if _local(el.tag) == "solutionmanifest"), None)
    if manifest is None:
        return None
    version = ""
    publisher_unique = ""
    publisher_names: List[str] = []
    for child in manifest:
        name = _local(child.tag)
        if name == "version":
            version = _text(child)
        elif name == "publisher":
            for sub in child:
                sname = _local(sub.tag)
                if sname == "uniquename":
                    publisher_unique = _text(sub)
                elif sname == "localizednames":
                    publisher_names = [lab.attrib.get("description", "") for lab in sub]
    return XmlManifest(version=version, publisher_unique=publisher_unique, publisher_names=publisher_names, path=rel(ctx.root, p))


def _walk_values(node: Any, path: str, out: List[EnvValue]) -> None:
    if isinstance(node, dict):
        low = {str(k).lower(): v for k, v in node.items()}
        if "schemaname" in low and "value" in low:
            v = low["value"]
            out.append(EnvValue(str(low["schemaname"]), "" if v is None else str(v), path))
        for v in node.values():
            _walk_values(v, path, out)
    elif isinstance(node, list):
        for v in node:
            _walk_values(v, path, out)


def env_value_files(root: Path) -> List[Path]:
    found = []
    for p in iter_files(root, "*.json"):
        norm = p.name.lower().replace("_", "").replace("-", "")
        if norm == "environmentvariablevalues.json":
            found.append(p)
    return found


def parse_env_values(ctx: Context) -> List[EnvValue]:
    out: List[EnvValue] = []
    for p in env_value_files(ctx.root):
        try:
            data = load_json(ctx, p)
        except ValueError as exc:
            ctx.notes.append(f"could not parse {rel(ctx.root, p)}: {exc}")
            continue
        _walk_values(data, rel(ctx.root, p), out)
    return out
