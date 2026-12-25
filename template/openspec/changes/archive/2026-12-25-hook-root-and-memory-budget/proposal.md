## Why

下游仓库 afa 于 2026-12-05 实测到三件事，根因都在本模板：

- **从子目录启动会话即全面被拦**：模板 `hooks.json` 的命令写成 `python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/<x>.py"`。会话在子目录（如 `executor/`）启动时，`CLAUDE_PROJECT_DIR` 指向该子目录，脚本路径不存在；`python3` 打不开脚本时退出码恰为 2，Claude Code 把它当阻断，所有输入与工具调用全被拦（afa 2026-11-17 实测）。`intent-reminder.py` 同样按 `CLAUDE_PROJECT_DIR` 定根，子目录启动时分级提示静默失效。
- **修过又被升级冲掉、并且注册翻倍**：afa 在提交 `223b0b5f3` 把命令改成按 git toplevel 定位并配了回归测试；随后一次 `install.sh --upgrade` 用模板覆盖回 `hooks.json` 与 `intent-reminder.py`，`merge_settings` 又按命令串去重，把旧写法并进 `settings.json`，新旧两种写法并存——每个 hook 每次触发跑两遍。afa 的回归测试 `hook_paths_test.py` 当前 4 条红 2 条。
- **常驻索引预算形同虚设**：`MEMORY.md` 每次开局全量加载。afa 开局实测 68.7k token 中约 12k 来自它，已涨到 28.7KB 才触到 28KB 提醒线。12-05 无损下沉后为 13.0KB，需要一条更早响的线防止回涨。

取舍在本会话 2026-12-05 的三问中定下（修复落点选「上游修 + afa 升级」；预算只降总量、单行阈值按 memory-lint design D2 不动），代替 `grill-me` 访谈。

## What Changes

- **模板 hook 命令改为按 git toplevel 定位**：`hooks.json` 每条命令的脚本路径改为 `$(git -C "$CLAUDE_PROJECT_DIR" rev-parse --show-toplevel 2>/dev/null || printf %s "$CLAUDE_PROJECT_DIR")/.claude/hooks/<x>.py`；不在 git 仓库时回退到原行为。
- **分级提醒按 git toplevel 定根**：`intent-reminder.py` 先取 git toplevel 找 `openspec/`，取不到再回退 `CLAUDE_PROJECT_DIR`（移植 afa `223b0b5f3`）。
- **升级时同一模板 hook 只保留一条注册**：`install.sh` 的 `merge_settings` 以「事件 + 脚本 + 参数」识别模板 hook；目标 `settings.json` 里形如 `python3 "<任意前缀>/.claude/hooks/<x>.py"[ 参数]`、身份与某条模板 hook 相同但命令串不同的注册，升级时删除，只留模板当前写法一条。不是这种形态的命令（`sh -c` 包装、指向 `.claude/hooks/` 之外的脚本）原样保留。README 对应措辞同步。
- **常驻索引总量提醒线 28 KB → 16 KB**：`memory-lint.py` 的 `INDEX_BUDGET` 与 `claudemd-standard.md` §12 预算表同步；索引单行阈值（400 B / 700 B）不动。

## Capabilities

### New Capabilities
- `hook-launch-root`: 模板 hook 的注册命令与分级提醒不依赖会话启动目录；安装器升级时同一模板 hook 只保留一条注册。
- `memory-index-integrity`: 常驻索引总量提醒线取 16 KB，规范预算表与门禁常量一致（沿用 memory-lint change 的能力名，新增一条要求）。

### Modified Capabilities
（无：仓库尚无 `openspec/specs/` 主规格）

## Impact

- **模板**：`template/.claude/hooks/hooks.json`、`intent-reminder.py`、`memory-lint.py`，`template/.claude/claudemd-standard.md`。
- **安装器**：`install.sh` 的 `merge_settings`；`README.md` 第 135 行「hooks 按命令去重合并」措辞。
- **测试**：`tests/test_install.py`（`V2_HOOKS` 钉着旧写法，改为从模板读）、`tests/test_memory_lint.py`（钉着 `28 * 1024` 与 19 KB 样本），新增 `tests/test_hook_launch_root.py`、`tests/test_intent_reminder_root.py`。
- **下游行为变化**：已安装项目升级后，模板 hook 的自定义前缀写法会被换成模板写法（命令形态见上，`sh -c` 等其他形态不动）；`MEMORY.md` 在 16–28 KB 之间的项目开始收到 warn（不阻断）。
- **下游跟进**：合入后 afa 跑 `install.sh --upgrade` 并另提 MR，预期 `settings.json` 每个 hook 一条、`hook_paths_test.py` 转绿。
