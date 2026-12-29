"""The example folders must keep behaving as the README says."""

from pathlib import Path

from pplint.config import Config
from pplint.engine import run

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def lint(name):
    return run(EXAMPLES / name, [], False, Config())


def test_yaml_clean_example_has_no_findings():
    r = lint("yaml-clean")
    assert r.layout == "yaml"
    assert r.findings == []


def test_xml_with_issues_example_reports_the_documented_rules():
    r = lint("xml-with-issues")
    assert r.layout == "xml"
    assert sorted({f.rule for f in r.findings}) == ["PPL010", "PPL013", "PPL014"]
