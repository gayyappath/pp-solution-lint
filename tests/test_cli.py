import json

from conftest import add_env_def, make_yaml_solution

from pplint.cli import main


def test_clean_folder_exits_zero(yaml_root, capsys):
    assert main(["check", str(yaml_root)]) == 0
    assert "0 error(s)" in capsys.readouterr().out


def test_error_exits_one(tmp_path, capsys):
    assert main(["check", str(tmp_path)]) == 1
    assert "PPL000" in capsys.readouterr().out


def test_missing_folder_is_usage_error(tmp_path, capsys):
    assert main(["check", str(tmp_path / "nope")]) == 2


def test_json_output(yaml_root, capsys):
    add_env_def(yaml_root, "abc_Var", default="x")
    assert main(["check", str(yaml_root), "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["layout"] == "yaml"
    assert data["findings"][0]["rule"] == "PPL010"
    assert data["summary"]["failed"] is False


def test_fail_on_info_fails_on_info_findings(yaml_root):
    add_env_def(yaml_root, "abc_Var", default="x")
    assert main(["check", str(yaml_root), "--fail-on", "info"]) == 1


def test_config_file_in_folder_is_picked_up(yaml_root):
    add_env_def(yaml_root, "abc_Var", default="x")
    (yaml_root / ".pplint.yml").write_text("severity:\n  PPL010: error\n")
    assert main(["check", str(yaml_root)]) == 1


def test_bad_config_is_usage_error(yaml_root, capsys):
    (yaml_root / ".pplint.yml").write_text("disable: [PPL999]\n")
    assert main(["check", str(yaml_root)]) == 2
    assert "PPL999" in capsys.readouterr().err


def test_deferred_rule_cannot_be_configured(yaml_root, capsys):
    (yaml_root / ".pplint.yml").write_text("disable: [PPL005]\n")
    assert main(["check", str(yaml_root)]) == 2


def test_rules_listing(capsys):
    assert main(["rules"]) == 0
    out = capsys.readouterr().out
    assert "PPL004" in out and "PPL005" in out and "off by default" in out


def test_missing_settings_file_is_usage_error(yaml_root, tmp_path):
    assert main(["check", str(yaml_root), "--settings", str(tmp_path / "nope.json")]) == 2
