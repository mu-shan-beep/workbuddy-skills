# 自建技能自我进化机制（候选 → 晋升 → 蒸馏）

版本：v1.2（2026-12-26 扩展编排层；WorkBuddy 主源、豆包副本共用）
适用范围：8 个自建技能，分两层——6 个**治理层**（`teaching-ppt-workflow`、`lesson-transcript`、`lesson-typeset`、`xhs-lesson-notes`、`rule-review`、`wangpan-laxin-article`）纳入 `rule_audit.py` 硬门槛；2 个**编排层**（`skill-navigator`、`delivery-desk`）接入本机制的任务收尾三问、候选池、晋升与蒸馏，各自维护 `CHANGELOG.md`，不纳 `rule_audit.py` 治理名单。`ppt-visual-style`、`interactive-courseware` 已于 2026-12-25 删除，退出范围。
总账：[evolution-ledger.md](evolution-ledger.md)（候选池、版本、成熟度与验证记录唯一登记处）。

## 1. 三条原则

- **任务里长出来，不靠拍脑袋**：规则只从真实任务的踩坑、实测参数、用户裁定、复盘证据里长出来；没有证据不写入权威文件。
- **先记账，后晋级**：每次任务收尾只往候选池记一条，不直接大改规则；达到晋升门槛并经一次「蒸馏」再进权威文件，避免临时情绪变成长期规矩。
- **单一权威 + 机器复检**：每条规则只在一个权威文件定义；晋升时同步改投影（示例、模板、自检），并跑 `rule_audit.py` 与 `rule-review` 机器检查。跨技能共性或改既有口径须先征得用户确认。

## 2. 每次任务收尾三问（必答，无新增写「无」）

1. 这次有没有新踩的坑、新反例或返工原因？
2. 有没有实测有效的参数、阈值、检查动作或流程？
3. 有没有旧规则被推翻、出现冲突或边界变窄/变宽？

把可复用的结论按第 3 节格式写入 [evolution-ledger.md](evolution-ledger.md) 对应技能的「候选池」；已有专属台账的技能（如 `xhs-lesson-notes/references/rule-changelog.md`、`lesson-transcript/references/lessons-learned.md`、`teaching-ppt-workflow/references/feedback-regression.md`）先写原台账，再到总账登记编号与指针。编排层（`skill-navigator`、`delivery-desk`）在各自 `CHANGELOG.md` 记版本变更，可复用结论仍写入本总账候选池。一次性改稿、临时路径、单课事实不进候选池。

### 2.1 已确认例外与双轨边界（2026-12-26）

- **逐字稿复盘台账**：用户明确指出的问题及正确口径，可先落 `lesson-transcript/references/lessons-learned.md`，自写入起对后续任务生效（不等待重复验证）；若升格为 `script-spec.md` 通用条款或跨技能规则，仍须按候选→晋升流程，用户明确裁定可当日晋升。生效条目 ≤8 是案例提醒上限，不占总账候选池 10 条上限，但须在总账登记编号与指针。
- **教案包反馈回归**：用户指出或自检发现盲区时，属修 bug、执行既有规则或用户明确裁定的，可在 `teaching-ppt-workflow` 内当次原位修订并记 `feedback-regression.md`；属于新规则或改既有通用口径的，仍先记候选池，达门槛再晋升。两者均在总账留痕。

## 3. 候选条目格式与状态

```
- L-YYYYMMDD-NN | 技能名 | 一句话结论（含触发条件） | 证据：文件路径/报错原文/用户原话 | 复现：N 次 | 状态：候选
```

状态流转：`候选` → `已晋升 vX.Y`（写明落点文件）｜`已驳回`（写原因）｜`已废弃`（被 L-xxxx 取代，不删历史）。

## 4. 晋升门槛（满足其一，且必须有可复核证据）

- 复现 ≥2 次（不同任务、不同课题或不同文件）；
- 用户明确裁定或要求（记为最高优先级证据，可当日晋升）；
- 已有 1 个成功案例：改前失败、改后通过，保留对照证据。

只出现 1 次且无用户裁定的，留在候选池观察，不写进权威规则；可在本次任务内先按临时判断处理并标注「候选」。

## 5. 晋升落点（按变更类型）

| 变更类型 | 落点 | 同步动作 |
|---|---|---|
| 某技能内的流程、方法、参数 | 该技能权威文件（单点定义；见 [self-maintenance.md](self-maintenance.md) §2 单点定义表） | 删除或改写旧表述，不留两句相反的话 |
| 可机器检查的规则 | 该技能 `scripts/` 检查或 `teaching-ppt-workflow/scripts/rule_audit.py` 断言 | 补断言 + 跑通反向样例 |
| 跨技能共性规则 | `self-maintenance.md` 单点定义表；视觉类通用规则可提请写入 `visual-quality-pipeline`（需用户确认） | 各技能只留指针，不重复抄写 |
| 禁忌、红线、必须暂停询问的边界 | 对应 `SKILL.md` 顶层 + 投影（模板/示例/自检清单） | 检查旧示例是否教坏 |
| 第三方案例（外部技能/资料） | 只记「参考」并标来源，不写成本库硬规则 | 注明不可直接调用其绝对路径 |

## 6. 蒸馏节奏与流程

- **触发**：候选累计 ≥5 条 ／ 每月 1 日 ／ 用户说「复盘 <技能名>」或「蒸馏技能」。
- **步骤**：① 收拢候选并去重合并；② 按第 4 节逐条裁决晋升/驳回/继续观察；③ 更新权威文件与所有投影；④ 回写总账状态、版本号、日期与成熟度；⑤ 跑 `python3 ~/.workbuddy/skills/teaching-ppt-workflow/scripts/rule_audit.py`，改规则的再跑 `rule-review/scripts/scan.py` 与三类机械检查；⑥ 在新任务/新课题试跑至少 1 次确认生效；⑦ 向用户简报「晋升几条、驳回几条、改了哪些文件、验证结果」。
- **防膨胀红线（2026-12-25 升级为机器硬门槛，`rule_audit.py` ⑭ 检查）**：
  - 每个技能全部 Markdown 总行数上限：teaching-ppt-workflow 3200、lesson-transcript 2400、lesson-typeset 1000、xhs-lesson-notes 3600、rule-review 700、wangpan-laxin-article 1000；单个文件 ≤1300 行；超限先蒸馏、合并或移入归档，否则体检 FAIL。
  - 候选池最多 10 条没蒸馏的「候选」；超过即 FAIL，先蒸馏再记新候选。
  - `SKILL.md` ≤400 行（超了先搬进 references）；新增一条尽量合并或删掉一条旧条；不写空口号、不重复已有规则、不为单次个案新建章节；不改第三方技能；不自动 git 提交。
  - **废弃规则不留在活跃文件里膨胀**：晋升替换旧规时，把旧规则从权威文件正文移除，只在 [evolution-ledger.md](evolution-ledger.md) 的「废弃索引」留一行（编号、原结论、被哪条取代）；总账只存结论与证据指针，不复制规则全文。
- **冲突裁决顺序**：用户最新明确指令 ＞ 对应技能 `SKILL.md` ＞ 领域 references ＞ 旧记录。被取代的旧规则不留在权威文件正文里形成双口径；需要追溯时只在 [evolution-ledger.md](evolution-ledger.md)「废弃索引」保留摘要与取代关系，避免历史丢失同时防止活跃规则膨胀。

## 7. 初始成熟度（2026-12-25）

| 技能 | 等级 | 现有资产 | 下一步 |
|---|---|---|---|
| teaching-ppt-workflow | L1 有治理骨架 | 单点定义表、`rule_audit.py`、反馈回归台账 | 补齐 evolution 候选池；首轮蒸馏 |
| lesson-transcript | L1 | 专属 `lessons-learned.md`、审计脚本 | 候选并入总账；验证路径已解耦 |
| lesson-typeset | L1 | 统一规范、素材/排版检查脚本 | 候选并入总账；验证路径已解耦 |
| xhs-lesson-notes | L1 | 规则总账、变更记录、自检清单 | 与总账双向登记 |
| rule-review | L1 | 三类机械检查、扫描脚本 | 作为每次蒸馏的质检工具 |
| wangpan-laxin-article | L1 | 已合入 2026-12-24 记忆新规 | 首篇实跑验证；补治理入口 |
| skill-navigator | L1 轻量进化 | 检索器、全量索引、`CHANGELOG.md` | 首轮真实检索后记候选 |
| delivery-desk | L1 轻量进化 | 调度流程、域配置、`CHANGELOG.md` | 首轮真实交付后记候选 |

## 8. 版本记录

- 2026-12-25 v1.0：迁入 8 个 WorkBuddy 自建技能，建立本机制、总账与初始成熟度；路径改为 `~/.workbuddy/skills` 可移植写法；`rule_audit.py` 治理范围改为 8 个自建技能。
- 2026-12-25 v1.1：治理范围收窄后统一为 6 个；解决废弃规则处理自相矛盾（统一为活跃正文移除、总账「废弃索引」留痕）；明确 `skill-navigator`、`delivery-desk` 不纳入本机制；统一 xhs 建分享授权、网盘迁移说明与 `rule-review` 治理段冲突。
- 2026-12-26 v1.2：8 个自建技能全部接入——6 个治理层保留 `rule_audit.py`，`skill-navigator`、`delivery-desk` 纳入轻量进化层（候选池＋CHANGELOG）；补 §2.1 逐字稿复盘台账与教案包反馈回写的生效边界；修复审计发现的双轨口径与旧引用。