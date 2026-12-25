## Context

- 模板通过 `template/.claude/hooks/hooks.json` 下发 hook 注册，`install.sh` 的 `merge_settings` 把它并进目标仓的 `.claude/settings.json`，按「条目内全部命令串组成的元组」去重（`install.sh` 约 295–330 行）。
- Claude Code 以 `CLAUDE_PROJECT_DIR` 指向会话启动目录；在仓库子目录启动时它是子目录（afa 2026-11-17 实测）。
- 只有两处依赖它定位：hook 注册命令里的脚本路径、`intent-reminder.py` 的定根。`intent-gate.py` 已从被写文件向上找 `openspec/`（`resolve_root`），不受影响；其余 hook 脚本不读 `CLAUDE_PROJECT_DIR`。
- afa 已有一份本地修复与回归测试（`223b0b5f3`），被后续升级覆盖。
- memory-lint 的阈值来源与 D2（单行阈值刻意宽于 CLAUDE.md）记录在 `openspec/changes/memory-lint/design.md`；本 change 不改单行阈值。

```mermaid
flowchart LR
  T["模板 hooks.json<br/>规范写法"] --> I["install.sh merge_settings<br/>按 事件+脚本+参数 归一"]
  S0["目标仓 settings.json<br/>旧写法 / 变体 / 用户自定义"] --> I
  I --> S1["目标仓 settings.json<br/>每个模板 hook 一条"]
  CC["Claude Code 会话<br/>CLAUDE_PROJECT_DIR 可能是子目录"] -->|执行 hook 命令| S1
  S1 -->|"git rev-parse --show-toplevel<br/>失败回退 CLAUDE_PROJECT_DIR"| H["仓库根 .claude/hooks/*.py"]
  H --> R["intent-reminder.py<br/>按 git toplevel 找 openspec/"]
  H --> M["memory-lint.py<br/>MEMORY.md 大于 16 KB 报 warn"]
```

- **边界**：安装器只在安装 / 升级时运行；hook 命令在每次工具调用时由 Claude Code 经 shell 执行。
- **职责**：模板定义唯一规范写法；安装器负责把目标仓收敛到规范写法；脚本自身负责定根。
- **假设**：图为轻量 C4 风格（容器级 + 一处组件级），格式沿用以往 design 的普通 Mermaid `flowchart`。

## Goals / Non-Goals

**Goals:**
- 从仓库任意子目录启动会话，模板 hook 都能找到脚本，分级提醒照常注入。
- 已安装项目升级后，每个模板 hook 在每个事件下只有一条注册，并且是模板当前写法。
- `MEMORY.md` 超过 16 KB 即提醒下沉。

**Non-Goals:**
- 不改本仓库自举用的根 `.claude/settings.json`（`sh -c '[ -f ... ]'` 形态，指向 `template/`）。
- 不改 memory-lint 单行阈值（D2）。
- 不清理已安装项目里与模板无关的 hook，不改 afa 仓库（afa 另走 MR）。

## Decisions

### D1 · 命令写法：git toplevel 优先，取不到回退 `CLAUDE_PROJECT_DIR`

`python3 "$(git -C "$CLAUDE_PROJECT_DIR" rev-parse --show-toplevel 2>/dev/null || printf %s "$CLAUDE_PROJECT_DIR")/.claude/hooks/<x>.py"[ 参数]`

- **备选 A**：afa 的写法（无回退）。非 git 目录或缺 git 时展开成 `/.claude/hooks/<x>.py`，`python3` 退出 2 → 全部工具被拦。弃。
- **备选 B**：本仓库自举的 `sh -c '[ -f ... ] && exec ... || exit 0'`。找不到脚本时静默放行，等于子目录启动时门禁全部失效，违背「门禁只能加严不能绕过」。弃。
- **备选 C**：等 Claude Code 改 `CLAUDE_PROJECT_DIR` 语义。不在我们控制内。弃。
- worktree 会话里 git toplevel 就是该 worktree 根，与原行为一致。

### D2 · 安装器按「事件 + 脚本 + 参数」归一

- 身份正则：`^python3 "(?P<prefix>.*)/\.claude/hooks/(?P<script>[\w.-]+\.py)"(?P<args>( .*)?)$`。
- 对模板每个事件，收集其命令的 (脚本, 参数) 身份。目标 `settings.json` 同一事件下，命令匹配该正则、身份在集合内、命令串又不等于模板命令的 hook 一律删除；删空的条目整条移除；之后照旧按命令串补入模板缺失的条目。
- 只在同一事件内归一：用户把模板脚本注册到别的事件，视为有意，原样保留。
- **备选**：硬编码旧写法清单。认不出 afa 那种自定义变体，下次换写法又要再加清单。弃。
- **备选**：保持纯命令串去重、文档提示手工清理。每次升级重复复发（afa 实例）。弃。

### D3 · `intent-reminder.py` 定根

起点仍取 `CLAUDE_PROJECT_DIR` → stdin `cwd` → 当前目录；再用 `git -C <起点> rev-parse --show-toplevel` 取根，失败回退起点。与 afa `223b0b5f3` 一致。

### D4 · 常驻索引总量提醒线 16 KB

- 依据：`MEMORY.md` 每会话必付；16 KB 与 §12「子项目 ≤ 16 KB · ~4.5k」同档，仍是仓库根 CLAUDE.md（8 KB）的两倍，满足既有要求「阈值宽于 CLAUDE.md」。
- afa 12-05 下沉后 13.0 KB，余量约 19%。
- 只降总量：单行降到 200 B 会让 afa 立刻约 310 行告警，并逼着压短坑位警告，与 D2 冲突（用户 12-05 否决）。

## Risks / Trade-offs

- [每次 hook 多一次 `git` 子进程，约数毫秒] → afa 自 11-17 起即如此运行，未见可感延迟。
- [用户有意把某模板 hook 指向别的前缀] → 升级会换回模板写法；README 写明归一规则，`sh -c` 等非该形态的命令不受影响。
- [Claude Code 用何种 shell 执行] → 只用 POSIX 的 `$(...)`、`||`、`2>/dev/null`，sh / bash / zsh 通用。
- [16–28 KB 的项目开始收到 warn] → 只是 warn，不阻断；正解是把已完结条目下沉到 `index-*.md` 二级索引。

## Migration Plan

1. 本 change 合入 main。
2. afa 用新 main 跑 `install.sh --upgrade`：预期 `settings.json` 每个模板 hook 只剩一条（D1 写法）、`hooks.json` 与 `intent-reminder.py` 恢复子目录可用、afa 的 `hook_paths_test.py` 转绿；afa 另提 MR。
3. 回滚：revert 本 change；目标仓重跑升级即回到旧写法（旧写法与 D1 写法身份相同，同样会被归一成一条）。

## Open Questions

- afa 本地的 `hook_paths_test.py` 在上游有同等测试后是否保留——留给 afa 的 MR 决定。
