# flight-doc-contracts Specification

## Purpose
pr-ship 自动修前问一次、propose 基线红即停、schema 的 verify 规则。

> 部分条款已被后来的规格取代，冲突时以后者为准：
> - 上面说明里的「pr-ship 自动修前问一次」 → `pr-ship-review-autofix`：已移除，直接自动修复
> - 「基线红即停，verify 只跑测试」里基线红就不渲染 → `propose-parallel-baseline`：先渲染审批页，基线放后台

## Requirements
### Requirement: 基线红即停，verify 只跑测试
`/opsx-propose` 命令与 `openspec-propose` skill 的 step 4 SHALL 写明 `baseline` 退出非 0 时停下报告 `reasons`，不渲染、不交接，由人类修 `gate.test` / `verify` / 环境后重跑；`schema.yaml` 的切片规则 SHALL 写明 `verify` 只跑测试、禁含 typecheck / lint 工具，既有错误的排除由门禁按基线差分完成。
Feature: 起飞前预检有文档承载，作者写 verify 时就知道规则
Rule: 命令与 skill 同改

#### Scenario: propose-baseline-red-stops
- **GIVEN** `template/.claude/commands/opsx-propose.md` 与 `template/.claude/skills/openspec-propose/SKILL.md`
- **WHEN** 读取两者的 step 4
- **THEN** 两者都含 `slice-gate.py baseline`、`gate-baseline.json` 与「停下报告」
- **AND** 两者都说明 verify 在基线上必须绿，且提到的 hook 脚本集合一致

#### Scenario: schema-verify-excludes-typecheck
- **GIVEN** `template/openspec/schemas/intent-driven/schema.yaml` 的 tasks 工件 instruction
- **WHEN** 读取 Slicing rules 段
- **THEN** 含「verify 只跑测试」类规则，并点名 `typecheck` 与 `gate.lint` / `gate.typecheck`
- **AND** `cd template && openspec schema validate intent-driven` 通过

### Requirement: 回退派发的 effort 由 agent frontmatter 决定
`/opsx-apply` 命令与 `openspec-apply-change` skill 的回退路径 SHALL NOT 把 `effort` 写成 Agent 工具的派发参数，SHALL 写明 effort 由 agent frontmatter 决定（Agent 工具没有 effort 参数）。
Rule: 文档描述的调用必须是工具真实支持的调用

#### Scenario: fallback-effort-from-frontmatter
- **GIVEN** `template/.claude/commands/opsx-apply.md` 与 `template/.claude/skills/openspec-apply-change/SKILL.md`
- **WHEN** 读取两者的回退路径段（从「Workflow 不可用」到「两条路径」）
- **THEN** 两段都不含 `effort: high` 与 `effort: low`
- **AND** 两段都写明 effort 由 agent frontmatter 决定

