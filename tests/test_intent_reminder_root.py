"""hook-launch-root 的 scenario 骨架（strict xfail；切片 S2 实现后去掉标记即解锁）。"""
import os
import subprocess

import pytest

from conftest import ROOT

REMINDER = ROOT / "template" / ".claude" / "hooks" / "intent-reminder.py"


def _run(project_dir, ceiling):
    """以 CLAUDE_PROJECT_DIR=project_dir 运行 intent-reminder.py；屏蔽外层 GIT_* 并把 git 向上查找截在 ceiling。"""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["GIT_CEILING_DIRECTORIES"] = str(ceiling)
    env["CLAUDE_PROJECT_DIR"] = str(project_dir)
    return subprocess.run(["python3", str(REMINDER)], input="{}", capture_output=True, text=True,
                          timeout=20, env=env)


@pytest.mark.xfail(strict=True, reason="S2 未实现")
def test_reminder_roots_at_git_toplevel(tmp_path):
    # Given: 一个 git 仓库，根目录有 `openspec/`，子目录 `sub/` 下没有
    repo = tmp_path / "repo"
    (repo / "openspec").mkdir(parents=True)
    (repo / "sub").mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True)
    plain = tmp_path / "plain"
    plain.mkdir()

    # When: 以 `CLAUDE_PROJECT_DIR` 指向 `sub/` 运行 `intent-reminder.py`
    in_sub = _run(repo / "sub", tmp_path)
    in_plain = _run(plain, tmp_path)

    # Then: 输出分级提示（含 `[intent-driven]`），退出码为 0；以一个非 git、也没有 `openspec/` 的目录运行时不输出任何内容，退出码为 0
    assert in_sub.returncode == 0, in_sub.stderr
    assert "[intent-driven]" in in_sub.stdout, in_sub.stdout
    assert in_plain.returncode == 0, in_plain.stderr
    assert in_plain.stdout == "", in_plain.stdout
