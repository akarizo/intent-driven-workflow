# hook-launch-root Specification

## Purpose
模板 hook 的注册命令与分级提醒不依赖会话启动目录；安装器升级时同一模板 hook 只保留一条注册。

## Requirements
### Requirement: 模板 hook 注册命令不依赖会话启动目录
模板 `hooks.json` 的每条命令 SHALL 先按 `CLAUDE_PROJECT_DIR` 所在 git 仓库的根目录定位 `.claude/hooks/` 下的脚本；不在 git 仓库内时 SHALL 回退到 `CLAUDE_PROJECT_DIR`。
Feature: hook-launch-root

#### Scenario: subdir-launch-resolves-repo-root-scripts
- **GIVEN** 一个 git 仓库，根目录的 `.claude/hooks/` 下有模板 `hooks.json` 引用的全部脚本，会话在子目录 `sub/` 启动（`CLAUDE_PROJECT_DIR` 指向 `sub/`）
- **WHEN** 按 shell 语义展开模板 `hooks.json` 每条命令里的脚本路径
- **THEN** 每条都解析到仓库根 `.claude/hooks/` 下真实存在的脚本
- **AND** 同一组命令在一个非 git 目录下展开时，解析到该目录 `.claude/hooks/` 下的脚本

### Requirement: 升级时同一模板 hook 只保留一条注册
`install.sh --upgrade` 合并 hooks 时 SHALL 以「事件 + 脚本 + 参数」识别模板 hook：目标 `settings.json` 同一事件下，形如 `python3 "<任意前缀>/.claude/hooks/<脚本>.py"[ 参数]`、身份与某条模板 hook 相同而命令串不同的注册 SHALL 被删除，只保留模板当前写法一条；不是这种形态的命令 SHALL 原样保留。

#### Scenario: upgrade-replaces-legacy-hook-commands
- **GIVEN** 已安装的目标仓库，其 `settings.json` 里每条模板 hook 都是旧写法 `python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/<脚本>.py"[ 参数]`
- **WHEN** 运行 `install.sh --upgrade`
- **THEN** `settings.json` 里不再有旧写法的命令
- **AND** 模板 `hooks.json` 的每条命令在其事件下恰好出现一次

#### Scenario: upgrade-collapses-variant-registrations
- **GIVEN** 已安装的目标仓库，其 `settings.json` 每个模板 hook 在同一事件下另有两条变体注册：旧写法一条、无回退的 git toplevel 写法一条
- **AND** 另有两条用户自定义注册：`python3 "$CLAUDE_PROJECT_DIR/scripts/my-hook.py"`，以及用 `sh -c` 包装、调用 `.claude/hooks/intent-gate.py` 的命令
- **WHEN** 运行 `install.sh --upgrade`
- **THEN** 每个事件下，每个模板脚本加参数只剩一条 `python3 "..."` 形态的注册，且等于模板命令
- **AND** 两条用户自定义注册原样保留

### Requirement: 分级提醒按 git 仓库根定根
`intent-reminder.py` SHALL 以 `CLAUDE_PROJECT_DIR`（缺省取 stdin 的 `cwd`，再缺省取当前目录）为起点，取其 git 仓库根目录判断是否存在 `openspec/`；取不到 git 仓库根时 SHALL 回退到起点。

#### Scenario: reminder-roots-at-git-toplevel
- **GIVEN** 一个 git 仓库，根目录有 `openspec/`，子目录 `sub/` 下没有
- **WHEN** 以 `CLAUDE_PROJECT_DIR` 指向 `sub/` 运行 `intent-reminder.py`
- **THEN** 输出分级提示（含 `[intent-driven]`），退出码为 0
- **AND** 以一个非 git、也没有 `openspec/` 的目录运行时不输出任何内容，退出码为 0

