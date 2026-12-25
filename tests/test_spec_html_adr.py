"""审批页的 ADR 段：定号后列出在役 ADR；整份被取代的不列，只被部分取代的照列。"""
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
