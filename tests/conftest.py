"""Test helpers. All fixtures are built by hand from the documented layouts; no real solutions are used."""

import json
from pathlib import Path

import pytest

MANIFESTS = ("solution.yml", "solutioncomponents.yml", "rootcomponents.yml", "missingdependencies.yml")


def make_yaml_solution(root: Path, name: str = "SampleSolution", publisher: str = "SamplePublisher", components=("entities/account",)) -> Path:
    sol = root / "solutions" / name
    sol.mkdir(parents=True)
    for m in MANIFESTS:
        (sol / m).write_text("", encoding="utf-8")
    lines = "".join(f"- Path: {c}\n" for c in components)
    (sol / "solutioncomponents.yml").write_text(lines, encoding="utf-8")
    (sol / "solution.yml").write_text(f"UniqueName: {name}\nVersion: 1.0.0.0\n", encoding="utf-8")
    pub = root / "publishers" / publisher
    pub.mkdir(parents=True)
    (pub / "publisher.yml").write_text(f"Publisher:\n  UniqueName: {publisher.lower()}\n", encoding="utf-8")
    for c in components:
        (root / c).mkdir(parents=True, exist_ok=True)
    return sol


def make_xml_solution(root: Path) -> None:
    other = root / "Other"
    other.mkdir(parents=True)
    (other / "Solution.xml").write_text("<ImportExportXml/>", encoding="utf-8")
    (other / "Customizations.xml").write_text("<ImportExportXml/>", encoding="utf-8")


def write_xml_manifest(root: Path, version: str = "1.0.0.0", publisher_unique: str = "contoso", publisher_label: str = "Contoso") -> None:
    xml = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<ImportExportXml xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><SolutionManifest>'
        "<UniqueName>Sample</UniqueName>"
        f"<Version>{version}</Version><Managed>0</Managed>"
        f'<Publisher><UniqueName>{publisher_unique}</UniqueName><LocalizedNames><LocalizedName description="{publisher_label}" languagecode="1033" /></LocalizedNames>'
        "<CustomizationPrefix>con</CustomizationPrefix></Publisher>"
        "</SolutionManifest></ImportExportXml>"
    )
    (root / "Other" / "Solution.xml").write_text(xml, encoding="utf-8")


def add_env_def(root: Path, schema: str, display: str = "", default: str = "") -> None:
    d = root / "environmentvariabledefinitions" / schema
    d.mkdir(parents=True, exist_ok=True)
    xml = (
        f'<environmentvariabledefinition schemaname="{schema}">'
        f"<defaultvalue>{default}</defaultvalue>"
        f'<displayname default="{display or schema}"/>'
        "</environmentvariabledefinition>"
    )
    (d / "environmentvariabledefinition.xml").write_text(xml, encoding="utf-8")


def add_env_values(root: Path, values: dict) -> None:
    payload = {"environmentvariablevalues": {"environmentvariablevalue": [{"schemaname": k, "value": v} for k, v in values.items()]}}
    (root / "environment_variable_values.json").write_text(json.dumps(payload), encoding="utf-8")


@pytest.fixture
def yaml_root(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    make_yaml_solution(root)
    return root


@pytest.fixture
def xml_root(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    make_xml_solution(root)
    return root
