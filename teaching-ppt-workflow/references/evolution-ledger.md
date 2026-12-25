# 自建技能进化总账

机制说明见 [evolution.md](evolution.md)。本文件只登记：候选池、已晋升规则、版本与验证记录。
更新规则：任务收尾三问 → 写入候选；蒸馏后改状态；历史不删（驳回/废弃保留原因）。

## 一、版本总表

| 技能 | 版本 | 最近更新 | 最近验证 |
|---|---|---|---|
| teaching-ppt-workflow | v1.0-db | 2026-12-25 | rule_audit PASS（2026-12-25） |
| lesson-transcript | v1.0-db | 2026-12-25 | rule_audit PASS（2026-12-25） |
| lesson-typeset | v1.0-db | 2026-12-25 | rule_audit PASS（2026-12-25） |
| xhs-lesson-notes | v1.0-db | 2026-12-25 | rule_audit PASS（2026-12-25） |
| rule-review | v1.0-db | 2026-12-25 | rule_audit PASS（2026-12-25） |
| wangpan-laxin-article | v1.0-db | 2026-12-25 | rule_audit PASS（2026-12-25） |

## 二、候选池（待蒸馏）

- L-20261225-01 | wangpan-laxin-article | 迁移后首次实跑：WorkBuddy 侧外部依赖（gzh-design / wechat-publisher / quark-drive）在豆包环境是否可用、不可用时降级到哪一步 | 证据：workflow.md 前置准备表 | 复现：0 次 | 状态：候选
- L-20261225-02 | 全技能 | 迁移后技能根目录改用 `~/.workbuddy/skills` 占位；在 Mac 与云电脑两处是否都能按占位落到实际路径 | 证据：本轮 12 个文件路径替换 + rule_audit 自检 | 复现：1 次 | 状态：候选

## 三、已晋升规则

（暂无；2026-12-25 首轮迁移未做规则晋升。）

## 四、蒸馏记录

- 2026-12-25：建立总账；复制 8 个技能、清理平台耦合路径、合入网盘拉新 2026-12-24 记忆新规、rule_audit 治理范围扩为 8 个自建技能；rule_audit PASS（8 自建、61 Markdown、233 链接 0 死链、治理入口 8/8）。
- 2026-12-25（二次）：`ppt-visual-style`、`interactive-courseware` 两技能删除，退出治理名单与总账；治理范围 8 → 6，总账、规则文档与 `rule_audit.py` 名单同步收窄。