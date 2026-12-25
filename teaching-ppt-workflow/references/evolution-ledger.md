# 自建技能进化总账

机制说明见 [evolution.md](evolution.md)。本文件只登记：候选池、已晋升规则、版本与验证记录。
更新规则：任务收尾三问 → 写入候选；蒸馏后改状态；历史不删（驳回/废弃保留原因）。

## 一、版本总表

| 技能 | 版本 | 最近更新 | 最近验证 |
|---|---|---|---|
| teaching-ppt-workflow | v1.2-db | 2026-12-26 | rule_audit PASS（2026-12-26） |
| lesson-transcript | v1.1-db | 2026-12-26 | rule_audit PASS（2026-12-26） |
| lesson-typeset | v1.0-db | 2026-12-25 | rule_audit PASS（2026-12-26） |
| xhs-lesson-notes | v1.1-db | 2026-12-26 | rule_audit PASS（2026-12-26） |
| rule-review | v1.1-db | 2026-12-26 | rule_audit PASS（2026-12-26） |
| wangpan-laxin-article | v1.0-db | 2026-12-25 | rule_audit PASS（2026-12-26） |
| skill-navigator | v1.1 | 2026-12-26 | CHANGELOG 已建（不纳 rule_audit） |
| delivery-desk | v29 | 2026-12-26 | CHANGELOG v29（不纳 rule_audit） |

## 二、候选池（待蒸馏）

- L-20261225-01 | wangpan-laxin-article | 迁移后首次实跑：WorkBuddy 侧外部依赖（gzh-design / wechat-publisher / quark-drive）在豆包环境是否可用、不可用时降级到哪一步 | 证据：workflow.md 前置准备表 | 复现：0 次 | 状态：候选
- L-20261225-02 | 全技能 | 迁移后技能根目录改用 `~/.workbuddy/skills` 占位；在 Mac 与云电脑两处是否都能按占位落到实际路径 | 证据：本轮 12 个文件路径替换 + rule_audit 自检 | 复现：1 次 | 状态：候选

## 三、已晋升规则

- L-20261226-01 | 8 个自建技能 | 用户 2026-12-26「优化下吧」明确裁定：修复审计清单，6 个治理技能＋2 个编排技能全部纳入自我进化（编排层轻量：候选池＋CHANGELOG，不纳 rule_audit） | 证据：用户原话 + 只读审查报告 | 落点：evolution.md v1.2、evolution-ledger.md、delivery-desk、skill-navigator | 状态：已晋升 v1.2

（2026-12-25 首轮迁移未做规则晋升。）

## 四、蒸馏记录

- 2026-12-25：建立总账；复制 8 个技能、清理平台耦合路径、合入网盘拉新 2026-12-24 记忆新规、rule_audit 治理范围扩为 8 个自建技能；rule_audit PASS（8 自建、61 Markdown、233 链接 0 死链、治理入口 8/8）。
- 2026-12-25（二次）：`ppt-visual-style`、`interactive-courseware` 两技能删除，退出治理名单与总账；治理范围 8 → 6，总账、规则文档与 `rule_audit.py` 名单同步收窄。
- 2026-12-25（三次）：统一治理范围表述（6 个）、补「废弃索引」栏目；同步修正 xhs 建分享授权、网盘技能迁移说明与 `rule-review` 治理段冲突。
- 2026-12-25（四次）：跨技能缺陷修复——delivery-desk 教学域重写并删除过期 3D 课件子目录、收窄触发范围、补单 Agent 兜底、`sourcing.mjs` 委派 `skill_find.py`；`skill_find.py` 屏蔽已删技能与废弃存根并重建索引（233 个）；`rule_audit.py` 治理名单固定为 `KNOWN_OWNED` 6 个；WorkBuddy 与豆包副本两端 `rule_audit PASS`（6 技能、51 Markdown 文件）。
- 2026-12-26：完成只读审查后的用户授权优化——`skill-navigator` 补建 `CHANGELOG.md`、两编排技能接入轻量进化；`delivery-desk` 清理已删样例死引用、验收岗与域配置口径对齐、`hiring.md` 主文件上限统一为 ≤400 行；`lesson-transcript` 与 `teaching-ppt-workflow` 的即时回写例外写入 `evolution.md` §2.1；`xhs-lesson-notes` 对齐 `rule_audit` 触发与总账登记；三技能补 `agent_created: true`；WorkBuddy 与豆包副本两端 `rule_audit PASS`（6 技能、51 Markdown 文件）。

## 五、废弃索引

（暂无；旧规则被取代时从权威文件正文移除，仅在此记一行：编号｜原结论｜被哪条取代。）