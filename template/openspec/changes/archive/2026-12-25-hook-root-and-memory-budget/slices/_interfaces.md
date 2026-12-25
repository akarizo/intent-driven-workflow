# 公开接口摘要

## S1
- template/.claude/hooks/hooks.json：hook 命令改按 git toplevel 定位脚本（无 Python 公开签名）
- install.sh / README.md：升级时同一模板 hook 只留一条（shell，无公开签名）

## S2
- template/.claude/hooks/intent-reminder.py
  - `def main()` — 分级提醒入口，按 git 仓库根定根

## S3
- template/.claude/hooks/memory-lint.py
  - `memory_dir_for(project_root)` — 项目根对应的 memory 目录
  - `parse_index(text)` — 解析索引
  - `fmt(n)` — 字节数格式化
  - `stage_of(text)` / `description_of(path)` — 阶段 / 描述提取
  - `collect_entries(memory_dir)` / `collect_registered(memory_dir)` / `index_files(memory_dir)`
  - `run(memory_dir)` — 跑 lint，常驻索引总量提醒线 16 KB
  - `memory_dir_of_path(file_path)` / `report(errs, warns, label)` / `cmd_hook()` / `main(argv=None)`
- template/.claude/claudemd-standard.md：预算表同步（文档）
