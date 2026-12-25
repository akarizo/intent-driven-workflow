## ADDED Requirements

### Requirement: 常驻索引总量提醒线取 16 KB
memory-lint 的常驻索引总量提醒线 SHALL 为 16 KB（16384 字节），只计一级索引 `MEMORY.md`；索引单行提醒线与拦截线 SHALL 保持 400 B 与 700 B。`claudemd-standard.md` §12 预算表 SHALL 与门禁常量一致。
Feature: memory-index-integrity

#### Scenario: resident-index-warns-over-16kb
- **GIVEN** 一级索引 `MEMORY.md` 的字节数为 16 KB 加 1 字节
- **WHEN** memory-lint 执行检查
- **THEN** 报出一条常驻索引总量 warn，含阈值 `16.0KB`
- **AND** 把 `MEMORY.md` 缩到 15 KB 后再检查，不报总量 warn

#### Scenario: standard-table-matches-lint-budget
- **GIVEN** `template/.claude/claudemd-standard.md` §12 预算表
- **WHEN** 读出「memory 常驻索引」行的提醒线与「memory 索引单行」行的两档阈值
- **THEN** 常驻索引提醒线为 16 KB，等于 memory-lint 的 `INDEX_BUDGET`
- **AND** 单行两档仍为 400 B 与 700 B，等于 memory-lint 的 `LINE_WARN` 与 `LINE_ERR`
