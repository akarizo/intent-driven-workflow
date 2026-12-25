"""openspec/config.yaml 的 rules 键必须是 schema 里真有的工件 id：写错的键不生效，还会让 `openspec instructions --json` 的 stdout 混进警告。"""
import re

from conftest import ROOT

OPENSPEC = ROOT / "template" / "openspec"


def test_config_rules_keys_are_schema_artifacts():
    # Given: 模板的 config.yaml 与 intent-driven schema
    config = (OPENSPEC / "config.yaml").read_text(encoding="utf-8")
    schema = (OPENSPEC / "schemas" / "intent-driven" / "schema.yaml").read_text(encoding="utf-8")

    # When: 取 rules 下的键与 schema 的工件 id
    rules = set(re.findall(r"(?m)^  ([\w-]+):", config.split("\nrules:\n", 1)[1]))
    ids = set(re.findall(r"(?m)^  - id: ([\w-]+)", schema))

    # Then: 键都是工件 id，且 specs 的规则在
    assert rules <= ids, rules - ids
    assert "specs" in rules, rules
