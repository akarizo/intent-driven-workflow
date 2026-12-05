"""hook-launch-root 的 scenario 骨架（strict xfail；切片 S1 实现后去掉标记即解锁）。"""
import json
import os
import re
import subprocess

import pytest

from conftest import ROOT

HOOKS_JSON = ROOT / "template" / ".claude" / "hooks" / "hooks.json"
SCRIPT_NAME = re.compile(r'/\.claude/hooks/([\w.-]+\.py)"')
SCRIPT_EXPR = re.compile(r'^python3 "(.+?\.py)"')


def _template_commands():
    hooks = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))["hooks"]
    return [h["command"] for entries in hooks.values() for e in entries
            for h in e.get("hooks", []) if h.get("type") == "command"]


def _plant_scripts(base, names):
    d = base / ".claude" / "hooks"
    d.mkdir(parents=True)
    for n in names:
        (d / n).write_text("", encoding="utf-8")
    return d


def _resolve(cmd, project_dir, tmp_path):
    m = SCRIPT_EXPR.match(cmd)
    assert m, "命令不是 python3 \"<脚本>\" 形态: %s" % cmd
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["GIT_CEILING_DIRECTORIES"] = str(tmp_path)
    env["CLAUDE_PROJECT_DIR"] = str(project_dir)
    out = subprocess.run(["sh", "-c", 'printf %s "' + m.group(1) + '"'], cwd=str(project_dir), env=env,
                         capture_output=True, text=True, timeout=10)
    return out.stdout


def _under(path, base):
    return os.path.realpath(path).startswith(os.path.realpath(str(base)) + os.sep)


@pytest.mark.xfail(strict=True, reason="S1 未实现")
def test_subdir_launch_resolves_repo_root_scripts(tmp_path):
    # Given: 一个 git 仓库，根目录的 `.claude/hooks/` 下有模板 `hooks.json` 引用的全部脚本，会话在子目录 `sub/` 启动（`CLAUDE_PROJECT_DIR` 指向 `sub/`）
    cmds = _template_commands()
    assert cmds, HOOKS_JSON
    names = {SCRIPT_NAME.search(c).group(1) for c in cmds if SCRIPT_NAME.search(c)}
    repo = tmp_path / "repo"
    (repo / "sub").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True)
    repo_hooks = _plant_scripts(repo, names)
    plain = tmp_path / "plain"
    plain_hooks = _plant_scripts(plain, names)

    # When: 按 shell 语义展开模板 `hooks.json` 每条命令里的脚本路径
    from_sub = [(c, _resolve(c, repo / "sub", tmp_path)) for c in cmds]
    from_plain = [(c, _resolve(c, plain, tmp_path)) for c in cmds]

    # Then: 每条都解析到仓库根 `.claude/hooks/` 下真实存在的脚本；同一组命令在一个非 git 目录下展开时，解析到该目录 `.claude/hooks/` 下的脚本
    bad_sub = [(c, p) for c, p in from_sub if not (os.path.isfile(p) and _under(p, repo_hooks))]
    assert bad_sub == [], "子目录启动时未解析到仓库根脚本: %r" % bad_sub
    bad_plain = [(c, p) for c, p in from_plain if not (os.path.isfile(p) and _under(p, plain_hooks))]
    assert bad_plain == [], "非 git 目录未回退到 CLAUDE_PROJECT_DIR: %r" % bad_plain
