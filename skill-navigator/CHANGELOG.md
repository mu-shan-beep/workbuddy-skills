# 版本记录

## v1.1（2026-12-26）

- 接入 `teaching-ppt-workflow/references/evolution.md` 编排层轻量自我进化：任务收尾三问、总账候选池、晋升门槛；不纳入 `rule_audit.py` 治理名单。
- frontmatter 补 `agent_created: true`，与 WorkBuddy 自建技能口径一致。
- 本文件补建后，检索器改动与索引重建均在此登记版本。

## v1.0（2026-12-25）

- 统一检索器 `scripts/skill_find.py`：扫描豆包 `.user_skills` / `.skills` 与 WorkBuddy `~/.workbuddy/skills`，支持 `--root` 追加根。
- 屏蔽已删除的 `ppt-visual-style`、`interactive-courseware` 与 37 个 deprecated Blender 存根；重建 `references/skill-index.md`（233 个技能）。
- 与 `delivery-desk` 分工：`delivery-desk/scripts/sourcing.mjs` 委派本脚本，不再维护第二份名录。