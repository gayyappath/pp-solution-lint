"""Optional .pplint.yml configuration."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Optional, Set

import yaml

from .model import DEFERRED, OFF_BY_DEFAULT, RULES, SEVERITIES

CONFIG_NAME = ".pplint.yml"
_KNOWN_KEYS = {"disable", "enable", "severity", "fail_on"}


class ConfigError(Exception):
    pass


@dataclass
class Config:
    disable: Set[str] = field(default_factory=set)
    enable: Set[str] = field(default_factory=set)
    severity: Dict[str, str] = field(default_factory=dict)
    fail_on: str = "error"

    def is_enabled(self, rule: str) -> bool:
        if rule in self.disable:
            return False
        if rule in OFF_BY_DEFAULT:
            return rule in self.enable
        return True


def _rule_list(raw, key: str) -> Set[str]:
    if raw is None:
        return set()
    if not isinstance(raw, list) or not all(isinstance(r, str) for r in raw):
        raise ConfigError(f"'{key}' must be a list of rule IDs")
    for r in raw:
        if r in DEFERRED:
            raise ConfigError(f"{r} is not implemented in this version")
        if r not in RULES:
            raise ConfigError(f"unknown rule ID in '{key}': {r}")
    return set(raw)


def load_config(path: Optional[Path]) -> Config:
    if path is None:
        return Config()
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8-sig"))
    except (OSError, yaml.YAMLError) as exc:
        raise ConfigError(f"cannot read config {path}: {exc}") from exc
    if data is None:
        return Config()
    if not isinstance(data, dict):
        raise ConfigError("config must be a mapping")
    extra = set(data) - _KNOWN_KEYS
    if extra:
        raise ConfigError("unknown config keys: " + ", ".join(sorted(map(str, extra))))
    cfg = Config(disable=_rule_list(data.get("disable"), "disable"), enable=_rule_list(data.get("enable"), "enable"))
    sev = data.get("severity") or {}
    if not isinstance(sev, dict):
        raise ConfigError("'severity' must be a mapping of rule ID to level")
    for rule, level in sev.items():
        if rule not in RULES:
            raise ConfigError(f"unknown rule ID in 'severity': {rule}")
        if level not in SEVERITIES:
            raise ConfigError(f"invalid level for {rule}: {level} (use {', '.join(SEVERITIES)})")
        cfg.severity[rule] = level
    fail_on = data.get("fail_on", "error")
    if fail_on not in SEVERITIES:
        raise ConfigError(f"invalid fail_on: {fail_on} (use {', '.join(SEVERITIES)})")
    cfg.fail_on = fail_on
    return cfg
