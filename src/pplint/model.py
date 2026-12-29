"""Shared types and rule metadata."""

from dataclasses import dataclass, field
from typing import Dict, List

SEVERITIES = ("info", "warning", "error")  # ascending


def severity_rank(name: str) -> int:
    return SEVERITIES.index(name)


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str
    message: str
    path: str = ""

    def to_dict(self) -> Dict[str, str]:
        return {
            "rule": self.rule,
            "severity": self.severity,
            "message": self.message,
            "path": self.path,
        }


# rule id -> (default severity, short title)
RULES: Dict[str, tuple] = {
    "PPL000": ("error", "No recognised solution layout in the folder"),
    "PPL001": ("error", "YAML manifest files at the folder root, not under solutions/<name>/"),
    "PPL002": ("error", "Required manifest file missing"),
    "PPL003": ("error", "publishers/ folder or publisher.yml missing"),
    "PPL004": ("error", "Path in solutioncomponents.yml does not exist"),
    "PPL006": ("info", "More than one publisher"),
    "PPL007": ("error", "Environment variable value or name over the documented length limit"),
    "PPL008": ("error", "Environment variable uses a reserved name"),
    "PPL009": ("warning", "Duplicate environment variable display names"),
    "PPL010": ("info", "Environment variable definition has a default value"),
    "PPL011": ("warning", "Deployment settings file has empty values"),
    "PPL012": ("warning", "Committed environment variable current values"),
    "PPL013": ("warning", "Solution version not in major.minor.build.revision format (XML layout)"),
    "PPL014": ("warning", "Solution uses the default publisher (XML layout)"),
    "PPL015": ("info", "Settings entry matches no environment variable definition"),
}

# Rules that do nothing unless enabled in the config file.
OFF_BY_DEFAULT = {"PPL012"}

# Documented but not implemented in this version.
DEFERRED = {
    "PPL005": "Component in rootcomponents.yml has no source folder (file format not yet confirmed)",
}


@dataclass
class Context:
    """Everything a rule needs to look at."""

    root: "object"  # pathlib.Path; typed loosely to keep this module import-light
    layout: str = "none"  # "yaml", "xml", "none"
    settings_files: List["object"] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)
