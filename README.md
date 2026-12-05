# intent-driven-workflow

> 把 [intent-driven OpenSpec 工作流](https://intent-driven.dev/) 适配到 Claude Code，并叠加 TDD 实现纪律、PR 自审闭环、CLAUDE.md 知识同步/蒸馏三层增强。
>
> 这是 Workflow 引擎版（飞行由 Claude Code 的 Workflow 工具调度，不需要插件）；Mod 版（flight 插件）在 [akarizo/intent-driven-claude-code](https://github.com/akarizo/intent-driven-claude-code)，两者的关系见[与 Mod 版的关系](#与-mod-版的关系)。

```
proposal → specs → design → adr → tasks   ┐
                                          │  规划阶段（不写代码）
                                          ▼
                                    /opsx-explore
                                          │  (暂不清楚问题从探索开始，你的理解如果伴随不确定，推荐大多数时候从这开始)
                                    /opsx-propose
                                          │  开始编写spec，会提供spec.html给你查看
                                    /opsx-apply
                                          │  飞行流程：切片(slices.json) → wave 并行 → 门禁 → 评审离路径
                                          ▼
                                  /claudemd-commit
                                          │  沉淀本轮知识（预算中性：加一减一）
                                          ▼
                                       /pr-ship
                                          │  端到端送出 + 干净 subagent 自审
                                          ▼
                                  /opsx-verify
                                          │  三维一致性 + TDD/BDD 纪律检查
                                          ▼
                                  /opsx-archive
                                          │  推荐回到main分支再处理归档
                                          ▼
                              （累积几轮后） /claudemd-distill
                                          ▼  彻底压缩所有 CLAUDE.md
```

---

## 设计哲学

**Intent-driven = 先把意图想清楚再动代码**。每个变更先用 5 个 markdown artifact 把「为什么 / 做什么 / 怎么做 / 不可逆决策 / 实现步骤」沉淀下来，然后才进入实现循环。所有 artifact 都是带版本的纯 Markdown，与 git 协作天然契合。

上游 [intent-driven-template](https://github.com/intent-driven-dev/intent-driven-template) 是为 OpenCode 设计的，本仓库做了三件事：

1. **把命令、技能、schema 适配到 Claude Code**（`.claude/commands/` 与 `.claude/skills/`）+ 一键 `install.sh`
2. **把 [obra/superpowers](https://github.com/obra/superpowers) 的 TDD skill 中文化移植进来**，并叠加 BDD Given/When/Then 单测注释规范——见 `.claude/skills/test-driven-development/`
3. **新增命令补齐变更全周期**：`/pr-ship`（送出 + 自审）/ `/claudemd-commit`（预算中性沉淀）/ `/claudemd-distill`（蒸馏）+ `claudemd-lint`（机械门禁）

---

## 前置依赖

| 工具 | 版本 | 安装 |
| --- | --- | --- |
| [Claude Code](https://claude.com/claude-code) | 最新即可 | 官方 CLI / Desktop / Web / IDE 任一即可 |
| Node.js | ≥ 18 | nvm / fnm / volta / brew |
| OpenSpec CLI | ≥ 1.3 | `npm install -g @fission-ai/openspec`（或 pnpm / bun add 全局） |
| [`gh`](https://cli.github.com/) 或 [`glab`](https://gitlab.com/gitlab-org/cli) | 最新 | `/pr-ship` 命令需要，按你的远端平台二选一 |

可选：[Superpowers](https://github.com/obra/superpowers) 已被自动 reuse（若你 `~/.claude` 装过）。

---

## 一键安装

### 方式 A：克隆后运行（推荐 — 可审计）

```bash
git clone https://github.com/akarizo/intent-driven-workflow.git /tmp/idt
/tmp/idt/install.sh ~/path/to/your-project
```

### 方式 B：curl 一行（极简）

```bash
curl -fsSL https://raw.githubusercontent.com/akarizo/intent-driven-workflow/main/install.sh \
  | bash -s -- ~/path/to/your-project
```

> Fork 后把 `akarizo` 替换成你的 GitHub 用户名；也可以通过 `IDT_REPO_URL` 环境变量覆盖。

`TARGET_DIR` 缺省 `pwd`，所以也可以：

```bash
cd ~/your-project
curl -fsSL https://raw.githubusercontent.com/akarizo/intent-driven-workflow/main/install.sh | bash
```

安装器**幂等**：重复运行已存在的文件全部 `[skip]`，CLAUDE.md 通过 `<!-- intent-driven:begin -->` marker 跳过追加。**默认模式只增不改，绝不覆盖你的文件。**

### 安装指定版本

`IDT_BRANCH` 可以填分支或 tag（先按分支找，再按 tag 找）；脚本下载对应归档后，交给归档自带的 `install.sh` 执行，装上的就是那个版本自己的安装逻辑与模板。

```bash
# 管道写法：脚本始终取 main 上的 install.sh，版本由 IDT_BRANCH 指定
curl -fsSL https://raw.githubusercontent.com/akarizo/intent-driven-workflow/main/install.sh | IDT_BRANCH=stable-v2.0 bash -s -- ~/path/to/your-project

# 克隆写法：直接 clone 对应 tag 后本地运行
git clone --depth 1 --branch stable-v2.0 https://github.com/akarizo/intent-driven-workflow.git /tmp/idt
/tmp/idt/install.sh ~/path/to/your-project
```

可用 tag 去 GitHub 仓库的 Tags 页查，或运行 `git ls-remote --tags https://github.com/akarizo/intent-driven-workflow`。目前有：

| tag | 对应 | 内容 |
| --- | --- | --- |
| `stable-v2.0` | 原仓 PR #34（`49533dd`） | 飞行模式 apply：切片 + Workflow 并行 + `slice-gate.py` 机械门禁 + 评审离关键路径 + 模型按角色显式路由；起飞批准由 `takeoff-gate.py` 校验会话转录里的人类消息 |
| `stable-v1.0` | 原仓 PR #19（`4c00ac6`） | 飞行模式之前：`/opsx-apply` 逐 task 派 `code-reviewer` 守门，或串行执行 |

main 在 `stable-v2.0` 之上摘入了原仓 #35–#60 里不依赖插件的通用修复：引擎抛错重派与执行体一律隔离、G7 按实际运行结果判、全量测试按基线逐条差分、`/pr-ship` 预合并检查按 `merge-tree` 退出码判断、安装器保留 `settings.json` 并只下发种子等。

> ⚠ 不要从 tag 路径（`raw.githubusercontent.com/.../<tag>/install.sh`）取脚本走管道：`stable-v2.0` 及更早的脚本不认 tag，且缺省从原仓 `akarizo/intent-driven-claude-code` 下载，装上的是 Mod 版的 main。始终用本仓 main 上的 `install.sh` 加 `IDT_BRANCH`。
>
> ⚠ 不支持用 `--upgrade` 把已装新版的项目降级到老版本：新版多出的文件不会被删除，`settings.json` 里已合入的 hooks 也会保留。老 tag 的安装器还带着当时的缺陷：`--upgrade` 会用模板覆盖你的 `.claude/settings.json`，并把本库自己的 change 与 ADR 草稿拷进 `openspec/`。

### 一键更新（已装项目）

默认安装是「只增不改」，**重复跑 `install.sh` 不会更新已装的 skill / 命令 / schema**。库演进后给老项目推更新，加 `--upgrade` 即可（三种形态任选其一）：

```bash
# 方式 A：克隆后运行（推荐 — 可审计）
git clone https://github.com/akarizo/intent-driven-workflow.git /tmp/idt
/tmp/idt/install.sh --upgrade ~/path/to/your-project

# 方式 B：curl 一行
curl -fsSL https://raw.githubusercontent.com/akarizo/intent-driven-workflow/main/install.sh \
  | bash -s -- --upgrade ~/path/to/your-project

# 方式 C：进到项目目录里就地更新（TARGET 缺省 pwd）
cd ~/your-project
curl -fsSL https://raw.githubusercontent.com/akarizo/intent-driven-workflow/main/install.sh | bash -s -- --upgrade
```

`--upgrade` 的边界很清楚：

- **刷新（库自有）**：`.claude/commands/`、`.claude/skills/`、`openspec/schemas/`，并刷新 CLAUDE.md 的 `intent-driven` marker 段。
- **保留（用户数据）**：`openspec/changes`、`openspec/specs`、`openspec/adr/*.md`、`openspec/superpower`、`openspec/config.yaml`、ADR 风格 `preferences.md`、`.claude/settings.json`（只补模板里你缺失的顶层键；hooks 按命令补入并归一：同一事件下，同一模板脚本加参数的 `python3 "<前缀>/.claude/hooks/<脚本>.py"` 注册只保留模板当前写法一条，其他形态的命令原样保留）、以及 CLAUDE.md marker 段以外的正文。
- **一次性迁移**：把旧版散落在项目根的 `adr/*.md` 自动搬进 `openspec/adr/` 并删空根 `adr/`（同名冲突会跳过并提示人工核对）。
- **只提示、不代删**：与本库开发工件同名的 `openspec/changes/*`、`openspec/adr/*`（多半是旧版安装器误拷）会被列出，由你确认后手动删除。
- **选测声明（新装与升级都做）**：安装器调用模板自带的 `slice-gate.py scope-seed`——已有 `openspec/gate-scope.json` 保留并打印；没有历史 change 或历史 `gate.test` 全是可识别的普通测试命令 → 种 `{"builtin": true}`；否则不种，醒目提示本仓库自带选测、须实现只算范围的命令并写 `{"cmd": ...}`（在此之前新 change 的 lint 判「未声明选测范围」）；没有 python3 只打印手动声明指引。
- **进行中的 change**：`slices.json` 现在必须显式写 `gate.test`（`slice-gate.py lint` 会拦），没写的补上再起飞。

> `--upgrade` 会覆盖 `.claude/` 下的库文件，所以**别在 `.claude/skills/` 里直接改库代码**——你的个性化应放在项目自己的文件里。

---

## 与 Mod 版的关系

两个仓库从同一份 `stable-v2.0` 分开维护：

- **本仓（Workflow 版）**：飞行由 Claude Code 的 Workflow 工具调度（`.claude/workflows/opsx-apply.js`），起飞批准 = 你自己发出的 `/opsx-apply`（或会话 `/goal` 生效期间的持续授权；`takeoff-gate.py` 在会话转录里核验），不需要任何插件。
- **Mod 版**：[akarizo/intent-driven-claude-code](https://github.com/akarizo/intent-driven-claude-code)，飞行由 flight 插件的状态机执行（批准带、账本、能力包络、无人值守等）。
- 两边的通用修复按需互相摘取，PR 里写明来源提交。

**从 Mod 版切换过来**（在项目根执行）：

```bash
# 1. 卸载 flight 插件与它的 marketplace（插件仍启用时会接管 /opsx-apply）
claude plugin uninstall flight@intent-driven -s project
claude plugin marketplace remove intent-driven --scope project

# 2. 用本仓的安装器升级
curl -fsSL https://raw.githubusercontent.com/akarizo/intent-driven-workflow/main/install.sh | bash -s -- --upgrade
```

然后按安装器的提示手动删除 Mod 版遗留文件（如 `.claude/hooks/ledger.py`、`.claude/hooks/plan_fp.py`），重开 Claude Code 会话。安装器检测到插件仍启用时也会打印上面两条卸载命令，但不会代你执行。

---

## 它装了什么

安装到目标项目根的内容：

```
your-project/
├── .claude/
│   ├── commands/       # 18 个 slash 命令（见下方）
│   ├── skills/         # 16 个 skill + 1 个 legacy（见下方）
│   ├── agents/         # 4 个 agent：slice-executor / slice-executor-large / integrator / code-reviewer（见下方）
│   ├── workflows/      # opsx-apply.js：飞行流程的命名 Workflow 调度器
│   ├── hooks/          # 分级门禁 intent-gate.py + 飞行门禁 slice-gate.py 等 + 提醒 intent-reminder.py + hooks.json 片段（需 python3）
│   ├── settings.json   # 合并注入上述 hooks（已存在则只并 hooks 节，保留你其余配置）
│   ├── claudemd-standard.md   # CLAUDE.md 层级规范（sync/distill 硬约束基线）
│   └── flight-runner-contract.md   # 运行器契约：包装脚本转发的变量、检查读的测试结果文件
├── openspec/
│   ├── config.yaml     # schema: intent-driven + 4 条 rules
│   ├── gate-scope.json # 选测声明：scope-seed 按历史 gate.test 判定是否代种 {"builtin": true}
│   ├── schemas/intent-driven/   # 离线 schema 副本
│   ├── adr/.gitkeep    # ADR 落地点（分支上 DRAFT-*.md，合并时定号 NNNN-*.md，不可改 / supersede）
│   └── superpower/.gitkeep      # 探索 / 头脑风暴设计稿落点
└── CLAUDE.md           # 追加一段「Intent-Driven 工作流」中文 snippet
                         # （已存在则用 marker 块幂等追加；不存在则新建）
```

不写：`~/.claude`、系统配置、全局 settings。所有改动严格限定在目标项目根——含合并**项目级** `.claude/settings.json` 的 hooks 节（保留你其余配置）。

---

## 分级门禁 · mini 跳过 / 中级+ 强制

不是所有改动都值得 5 工件。安装器注入两个 hook（需 python3），把「该不该走工作流」从自觉变成强制：

- **PreToolUse 门禁**（`intent-gate.py`）：拦 `Write|Edit`。改**源码或通用配置（`json`/`yaml`/IaC/schema）**时，除非 ① 当前有进行中的 change（`tasks.md` 仍有未勾选项），② 或先用 `/opsx-mini` 声明过 mini，否则**直接拒绝**并提示先 `/opsx-propose`。文档 / `openspec/` / `.claude/` / `docs/` / lockfile 永远放行。
- **UserPromptSubmit 提醒**（`intent-reminder.py`）：每个任务开头注入分级 rubric，并强调**原生 plan mode 的 markdown plan ≠ 工作流**。

| 任务 | 例子 | 走法 |
| --- | --- | --- |
| **mini**（可跳过） | 文档 / 依赖升级 / 配置值 / 单文件无行为变化 hotfix | 文档配置直接改；源码先 `/opsx-mini "<理由+范围>"` 留痕（24h、限 scope） |
| **中级+**（强制） | 新 capability / 改公共契约·数据投影 / 跨模块 / 架构决策 | `/opsx-propose` 建五工件 → `/opsx-apply` |

> 设计原则：**门禁不替你分级，它逼分级变成显式、留痕的动作**——mini 被允许但必须「被命名」，中级+ 因别无他路而自然汇入工作流。详见 [`docs/WORKFLOW_zh.md`](docs/WORKFLOW_zh.md)。

---

## 完整工作流（变更全周期）

一个典型变更从想法到归档要经过 8 个阶段，每个阶段对应至少一个 slash 命令：

### 阶段 1 · 规划（写 markdown，不写代码）

5-artifact 链：`proposal → specs → design → adr → tasks`

| 阶段 | 关注点 | 推荐命令 |
| --- | --- | --- |
| proposal | _为什么_ 要做这次变更（背景 / 价值 / 范围） | `/opsx-new` 或 `/opsx-propose` |
| specs | _做什么_（Gherkin 接受标准 + 行为契约） | `/opsx-continue`（gherkin-authoring skill 接管） |
| design | _怎么做_（结构 / 数据流 / 关键算法 / 备选方案） | `/opsx-continue` |
| adr | 不可逆架构决策 → 分支上写 `openspec/adr/DRAFT-*.md`（合并时定号 `NNNN-*.md`）后**不可改**，需变更则 supersede；防并行分支撞号 | `/opsx-continue`（architectural-decision-records skill 接管） |
| tasks | 按怎样的步骤实现（checkbox 列表） | `/opsx-continue` |

不想分阶段思考？`/opsx-propose <name>` 一次性把 5 个 artifact 全生成出来。

**意图审批面板**：propose / continue 每完成一个工件后会自动重渲 `openspec/changes/<change>/spec.html` —— 单文件含 Mermaid 与必要原型，双击浏览器一屏审批意图。手动重渲：`/spec-html <change>`。

**Worktree 隔离**：每个 change 从 `/opsx-propose` 起就在自己的独立 worktree（`.worktrees/<change>/`，分支 `worktree-<change>`）里进行 —— 5 工件 + `spec.html` + 实现代码全落这一间 worktree，主仓库工作区（`main`）随时干净、并行推进多个 change 互不踩踏。粒度是**每 change 一间**（不是每 task），change 内逐 task 在同一间累积。权威纪律见 `openspec-git-discipline` skill 的 Worktree Isolation 节；`.worktrees/` 由安装器自动加入 `.gitignore`。

### 阶段 2 · 实现（飞行模式）

`/opsx-apply <name>` 默认走**飞行模式**，零执行模式问询——tasks 阶段已把实现拆成 `slices.json` 里的切片（`owns` / `deps` / `verify` / `scenarios`），apply 只是把这份计划跑起来：

```
slice-gate.py lint（校验 slices.json）→ 算 wave
  → 起命名 Workflow（.claude/workflows/opsx-apply.js，useAgentTypes 按 wave 并行派 slice-executor）
    Workflow 不可用（未开通 / disableWorkflows）→ 回退：主会话按同一 waves 用 Agent 工具并行派发，语义一致
  同 wave 内每个切片：slice-executor 走 TDD 实现（只写 owns 内文件）→ 收尾跑 slice-gate.py gate
    → 门禁红重试一次，仍红则该切片 blocked、其余切片照常推进
    → 门禁绿的切片立即离路径起 code-reviewer（不阻塞下一 wave 开工）
  全部 wave 完成 → 汇总 CRITICAL/HIGH 一次批量修复 → slice-gate.py final（全量测试 + 全部 scenario 转 pass）
  → session-decompose.py 收口分解（各 agent 实际模型）→ timeline.py report 打印飞行记录（批准→PR 用时 / 门禁红次数 / 每切片用时）
  → 转 /pr-ship
```

**含 submodule 的仓库**同样走飞行模式，机制见 `openspec-git-discipline` skill 的 Submodule 小节。

**机械门禁**（`slice-gate.py`，零 token 判定）：

| 阶段 | 检查 |
| --- | --- |
| `lint` | 切片数 1–9、DAG 深度 ≤ 3、同 wave `owns` 不相交、每片 `verify` 必填 |
| `gate`（每切片收尾） | G1 `verify` 通过 / G2 lint·typecheck / G3 源码改动必配对测试 / G4 GWT 三段注释 / G5 RED 先于 GREEN 留痕 / G6 只写 `owns` 内文件 / G7 scenario 测试已映射且不再 xfail/skip |
| `final`（全部切片完成） | 全量 test/lint/typecheck + 全部 scenario 状态 + 检查 final（G9） |

**成对检查（`gate.checks`）**：仓库自定义的检查，每项 `{name, baseline, final, timeout_sec}`，写在 `slices.json` 的 `gate` 里。
- **时机**：`baseline` 在全量 / lint / verify 之后运行各检查的 `baseline` 命令（为 null 不跑），红即基线红；代码树没变时按与 lint 相同的条件沿用上次结果 · `final` 在 G7 绿时、全量之后运行各检查的 `final` 命令，红记 `G9 check <name>`
- **判定**：`gate.checks` 的检查只看退出码，0 绿、其余红，slice-gate 不解析输出；工作目录是 git toplevel，经 shell 执行；完整输出写 `$GATE_CHECK_DIR/.gate-<phase>.log`，红的提示带末尾 20 行
- **环境变量**：`GATE_PHASE`（`baseline` / `final`）· `GATE_CHANGE`（change 目录名）· `GATE_BASE_COMMIT`（`gate-baseline.json` 的 `commit`）· `GATE_CHECK_DIR`（该检查的共用目录）
- **共用目录**：`<git common dir>/flight-gate-checks/<change>/<name>/`，各 worktree 是同一处，baseline 与 final 借它交接；baseline 实跑前清空重建，final 不清空
- **`timeout_sec`**：可选；到时结束检查所在的整个进程组并判红；不配置不设超时
- **仓库默认检查**：openspec 根目录下的 `gate-checks.json` 列出的每个检查，须抄进本 change 的 `gate.checks`，或在 `gate.checks_skip` 写明理由，由 `slice-gate.py lint` 校验
- **全局守护**：检查可带 `slice` 命令，baseline、每片门禁（`G15 guard`）与每个 wave 合回后都运行，尽早发现切片把全局不变量弄红；细则见契约文档 `.claude/flight-runner-contract.md` 的「全局守护与 wave 集成检查」一节
- **wave 集成检查**：`slice-gate.py wave-check`，每个 wave 合回后跑守护 + 受影响的测试（`G16 wave test`）；没有锚点、估算超过 `gate.wave_test_budget_sec`（缺省 120 秒）或配了分层文件时测试那一半跳过并写明原因；红了工作流当场派跨片修复，修好合回、修不好按红的种类停飞（守护红停后面全部 wave，测试红只停下游）。如实说明：改动波及面大的仓库（例如几乎所有测试都依赖的文件被改）测试那一半会被预算挡下，集成检查只剩守护
- **owns 上限与 `owns_wide`**：每片 `owns` 标准档至多 12 条、大片档至多 30 条；单条通配展开超过 20 个现存文件，要在切片的 `owns_wide` 里为该条写理由
- **重新起飞**：`slice-gate.py landed` 列出已落地的切片（切片 → 门禁行里的 commit），补计划后重新起飞时不再派它们的执行体，评审与集成检查照做

**测试分层（`openspec/test-tiers.json`，可选）**：把测试分成单元层与按模块划分的集成区域，由 `/test-tiers` 实测并经人类批准后生成。
- **形状**：`{"unit": {paths, cmd}, "regions": {NAME: {paths, covers, cmd}}, "slow_allow": {NODEID: {reason, approved}}}`；路径 glob 与 `owns` 同语义，`covers` 写区域测试覆盖的被测源码
- **计划**：`gate.test` 必须等于 `unit.cmd`；`gate.integration` 选本 change 要跑的区域、`gate.integration_skip` 写不跑的理由；`covers` 与切片 `owns` 相交的区域必须表态；scenario 骨架放在单元层或已选区域的 `paths` 里，由 `slice-gate.py lint` 校验
- **门禁**：baseline 只跑单元层（带探针、不走增量）与已选区域；final 对区域逐个差分（`G2 region <NAME>`）；`G10` 慢单测（单元层用例 ≥3 秒，经人类放行 `test-tiers.py allow-slow` 才降为警告）· `G11` 单测不纯（触碰真实文件 / 子进程 / 网络）· `G12` 切片改动的测试文件未归层
- **时间预算**：分层文件可给每层写 `budget`（`case_sec` 单条线 · `total_sec` 总量），放行可带上限 `limit_sec` 与到期日 `expires`（`allow-slow --limit-sec / --expires`）；单元层超线 / 超总量判红（`G10` / `G14`），集成层只对本 change 新增的超线用例判红（`G13`），细则见 `.claude/flight-runner-contract.md` 第 10 节
- **体检与整改**：`test-tiers.py audit` 只读体检（按 R1–R8 列出不合规项与可选去向，不跑测试）、`/test-audit` 按经人类批准的整改稿改到合规，细则见 `.claude/flight-runner-contract.md` 的「测试套件合规标准」一节
- **耗时**：`gate` / `baseline` / `final` 输出 `tier_sec`（单元 / 集成 / 各区域秒数），写进 `summary` 与飞行记录；没有分层文件时以上都不触发，行为不变
- **部件（monorepo / 多语言）**：顶层写 `parts` 即部件形态，每个子项目 × runner 一个部件（`root` · `test_files` · 单元层 · 区域，选择器 `paths` 或 `list`），门禁逐部件运行、逐部件判 G10 / G11，final 恒全量；`gate.test` 写驱动命令 `python3 .claude/hooks/test-tiers.py run unit`。非 pytest 部件经 JUnit（`FLIGHT_JUNIT`）判 G10、经仓库内探针适配器判 G11，适配器须先过 `test-tiers.py canary` 金丝雀自检（库随机出题、亲自核验落盘），自检后按 sha 锁定，改动即 lint 红。简写形态（顶层 `unit` / `regions`）不变

**基线增量复用**：改完计划后重跑 `slice-gate.py baseline` 时，只改了测试文件就复用上次全量、只补跑变了的测试文件；有测到依赖图的锚点时经锚点复用（跨 change 也可，非测试改动按依赖图补跑，带预存红的结论只经此路复用，链长受 `anchor_max_hops` 限制）；同仓全绿的全量跨 change 复用；红基线里有效的测试部分按部件复用；代码树没变时 lint / typecheck 沿用；verify 能从全量 junit 推导时不再单独跑；`--full` 强制全量。

**增量 final**：`gate.test` 是 pytest 时，每次全量运行顺带记录依赖图（以测试文件为单位），并写一条锚点进锚点池 `<git common dir>/flight-anchors/`（各 worktree 共用，只留最新若干条）。
- **增量**：final 默认取可用锚点（命令 / 单元层指纹相同，命令指纹含 `gate.pytest`、依赖图测到、是 HEAD 的祖先），只重跑依赖与改动相交的测试文件、改动里的测试文件、锚点里有失败的与盲文件，其余沿用锚点结论；跑完锚点前移
- **何时全量**：没有可用锚点 · 基线有预存红但缺 `failed_nodes` · `gate.test` 在 pytest 之后带白名单外的选项而 `gate.pytest` 没配或没覆盖它们 · 改动含全局文件（`conftest.py` / `pytest.ini` / `pyproject.toml` / 锁文件等）· 改动含从未被任何用例触及的非 `.py`、非文档文件（声明文件 `gate-scope.json` / `gate-checks.json` 与 `.claude/**` 除外；shell 脚本静态引用到的文件算作触及）；`incremental.full_why` 写明原因
- **分层文件按条目判定**：`test-tiers.json` 只有单元层变了才全量；区域条目变了只让该区域必跑，`slow_allow` 增删只重跑该用例所在的测试文件
- **`--full`**：`slice-gate.py final --full` 强制全量
- **同树沿用**：代码树、计划与各门禁命令都没变且上次 final 绿 → 秒回，不跑任何测试或检查（`incremental.mode` 为 `reused`）
- **`gate.impacted`**：可选；仓库已有选测命令时配上，增量 final 改由它运行
- **选测范围声明（契约 v2）**：openspec 根 `gate-scope.json` 恰含 cmd 或 builtin 之一，另可选 global / blind / inert / anchor_max_hops：`{"builtin": true}`（模板内建选测，只配可识别的 `gate.test`：pytest / `test-tiers.py run unit` / `npm test` / `go test ./...` / `cargo test`）或 `{"cmd": "<只算范围的命令>"}`（仓库自带选测）；`global` 声明 Δ 命中即全量的路径 glob、`blind` 声明每次增量都重跑的测试文件、`anchor_max_hops` 是锚点链上限（缺省 5），计划里的 `gate.scope`（cmd）优先；未声明 → lint 判红，本 change 建立声明时按伪触发项 `scope:undeclared` 写理由；cmd 由 lint 与 preflight 在 git 顶层实跑（300 秒），环境带 `GATE_SCOPE_PLANNED`（计划 owns 清单）/ `GATE_SCOPE_CHANGE`（change 目录），命令往 `GATE_SCOPE_OUT` 写 `{full, triggers, count}`，失败即红；builtin 进程内预测 final 会不会全选，取不到锚点时列待定项；全选时须在 `gate.scope_full_reason` 逐个触发项写理由（键须等于触发项），审批页显示提供方、命令与理由；两字段不进 `plan_sha`
- **开跑前复核**：baseline 开跑前、final 跑任何测试之前都按提供方重算选测范围；final 有未表态的全选触发项、提供方失败或理由在 approve 提交后被改 → `G2 scope` 红、不跑测试；`final --full` 豁免
- **checks 的三个环境变量**：final 运行 `gate.checks` 的 `final` 命令时另注入 `GATE_FINAL_MODE`（`incremental` / `full`）· `GATE_DELTA_FILE`（改动清单文件，每行一个仓库相对路径）· `GATE_ANCHOR_COMMIT`（锚点 commit，无锚点为空串）；`gate.impacted` 同样拿到

**TDD 仍是硬约束**（详见 `.claude/skills/test-driven-development/SKILL.md`）：

```
RED → 验证 RED → GREEN → 验证 GREEN → REFACTOR
```

- **铁律**：没有先失败过的测试，就没有生产代码
- **GWT 注释先于代码**：测试函数体首行是 `// Given:`（Python 用 `#`）、`When:`、`Then:` 三段中文注释，之后才是 setup / mock / 被测调用 / 断言
- 一个测试只触发一个被测动作（When 块单一）
- 测试运行由 hook 留痕（`evidence.log`），**不接受自述**；反模式（mock 滥用、生产类塞测试方法、不懂依赖就 mock、不完整 mock、测试事后补救）在 `testing-anti-patterns.md` 列出
- **切片留痕与临时 worktree 回收**：切片执行体的测试留痕先写 `<git common dir>/flight-evidence/<change>/<切片>.log`，integrator 记录门禁结论时并进分支上的 `evidence.log`；`slice-gate.py merge` 合回后回收提交已合回、没有其他未提交内容的切片临时 worktree，收不掉的留着并在 `warnings` 里说明；`/opsx-apply` 收口再跑 `slice-gate.py reap` 回收本次飞行的临时 worktree（已落地的直接删，作废尝试先归档到 `refs/flight/<change>/attic/` 再删，锁定的不碰）；存量走 `/clean-after-merged`，它现在会认出 `landed`（已合进另一个本地分支）与 `dead-attempt`（已落地 / 已归档 change 的作废尝试）

#### 运行器契约

项目侧接入飞行门禁测试运行的唯一依据是 `.claude/flight-runner-contract.md`（随模板下发）：
- **包装脚本**：会重建子进程环境的 `gate.test` 包装脚本须让被测进程 `PYTHONPATH` 以 `$FLIGHT_PLUGIN_PATH` 开头、把 `$FLIGHT_PYTEST_ARGS` 按 shell 拆词传给 pytest，并用 `$GATE_CHANGE` 取 change 名；直接调 pytest 的项目零改动
- **测试结果交接**：final 运行检查时注入 `GATE_TEST_RESULT`（本次 final 的逐用例结局、`mode` / `inherited` / `complete`），检查不必自己重跑测试
- **易变变量**：`FLIGHT_` 与 `GATE_` 前缀的变量每次运行都变，项目缓存键须剔除，建议改用白名单
- **依赖图未测**：基线按 `not-pytest` / `plugins-dropped` / `plugin-import-failed` / `incomplete` 四类给出原因与修法；未测须表态：选测复核多出伪触发项 `runner:deps-unmeasured`，须修运行器、配 `gate.impacted` 或在 `gate.scope_full_reason` 为它写理由；`flight-doctor.py forecast` 起飞前预告测试成本（只预告，不阻断），`cost` 收口归因每次全量，`doctor` 由 `install.sh --upgrade` 结束时体检
- **全机测试锁**：baseline / final / `test-tiers.py run` 持独占锁、切片 gate 持共享锁，同一台机器上别的全量在跑时会排队（`FLIGHT_LOCK=off` 关闭，CI 容器已隔离时用）；门禁之外的测试运行用 `flight-lock.py run` 一起排队，细则见 `.claude/flight-runner-contract.md` 第 8 节
- **测试账本**：baseline / final 每次跑测试都留一份逐用例账本（结局 · 耗时 · 层，不进仓库），收口打印测试变更（新增 · 删除 · 变慢 · 各层前后，进 PR 正文「## 测试变更」），只报告不判红；`flight-doctor.py doctor` 的 `[tests]` 段可看，细则见 `.claude/flight-runner-contract.md` 第 9 节

#### Workflow 前置条件

飞行流程默认由 Claude Code 的**命名 Workflow**调度：

- 需要**付费计划**；**Pro 计划要在 `/config` 里手动打开 Workflow**
- 把 `slice-gate.py` 与项目测试命令加进 `.claude/settings.json` 的 allow 规则，否则每个切片起步都会被权限提示打断并行
- Workflow 不可用（未开通 / `disableWorkflows`）时自动回退为主会话 `Agent` 并行派发，语义一致

#### 模型路由（按派发用途显式声明，配置驱动，铁律）

执行层每个派发点读 `openspec/model-routing.json` 的一个「组.键」，值为 `{model, effort}`；文件缺失或缺键走内建默认。安装与升级时 `model-routing.py init` 种下完整文件（11 键、每键带 `desc`），只补缺、不改已有值；内建默认以后变了，已写进文件的值不跟着变。model 只写模型名（`opus|sonnet|haiku|fable`），禁 `main` / `inherit`；规划期组（propose / explore / new / continue / mini）不进配置，规划期产出只来自主会话或 fork。

| 键 | 派发点 | 内建默认 |
| --- | --- | --- |
| `flight.executor` | slice-executor（实现） | opus · high |
| `flight.executor-large` | slice-executor-large（大片档） | opus · high |
| `flight.fixer` | 修复派发（`fix` / `fix:w<i>`） | opus · high |
| `flight.reviewer` | code-reviewer（切片评审 / 复核） | opus · high |
| `flight.integrator` | integrator / final-gate | sonnet · low |
| `ship.reviewer` | `/pr-ship` 评审 | opus · high |
| `ship.followup` | `/pr-ship` 修复后复核 | opus · high |
| `archive.sync` | archive 同步 spec | sonnet · low |
| `claudemd.evidence` | claudemd-standardize 取证 | sonnet · low |
| `bulk.apply` | bulk-apply 执行体 | opus · medium |
| `cleanup.runner` | `/clean-after-merged`（`context: fork` 子 agent，不继承对话） | sonnet · low |

渲染 / 分解 / 时间线是零 token 脚本，不用模型。本仓库的 `template/openspec/model-routing.json` 把 `flight.executor`（与 `flight.executor-large`）设为 opus · medium。

`cleanup.runner` 写在 `/clean-after-merged` 的 frontmatter 里，由 `model-routing.py frontmatter` 按配置渲染：安装与升级时自动运行；改了配置后在仓库根手动运行一次；`--check` 只检查漂移、不写。`flight-doctor.py doctor` 的 `[routing]` 段也会报漂移（`install.sh --upgrade` 结束时自动体检）。主会话里运行的命令一律不写 `model`，因为 frontmatter 换模型会让那一轮整段不命中缓存。

`.claude/hooks/model-routing.py` 五个子命令：`show` 列出生效值与来源；`pin --change-dir` 在规划期把 flight / ship 两组 7 个键钉进 `slices.json` 顶层 `routing`（之后再改，起飞批准自动过期）；`resolve --change-dir` 起飞时读取钉住的路由；`get <组.键>` 供 `/pr-ship`、archive 等非飞行派发点现取；`frontmatter [--check]` 把 fork 命令的路由写进其 frontmatter。`resolve` 在 routing 未钉 / 不合法，或 `CLAUDE_CODE_EFFORT_LEVEL` / `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` 非空（会覆盖派发时传入的 model / effort）时 exit 3 停飞并点名原因。

解析顺序自 Claude Code v2.1.251 起为「调用参数 > frontmatter > `CLAUDE_CODE_SUBAGENT_MODEL` > 主会话」，env 只是默认值。`/opsx-apply` 把路由表以 `args.models` 显式传给工作流，脚本缺参即拒绝起飞；收口飞行记录打印各 agent 实际模型与路由表对账——2026-09-10 的自举 wave 3 就是因为回退路径没显式传 `model`，九个 agent 全落到了 Sonnet。

路由不靠模型自述：起飞由 `model-routing.py resolve` 读取钉住的 `slices.json.routing`，**判不出不起飞**（未钉先跑 `pin`，再由人重新批准）；收口 `session-decompose.py --expect-models` + `--expect-efforts` 机械对账各 agent 实际模型与 effort，不符即非 0，按 draft PR 处置。同日两次实测补充：起飞时模型自己宣告 `fable` 而主模型其实是 Opus；`/opsx-propose` 产出工件后未经人类批准就直冲 `/opsx-apply` 没有停——两处都是"自述式判定"的必然结果，故改为脚本判定。

**两处人类审批不可省**：第一处是**起飞批准**——`.claude/hooks/takeoff-gate.py` 校验会话转录里的**人类消息证据**与新鲜度（会话 `/goal` 生效期间视作人类持续授权、豁免新鲜度；人类在模型工作中途插话也算人类消息；PreToolUse hook 注册在 `Workflow|Agent|Task` 上拦未获批准的飞行派发——**它对 `Workflow` 工具是否触发尚未实测**，未触发时由 `/opsx-apply` step 0 的显式自检兜底，exit 3 = 没有批准 / 批准过期），模型自证无效；第二处是 PR review。

> 想用旧的逐 task 阻断式守门？`/opsx-apply --gate=per-task` 走 legacy 路径，见下文「Legacy 模式」。

### 阶段 3 · 知识沉淀（PR 前）

`/claudemd-commit` 把本轮变更**预算中性**地沉淀进记忆层 —— 加一行必须减一行，加法与减法在同一个动作里。`/pr-ship` 的 step 2b 已内置这一步（记忆层沉淀，自动，不问询），单独运行 `/claudemd-commit` 用于 PR 之外的场合。**自动录入**：通过四问与预算闸的条目直接写入并逐条报告，**较大差异才对齐**（单独运行时逐条问询；被 `/pr-ship` 调用时不落盘，列进 PR 正文等你裁决）。候选来源：

- 应追加的新约定 / skill / convention
- 应废弃的旧条目
- 待沉淀的隐性知识（口头给过但未落地的反馈）—— 这类最有价值，是唯一从代码推导不出来的
- **E 类 · 反复错误**：同一错误本轮**至少 2 次**且每次都有证据指针（门禁红记录 / review finding / fix commit / 用户原话纠正）才入选；只出现 1 次或给不出证据的进 backlog

每条先过**准入四问**（会命中吗 / 不写会错吗 / 错了会静默吗 / 能写成测试吗），再按**分流表**定载体：每会话必命中 → CLAUDE.md；**只是省重新查证的时间 → `memory/`**；只治理某片目录 → `.claude/rules/*.md` + `paths:`；多步流程 → skill；可断言 → 测试。「重要」不等于「该常驻」。

**CLAUDE.md ↔ memory 的分界**：不知道它会**做错事** → CLAUDE.md（约束）；不知道它只是**多花时间** → memory（发现）。memory 不是免费仓库——写一条就给所有会话永久加一行常驻索引，**未来 10 次会话用不到 1 次的别写**。已完结条目下沉到 `index-*.md` 二级索引即可退出常驻层（`index-` 是硬约定，`memory-lint` 靠它递归识别）。

monorepo 时按目录就近原则（LCA）归位。收尾必须 `claudemd-lint` 与 `memory-lint` 全绿：

```bash
python3 .claude/hooks/memory-lint.py          # 全量检查本项目的 memory
python3 .claude/hooks/memory-lint.py --hook   # PostToolUse 用，读 stdin payload
```

> ⚠ 前身 `/claudemd-sync` 已废除：它明写「不压缩、宁可冗余」且每轮跑，而减法挂在更慢的 distill 上 —— 结构上是**有齿无掣子的棘轮**，必然单调增长。

### 阶段 4 · 送出 + 自审（PR/MR 闭环）

`/pr-ship` 端到端：

```
预检 gh/glab → 梳理变更 → 记忆层沉淀（自动，较大差异列进 PR 正文）→ 必要时 commit → 预合并冲突检查
  → push → 起 PR/MR 标题正文 → 创建 PR/MR
  → 读 gate-report.md + evidence.log 作为评审输入 → 起【干净的】code-reviewer subagent 评审（不重跑测试）
  → 报告作为评论入库（签名必带）
  → CRITICAL/HIGH 自动修复 → 落地补丁到同 PR → 至多 2 轮增量复核（mode=follow-up，只审修复补丁）
```

关键设计：
- subagent **不带主会话上下文**，避免「我审我自己」的 confirmation bias
- 不代用户 `gh/glab auth login`、不代用户 merge —— 高风险动作只输出命令给用户在终端跑
- 评论必带签名 `— reviewed by Claude Code (code-reviewer subagent), <date>`，避免 PR 阅读者误以为是人类 reviewer

### 阶段 5 · 验收（合并前）

`/opsx-verify <name>` 做三维一致性检查 + TDD/BDD 纪律检查：

| 维度 | 检查 |
| --- | --- |
| Completeness | tasks checkbox 全勾 / 每个 requirement 都有实现 |
| Correctness | requirement → 代码映射 / scenario 覆盖 |
| **Test Discipline (TDD/BDD)** | 飞行模式：读 `gate-report.md` + `evidence.log`，确认全部切片门禁绿、scenario 已从 xfail 转 pass，不重复抽查（门禁已按 G4/G5 挡过）；legacy `--gate=per-task` 走逐 task 守门分流（见「Legacy 模式」） |
| Coherence | design 决策被遵循 / 代码风格一致 |

违反 TDD 纪律记 **CRITICAL**，阻止归档。

### 阶段 6 · 合并后清理

PR 被人类合并后跑 `/clean-after-merged [target-branch]`：先 `--ff-only` 同步 target，再由 `merged-cleanup.py` 判定每个 worktree / 分支 / 飞行快照是否已合并。**safe 档自动执行**（删已合并 worktree、`branch -d`、删 `refs/flight/*`），**manual 档只打印命令交你**（squash 合并需 `-D`、子仓提交未推送、有未提交改动、远端分支 `push --delete` 等）。显式运行本命令即授权 safe 档（铁律 6 例外）；脚本不可用时回退为只 fetch + ff 同步、不自动删除任何东西。

### 阶段 7 · 归档

`/opsx-archive <name>` 把变更标记为已完成。前置：**implementation 必须已合回 main**（git 纪律由 openspec-git-discipline skill 守护）。

### 阶段 8 · 知识收敛（累积几轮后）

`/claudemd-distill` 对所有 CLAUDE.md 做彻底压缩 = 蒸馏：

- 🟥 **必留**：硬约束、领域知识、隐性知识
- 🟧 **指针化**：已落到 skill/ADR/spec 的，留摘要 + 指针，删展开
- 🟨 **合并**：相似条目 → 表格行 / 一句话
- 🟦 **删除**：过时 / 已自解释 / 噪音

**永不删除**：snippet 注入段、git 纪律、ADR 不可改、TDD/GWT 等硬约束。**永不破坏** `<!-- intent-driven:begin --> ... :end -->` marker。

---

## Legacy 模式：逐 task 守门（`--gate=per-task`）

飞行模式是默认。`/opsx-apply <name> --gate=per-task` 仍可选回旧的**逐 task 阻断式守门**——每个 task 派 fresh 实现 subagent 走完 TDD，紧接着派 `code-reviewer` 守门（CRITICAL/HIGH 阻断），过了才勾 checkbox，靠 **review 水位线**（`review-log.md`）记已审区间避免重复审同一段代码：

| 守门点 | 评审模式 | diff 范围 | 动作 |
| --- | --- | --- | --- |
| 逐 task 守门 | `full` | 单 task 净 diff | CRITICAL/HIGH 挡 checkbox；通过则推进水位线并登记 deferred |
| 阻断回灌复核 | `follow-up` | 只有那个 `fix:` commit | 逐条核对 finding 闭环，不重审整个 task |
| 整合审 | `integration` | change 累计 diff | 全部 task 完成后跑一次，只报跨 task / 整体一致性 |

**为什么不再是默认**：2026-09-10 对 5 个跑该模式的会话做归因，每 task 链路 22–106 min，子 agent 时间里 review + fix 占 64–80%（真正实现只占 20–36%），主会话上下文峰值 619–847k。承载 skill 移到 `.claude/skills/legacy/openspec-subagent-apply-change/`，逻辑不变，只是从推荐路径降级为显式选项。

---

## 18 个 slash 命令

按命名空间分组。

### `/opsx-*`（OpenSpec 工作流，10 个）

| 命令 | 一句话 |
| --- | --- |
| `/opsx-new <name>` | 创建变更，停在第一个 artifact 模板等用户确认 |
| `/opsx-propose <name>` | 一次性生成 apply 所需的全部 artifacts，**自动渲染 spec.html** |
| `/opsx-continue [name]` | 推进下一个 artifact，**自动刷新 spec.html** |
| `/opsx-explore [topic]` | 探索模式：只思考、不实现 |
| `/opsx-apply [name]` | 飞行模式：按 `slices.json` wave 并行 + 机械门禁 + 评审离路径，零问询；`--gate=per-task` 走 legacy 逐 task 守门 |
| `/opsx-verify [name]` | 三维一致性 + TDD/BDD 纪律检查 |
| `/opsx-archive [name]` | 归档已完成变更（要求 implementation 已合回 main） |
| `/opsx-sync [name]` | delta specs 合入主 specs |
| `/opsx-bulk-apply` | 多变更并行 worktree 实现 |
| `/opsx-mini "<理由+范围>" \| --done` | 声明 mini 任务，留痕 `.mini-active` 让分级门禁放行其源码（命令本身即逻辑，无同名 skill） |

### `/claudemd-*`（CLAUDE.md 知识维护，3 个 + 1 个门禁）

| 工具 | 时机 | 模式 |
| --- | --- | --- |
| `claudemd-lint` | pre-commit / CI / 每次写入后 | 机械拦截：字节预算 / 单行长度 / 悬空指针 / `@` 误用 |
| `memory-lint` | 每次写入 memory 后 / CLI 全量 | 机械拦截：索引↔文件双向闭合（悬空指针 / 孤儿）· 状态漂移 · 索引行长与常驻预算 |
| `/claudemd-commit` | 每轮变更结束 / PR 前（`/pr-ship` step 2b 已内置） | 增量 + **预算中性**（加一减一，字节零净增）、自动录入，较大差异才对齐 |
| `/claudemd-distill` | 累积多轮后 / 结构性重排 | 全量大扫除、逐文件确认 |
| `/claudemd-standardize` | 初次采纳标准 / 大幅漂移后 | 全量对标：正确层级创建缺失 + 全部按标准重生成 |

日常增长由 commit 的预算中性约束住 → distill 不再承担「止血」职责，只做定期重排。

### `/pr-*` 与合并后清理（PR/MR 闭环，2 个）

| 命令 | 目的 |
| --- | --- |
| `/pr-ship [target-branch]` | 端到端送出本次变更：记忆层沉淀 → commit → push → 创建 PR/MR → 干净 subagent 自审 → 评论入库 → 迭代修复 |
| `/clean-after-merged [target-branch]` | PR 合并后清理 worktree、分支与飞行快照：先 `--ff-only` 同步 target（safe 档自动、manual 档交你；命令本身即逻辑，无同名 skill） |

### `/spec-*`（意图可视化，1 个）

| 命令 | 目的 |
| --- | --- |
| `/spec-html [name]` | 手动重渲 `openspec/changes/<name>/spec.html` 意图审批面板（propose / continue 已自动跑） |

### `/test-tiers` 与 `/test-audit`（测试分层与合规，2 个）

| 命令 | 目的 |
| --- | --- |
| `/test-tiers` | 把仓库测试重划分为单元层与集成区域：探针实测 → 起草划分 → 审批页等人类批准 → 搬文件 → 复核，产出 `openspec/test-tiers.json`（命令本身即逻辑，无同名 skill） |
| `/test-audit` | 体检测试套件离合规标准多远，并把不合规项改到合规：体检 → 整改稿 → 审批页等人类批准 → 按轨道处置 → 复核（命令本身即逻辑，无同名 skill） |

---

## 16 个 skill + 1 个 legacy

按主题分组。详细规范见各自 `SKILL.md`。

### OpenSpec 工作流（9 个）

每个 `/opsx-*` 命令背后都有一个同名 skill 承载执行逻辑（例外：`/opsx-mini` 是轻量命令，逻辑内联，无同名 skill）。

| Skill | 对应命令 |
| --- | --- |
| `openspec-propose` | `/opsx-propose` |
| `openspec-new-change` | `/opsx-new` |
| `openspec-continue-change` | `/opsx-continue` |
| `openspec-explore` | `/opsx-explore` |
| `openspec-apply-change` | `/opsx-apply` 飞行模式的落点收敛与前置校验 |
| `openspec-verify-change` | `/opsx-verify`（含 Test Discipline Check） |
| `openspec-archive-change` | `/opsx-archive` |
| `openspec-sync-specs` | `/opsx-sync` |
| `openspec-bulk-apply-change` | `/opsx-bulk-apply` |

### Legacy（1 个）

| Skill | 目的 |
| --- | --- |
| `legacy/openspec-subagent-apply-change` | 旧的逐 task 守门 apply 模式，仅 `/opsx-apply --gate=per-task` 时按路径读取，不再是默认 |

### 规格 / 文档（4 个）

| Skill | 目的 |
| --- | --- |
| `architectural-decision-records` | ADR 起草、评审、supersede 流程 |
| `c4-diagrams` | C4 架构图 ASCII / Mermaid 编写 |
| `gherkin-authoring` | `.feature` 与 BDD 接受标准（**规格层** BDD，与单测层 GWT 注释互补） |
| `spec-html-render` | 把 OpenSpec change 工件渲染为单文件 HTML 审批面板（Swiss/Editorial 风格 + Mermaid + 按需原型） |

### 实现纪律（2 个）

| Skill | 目的 |
| --- | --- |
| `test-driven-development` | TDD 红绿重构 + **Given/When/Then 单测注释 6 条强约束** + 反例/正例，配套 `testing-anti-patterns.md` 5 个反模式 + gate functions |
| `openspec-git-discipline` | apply 前工件须单独成一个 commit（只含工件，无需先合 main）；archive 前实现必须已合回 main；不代用户 commit/branch/merge |

### 协作工具（1 个）

| Skill | 目的 |
| --- | --- |
| `grill-me` | 「拷问式」交流：用户希望被反问、质疑、压力测试方案时使用；访谈时对照并维护术语表 `openspec/glossary.md`（规范词 + 避用词），spec.html 列出工件里的避用词（来源 [mattpocock/skills](https://github.com/mattpocock/skills)） |

---

## 4 个 agent（`.claude/agents/`）

| Agent | 职责 |
| --- | --- |
| `slice-executor` | 飞行模式的切片执行体：按切片包做 TDD 实现，只写 `owns` 内文件，收尾跑 `slice-gate.py gate` 并原样回传门禁 JSON。`model: inherit` · `maxTurns: 40` · `permissionMode: acceptEdits`。 |
| `slice-executor-large` | 大片档执行体：frontmatter 的 `maxTurns` 为 80，正文只指向 `slice-executor.md`（纪律完全相同）。 |
| `integrator` | 飞行模式的集成员：把并行切片的 commit 合回 change 分支、抽公开接口摘要、跑全量门禁、记 timeline 事件。低推理机械活，`model: sonnet`。 |
| `code-reviewer` | 干净、**物理只读**（工具集只有 Read/Grep/Glob/Bash，无 Write/Edit）的代码评审员。按 CRITICAL/HIGH/MEDIUM/LOW 分级输出 finding（每条带 `文件:行号` + 修法）。只保留 **`full` / `follow-up` 两种模式**：以门禁报告与 `evidence.log` 为准，**不重跑测试套件**，至多 1 次定向抽查。**多处共用**：飞行模式每切片门禁绿后的离路径评审、`/pr-ship` 的 PR 评审与复核、legacy 逐 task 守门。prompt 自包含、不带主会话上下文，避免「我审我自己」的 confirmation bias。 |

**轮次档**：标准档 40 轮（`slice-executor`）、大片档 80 轮（`slice-executor-large`）。
- **怎么定**：`slice-gate.py turns` 按 `owns` 展开后在基线 commit 上的现存文件数算，超过 8 个为大片档；计划里可写 `"turns": "large"` 升档，不能降档
- **无上限的情形**：agent 类型未注册的仓库（先读定义文件的默认 subagent）没有轮次上限
- **撞上限**：重派一次仍未返回记 blocked，理由里写明档位、该档上限与半成品快照位置 `refs/flight/<change>/<切片>`

---

## CLAUDE.md.snippet（常驻硬约束）

`install.sh` 注入到目标项目 CLAUDE.md 的常驻约束（用 marker 包裹幂等追加；`--upgrade` 时整段刷新）：

1. 5-artifact 链与 ADR 不可改（ADR 入 `openspec/adr/`）
2. `/opsx-*` 命令前缀；`apply` 飞行模式零问询，`bulk-apply` 开始前会停下确认
3. Git：apply 前工件须单独成一个 commit（只含工件，无需先合 main）；archive 前实现必须已合回 main；不代你 commit/branch/merge
4. Schema 来源
5. **TDD 铁律**：写实现前先写失败测试；红→验红→绿→验绿→重构
6. **单测先写 GWT 三段中文注释**，再写代码
7. **HTML 审批面板**：propose / continue 后自动出 `spec.html`（Mermaid + 按需原型 + 飞行计划区）；手动 `/spec-html`
8. **落点收敛**：ADR 入 `openspec/adr/`，探索 / 头脑风暴设计稿入 `openspec/superpower/`，项目根仅 `.claude/` + `openspec/` + `CLAUDE.md`
9. **CLAUDE.md 层级规范**：准入四问（静默失败才是不可替代辖区）/ 分流去向（CLAUDE.md·rules·skill·测试）/ 放置铁律（LCA）/ 头部三件套 / 字节预算（根 8KB·子 16KB·叶 6KB·单行 200B）—— 全文见 `.claude/claudemd-standard.md`（`/claudemd-commit`·`/claudemd-distill`·`claudemd-lint` 的硬约束基线）
10. **仓库铁律**：10 条零容忍项（先意图后代码 / 规格即验收 / TDD 与留痕 / 独立评审 / 门禁红不收口 / Git 边界 / 两处审批 / 度量必打印 / 零 token 优先 / 回退必存在）

每行都是 load-bearing；不写解释、不展开——展开内容沉到对应 skill 或 `.claude/claudemd-standard.md`。

---

## 快速试用

```bash
cd ~/path/to/your-project

# 启动 Claude Code（CLI 或 Desktop）然后输入：
/opsx-propose add-hello-world
```

Claude 会：
1. 调用 `openspec new change add-hello-world` 创建变更骨架
2. 依次生成 `proposal.md` → `specs/.../spec.md` → `design.md` → `openspec/adr/DRAFT-*.md`（合并时定号 `NNNN-*.md`）→ `tasks.md`
3. 提示运行 `/opsx-apply` 进入实现阶段（届时 TDD/BDD 入口生效）

CLI 验证：

```bash
openspec list
openspec status  --change add-hello-world
openspec schema validate intent-driven
```

---

## 与上游的差异

| 项 | 上游（OpenCode） | 本仓库（Claude Code） |
| --- | --- | --- |
| 命令位置 | `.opencode/commands/` | `.claude/commands/` |
| 技能位置 | `.opencode/skills/` + `.agents/skills/` | `.claude/skills/`（合并后） |
| 插件机制 | `opencode.json` 声明 superpowers | 不需要：Claude Code 用户自行装 [Superpowers](https://github.com/obra/superpowers) |
| TDD 纪律 | 无 | 中文化移植 superpowers test-driven-development + 叠加 GWT 单测注释规范 |
| 飞行式 apply | 无 | 默认模式：`slices.json` 切片 + wave 并行 `slice-executor` + `slice-gate.py` 机械门禁 + 评审离路径；`--gate=per-task` 保留旧的逐 task 守门（`legacy/openspec-subagent-apply-change`）。**中文化自研，不依赖 obra/superpowers 插件** |
| PR 闭环 | 无 | `/pr-ship` 端到端送出 + 干净 subagent 自审（复用 `code-reviewer` agent） |
| 知识维护 | 无 | `/claudemd-commit`（预算中性，加一减一）+ `/claudemd-distill`（定期重排）+ `claudemd-lint`（机械门禁：字节预算 / 悬空指针） |
| 安装方式 | 手动复制目录 | `install.sh` 一键：幂等安装 + `--upgrade` 升级（库文件刷新、用户数据不动） |
| 中文文档 | 无 | README + CLAUDE.md snippet + 所有新增 skill / 命令全中文 |

OpenSpec 上游命令、技能和 schema **内容字节级一致**，仅迁移路径与添加安装器。本仓库新增的 TDD / PR / CLAUDE.md 三类增强独立成文件，不污染上游内容。

---

## 致谢

- [intent-driven-dev/intent-driven-template](https://github.com/intent-driven-dev/intent-driven-template) —— 上游模板与工作流设计
- [Fission-AI/OpenSpec](https://github.com/Fission-AI/OpenSpec) —— OpenSpec CLI 与 schema 引擎
- [obra/superpowers](https://github.com/obra/superpowers) —— brainstorming / planning / **test-driven-development** 等技能集，本仓库的 TDD skill 是其中文化移植
- [mattpocock/skills](https://github.com/mattpocock/skills) —— `grill-me` 风格来源

---

## License

MIT。详见 [LICENSE](LICENSE)。
