"""审批页的 ADR 段：定号后列出在役 ADR；整份被取代的不列，只被部分取代的照列。"""
import pathlib
import re

import pytest
from conftest import write
from test_spec_html import artifacts, render


def _adr(root, name, status, supersedes=None):
    extra = "- Supersedes: %s\n" % supersedes if supersedes else ""
    write(root / "openspec" / "adr" / (name + ".md"),
          "# %s. 决策 %s\n\n- Status: %s\n- Date: 2026-12-25\n%s\n## Context\n\n说明。\n" % (name[:4], name[5:], status, extra))


def _adr_block(html):
    return html.split("<!-- block:adrs -->")[1].split("<!-- /block:adrs -->")[0]


def test_numbered_adrs_are_listed_as_in_force(tmp_path):
    # Given: openspec/adr 下三份已定号、按模板写法（`- Status:` 带短横）的 ADR，0002 整份取代 0001
    _adr(tmp_path, "0001-old", "accepted")
    _adr(tmp_path, "0002-new", "accepted, supersedes ADR-0001-old", "0001-old")
    _adr(tmp_path, "0003-other", "accepted")
    change = artifacts(tmp_path / "openspec" / "changes" / "add-export")
    out = tmp_path / "spec.html"

    # When: 渲染 spec.html
    p = render(change, out)
    block = _adr_block(out.read_text(encoding="utf-8"))

    # Then: 退出 0；列出 0002 与 0003 及其状态，不列 0001，不出现 unknown 与占位文字
    assert p.returncode == 0, p.stderr
    assert "0002-new.md" in block and "0003-other.md" in block, block
    assert "0001-old.md" not in block, block
    assert "accepted" in block and "unknown" not in block and "placeholder" not in block, block


def test_partly_superseded_adr_stays_in_force(tmp_path):
    # Given: 0002 与 0003 各只取代 0001 的一部分（两种现有写法），0003 的说明里还顺带提到 0002
    _adr(tmp_path, "0001-base", "accepted")
    _adr(tmp_path, "0002-one", "accepted, supersedes ADR-0001-base（仅决策 4）", "ADR-0001-base（仅决策 4；决策 1–3 在役）")
    _adr(tmp_path, "0003-two", "accepted, supersedes ADR-0001-base（仅决策 2）",
         "0001-base（只取代上述一项，其余决策在役；另一项早已由 0002-one 取代）")
    change = artifacts(tmp_path / "openspec" / "changes" / "add-export")
    out = tmp_path / "spec.html"

    # When: 渲染 spec.html
    p = render(change, out)
    block = _adr_block(out.read_text(encoding="utf-8"))

    # Then: 三份都仍列为在役
    assert p.returncode == 0, p.stderr
    assert all(n in block for n in ("0001-base.md", "0002-one.md", "0003-two.md")), block


SCHEMA_DIR = pathlib.Path(__file__).resolve().parent.parent / "template" / "openspec" / "schemas" / "intent-driven"


@pytest.mark.parametrize("supersedes, gone", [
    ("ADR-0001-a, ADR-0002-b（仅决策 2）", {"0001"}),                  # 一行两份：各看各的说明
    ("ADR-0001-a（原决策仅适用于单仓，整份取代）", {"0001"}),            # 说明里有「仅」但不是部分取代
    ("0001-a（只取代上述一项（见 D2），其余在役）、0002-b", {"0002"}),   # 说明里还套着括号
    ("ADR-0001 (decision 4 only; rest in force)", set()),
    # 写法偏离：认不出就留在役（多列一份看得见，漏列一份看不见）
    ("0001-a（仅「阈值不可配置」一项）", set()),
    ("ADR-0001（只取代决策 4）。", set()),
    ("ADR-0001 (partial: decision 4) and ADR-0002", {"0002"}),
    ("`0001-a`（只取代决策 4）", set()),
    ("[ADR-0001](0001-a.md)（只取代决策 4）", set()),
    ("0001-a（只取代 D2（见上），另一项早已由 0002-b 取代）", set()),
    ("0001-a（见 D2（上文），只取代这一项）", set()),
    ("ADR-0001: decision 4 only", set()),
    ("ADR-0001 partially", set()),
    ("0001-a（不是整份取代：只换决策 2）", set()),
    # 整份取代：没有说明，或说明里写明
    ("`0001-a.md`、[ADR-0002](0002-b.md)。", {"0001", "0002"}),
    ("0001-a 和 0002-b", {"0001", "0002"}),
    ("ADR-0001（整份取代，含部署部分）", {"0001"}),
    ("ADR-0001 (read-only mode dropped; fully replaced)", {"0001"}),
])
def test_supersedes_is_judged_per_adr(tmp_path, supersedes, gone):
    # Given: 0001、0002 两份在役 ADR，0003 的 Supersedes 行按参数写
    _adr(tmp_path, "0001-a", "accepted")
    _adr(tmp_path, "0002-b", "accepted")
    _adr(tmp_path, "0003-c", "accepted", supersedes)
    change = artifacts(tmp_path / "openspec" / "changes" / "add-export")
    out = tmp_path / "spec.html"

    # When: 渲染 spec.html
    p = render(change, out)
    block = _adr_block(out.read_text(encoding="utf-8"))

    # Then: 只有整份被取代的那几份不在列
    assert p.returncode == 0, p.stderr
    assert {n for n, f in (("0001", "0001-a.md"), ("0002", "0002-b.md")) if f not in block} == gone, block
    assert "0003-c.md" in block, block


@pytest.mark.parametrize("doc", ["schema.yaml", "templates/adr.md"])
def test_documented_partial_form_is_recognised(tmp_path, doc):
    # Given: 规则文档里写明的「部分取代」写法，把占位编号换成 0001
    form = re.search(r"Supersedes: (ADR-[NX]{4} \(partial: [^)]+\))", (SCHEMA_DIR / doc).read_text(encoding="utf-8"))
    assert form, doc
    _adr(tmp_path, "0001-a", "accepted")
    _adr(tmp_path, "0002-b", "accepted", re.sub(r"[NX]{4}", "0001", form.group(1)))
    change = artifacts(tmp_path / "openspec" / "changes" / "add-export")
    out = tmp_path / "spec.html"

    # When: 渲染 spec.html
    p = render(change, out)

    # Then: 0001 仍列为在役
    assert p.returncode == 0, p.stderr
    assert "0001-a.md" in _adr_block(out.read_text(encoding="utf-8"))
