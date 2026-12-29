import json
import shutil

from conftest import add_env_def, add_env_values, make_xml_solution, make_yaml_solution, write_xml_manifest

from pplint.config import Config
from pplint.engine import run, should_fail


def ids(result):
    return sorted({f.rule for f in result.findings})


def lint(root, settings=(), ci=False, cfg=None):
    return run(root, list(settings), ci, cfg or Config())


# ---- layout ----------------------------------------------------------------


def test_clean_yaml_layout_has_no_findings(yaml_root):
    r = lint(yaml_root)
    assert r.layout == "yaml"
    assert r.findings == []


def test_clean_xml_layout_has_no_findings(xml_root):
    r = lint(xml_root)
    assert r.layout == "xml"
    assert r.findings == []


def test_empty_folder_is_ppl000(tmp_path):
    assert ids(lint(tmp_path)) == ["PPL000"]


def test_ppl001_manifests_at_root(tmp_path):
    (tmp_path / "solution.yml").write_text("UniqueName: X\n")
    r = lint(tmp_path)
    assert ids(r) == ["PPL001"]


def test_ppl001_not_raised_for_valid_yaml_layout(yaml_root):
    assert "PPL001" not in ids(lint(yaml_root))


# ---- manifests and publishers ---------------------------------------------


def test_ppl002_missing_yaml_manifest(yaml_root):
    (yaml_root / "solutions" / "SampleSolution" / "rootcomponents.yml").unlink()
    r = lint(yaml_root)
    assert ids(r) == ["PPL002"]
    assert "rootcomponents.yml" in r.findings[0].message


def test_ppl002_missing_xml_file(xml_root):
    (xml_root / "Other" / "Customizations.xml").unlink()
    assert ids(lint(xml_root)) == ["PPL002"]


def test_ppl003_missing_publishers_folder(yaml_root):
    shutil.rmtree(yaml_root / "publishers")
    assert ids(lint(yaml_root)) == ["PPL003"]


def test_ppl003_publisher_without_manifest(yaml_root):
    (yaml_root / "publishers" / "SamplePublisher" / "publisher.yml").unlink()
    assert ids(lint(yaml_root)) == ["PPL003"]


def test_ppl006_multiple_publishers_is_info_only(yaml_root):
    pub = yaml_root / "publishers" / "Second"
    pub.mkdir()
    (pub / "publisher.yml").write_text("Publisher:\n  UniqueName: second\n")
    r = lint(yaml_root)
    assert ids(r) == ["PPL006"]
    assert r.findings[0].severity == "info"
    assert not should_fail(r.findings, "error")


# ---- component paths -------------------------------------------------------


def test_ppl004_missing_path(yaml_root):
    shutil.rmtree(yaml_root / "entities" / "account")
    r = lint(yaml_root)
    assert ids(r) == ["PPL004"]
    assert "entities/account" in r.findings[0].message


def test_ppl004_rejects_path_traversal(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    make_yaml_solution(root, components=("entities/account",))
    sc = root / "solutions" / "SampleSolution" / "solutioncomponents.yml"
    sc.write_text("- Path: ../outside\n- Path: /etc/passwd\n")
    r = lint(root)
    assert ids(r) == ["PPL004"]
    assert len(r.findings) == 2


def test_ppl004_bad_yaml_is_reported_not_crashed(yaml_root):
    (yaml_root / "solutions" / "SampleSolution" / "solutioncomponents.yml").write_text("- Path: [unclosed\n")
    assert ids(lint(yaml_root)) == ["PPL004"]


# ---- environment variables -------------------------------------------------


def test_ppl007_default_value_too_long(yaml_root):
    add_env_def(yaml_root, "abc_Var", default="x" * 2001)
    assert "PPL007" in ids(lint(yaml_root))


def test_ppl007_value_at_limit_is_fine(yaml_root):
    add_env_def(yaml_root, "abc_Var", default="x" * 2000)
    assert "PPL007" not in ids(lint(yaml_root))


def test_ppl007_name_too_long(yaml_root):
    add_env_def(yaml_root, "a" * 101)
    assert "PPL007" in ids(lint(yaml_root))


def test_ppl007_current_value_too_long(yaml_root):
    add_env_values(yaml_root, {"abc_Var": "y" * 2001})
    assert "PPL007" in ids(lint(yaml_root))


def test_ppl008_reserved_name(yaml_root):
    add_env_def(yaml_root, "abc_Var", display="$Connection")
    assert "PPL008" in ids(lint(yaml_root))


def test_ppl009_duplicate_display_names(yaml_root):
    add_env_def(yaml_root, "abc_One", display="Site URL")
    add_env_def(yaml_root, "abc_Two", display="site url")
    assert "PPL009" in ids(lint(yaml_root))


def test_ppl010_default_value_is_info(yaml_root):
    add_env_def(yaml_root, "abc_Var", default="hello")
    r = lint(yaml_root)
    assert ids(r) == ["PPL010"]
    assert not should_fail(r.findings, "error")


def test_ppl012_off_by_default_and_on_when_enabled(yaml_root):
    add_env_values(yaml_root, {"abc_Var": "https://example.invalid"})
    assert "PPL012" not in ids(lint(yaml_root))
    r = lint(yaml_root, cfg=Config(enable={"PPL012"}))
    assert "PPL012" in ids(r)


def test_env_xml_with_entity_expansion_is_rejected_safely(yaml_root):
    d = yaml_root / "environmentvariabledefinitions" / "bomb"
    d.mkdir(parents=True)
    (d / "a.xml").write_text(
        '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;&a;&a;">]><x>&b;</x>'
    )
    r = lint(yaml_root)
    assert r.findings == []
    assert any("could not parse XML" in n for n in r.notes)


# ---- deployment settings ---------------------------------------------------


def write_settings(tmp_path, env=None, conns=None):
    p = tmp_path / "settings.json"
    p.write_text(json.dumps({"EnvironmentVariables": env or [], "ConnectionReferences": conns or []}))
    return p


def test_ppl011_empty_values_warn(yaml_root, tmp_path):
    p = write_settings(tmp_path, env=[{"SchemaName": "abc_A", "Value": ""}], conns=[{"LogicalName": "abc_c", "ConnectionId": "", "ConnectorId": "x"}])
    r = lint(yaml_root, settings=[p])
    assert [f.rule for f in r.findings] == ["PPL011", "PPL011"]
    assert {f.severity for f in r.findings} == {"warning"}
    assert not should_fail(r.findings, "error")


def test_ppl011_is_error_in_ci_mode(yaml_root, tmp_path):
    p = write_settings(tmp_path, env=[{"SchemaName": "abc_A", "Value": " "}])
    r = lint(yaml_root, settings=[p], ci=True)
    assert r.findings[0].severity == "error"
    assert should_fail(r.findings, "error")


def test_ppl011_filled_settings_pass(yaml_root, tmp_path):
    p = write_settings(tmp_path, env=[{"SchemaName": "abc_A", "Value": "v"}], conns=[{"LogicalName": "abc_c", "ConnectionId": "123", "ConnectorId": "x"}])
    assert lint(yaml_root, settings=[p], ci=True).findings == []


def test_ppl011_bad_json_is_reported(yaml_root, tmp_path):
    p = tmp_path / "bad.json"
    p.write_text("{not json")
    r = lint(yaml_root, settings=[p])
    assert ids(r) == ["PPL011"]


# ---- config ----------------------------------------------------------------


def test_config_disable_and_severity(yaml_root):
    add_env_def(yaml_root, "abc_Var", default="hello")
    assert ids(lint(yaml_root, cfg=Config(disable={"PPL010"}))) == []
    r = lint(yaml_root, cfg=Config(severity={"PPL010": "error"}))
    assert r.findings[0].severity == "error"


def test_symlinks_are_not_followed(yaml_root, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    add_env_def(outside, "abc_Var", default="x" * 5000)
    link = yaml_root / "environmentvariabledefinitions"
    link.symlink_to(outside / "environmentvariabledefinitions", target_is_directory=True)
    assert lint(yaml_root).findings == []


# ---- XML manifest and settings cross-check ---------------------------------


def test_realistic_xml_manifest_is_clean(xml_root):
    write_xml_manifest(xml_root)
    assert lint(xml_root).findings == []


def test_ppl013_bad_version(xml_root):
    write_xml_manifest(xml_root, version="1.0")
    assert ids(lint(xml_root)) == ["PPL013"]


def test_ppl013_four_part_version_is_fine(xml_root):
    write_xml_manifest(xml_root, version="12.34.5.678")
    assert lint(xml_root).findings == []


def test_ppl014_default_publisher_by_unique_name(xml_root):
    write_xml_manifest(xml_root, publisher_unique="DefaultPublisherorg1234", publisher_label="Anything")
    assert ids(lint(xml_root)) == ["PPL014"]


def test_ppl014_default_publisher_by_display_name(xml_root):
    write_xml_manifest(xml_root, publisher_unique="x", publisher_label="Default Publisher for Contoso")
    assert ids(lint(xml_root)) == ["PPL014"]


def test_ppl013_ppl014_do_not_run_on_yaml_layout(yaml_root):
    assert lint(yaml_root).findings == []


def test_xml_manifest_with_entity_expansion_is_rejected_safely(xml_root):
    bomb = '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;&a;&a;">]><x>&b;</x>'
    (xml_root / "Other" / "Solution.xml").write_text(bomb, encoding="utf-8")
    r = lint(xml_root)
    assert r.findings == []
    assert any("could not parse" in n for n in r.notes)


def test_ppl015_settings_entry_without_definition(yaml_root, tmp_path):
    add_env_def(yaml_root, "abc_Known")
    f = tmp_path / "s.json"
    f.write_text(json.dumps({"EnvironmentVariables": [{"SchemaName": "abc_Known", "Value": "v"}, {"SchemaName": "abc_Typo", "Value": "v"}]}), encoding="utf-8")
    r = lint(yaml_root, settings=[f])
    assert ids(r) == ["PPL015"]
    assert "abc_Typo" in r.findings[0].message


def test_ppl015_skipped_when_folder_has_no_definitions(yaml_root, tmp_path):
    f = tmp_path / "s.json"
    f.write_text(json.dumps({"EnvironmentVariables": [{"SchemaName": "abc_Any", "Value": "v"}]}), encoding="utf-8")
    assert lint(yaml_root, settings=[f]).findings == []
