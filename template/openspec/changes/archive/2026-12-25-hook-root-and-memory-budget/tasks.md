<!-- 本文件由 slices.json 生成，不要手写编辑；改动请改 slices.json 后重新生成。 -->

## 切片

- [x] S1 模板 hook 命令按 git toplevel 定位，安装器升级时同一模板 hook 只留一条 （deps: - · verify: `python3 -m pytest -q tests/test_hook_launch_root.py tests/test_install.py`）
- [x] S2 分级提醒按 git 仓库根定根 （deps: - · verify: `python3 -m pytest -q tests/test_intent_reminder_root.py`）
- [x] S3 常驻索引总量提醒线 28 KB 降到 16 KB，规范预算表同步 （deps: - · verify: `python3 -m pytest -q tests/test_memory_lint.py`）
