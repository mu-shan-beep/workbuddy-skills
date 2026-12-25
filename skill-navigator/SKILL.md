---
name: skill-navigator
display_name: "技能导航"
description: "任何任务开工前的技能检索入口：准备做 3D/Blender 建模、PPT/表格/文档、网页/小游戏、图片/视频/配音/音乐、剪映、飞书/腾讯文档、地图/打车/火车票/机票、二维码、录音转写等任何任务，或用户问「有没有 skill / 怎么提效 / 用什么技能」时使用。系统常驻技能清单只列出一部分（常有上百个未列出），不要因为清单里没看到就认为没有技能——先用本技能检索豆包 `.user_skills` / `.skills` 与 WorkBuddy `~/.workbuddy/skills` 下的全部技能，再按命中的 SKILL.md 执行。"
agent_created: true
---

# 技能导航

## 为什么需要它

系统提示里的技能目录是**部分展示**（常见提示“另有 N 个未列出”）。但本机 `.user_skills`、`.skills` 与 WorkBuddy `~/.workbuddy/skills` 里实际装了数百个技能（数量以 `skill_find.py --build-index` 输出为准；含 Blender 全家桶、画风美术方向、PPT/表格/文档、创意设计、音视频……）。开工前必须主动检索，否则会把已有技能当不存在，重复造轮子。

## 开工三步（硬门槛）

1. 用任务关键词检索（自动扫豆包 `.user_skills` / `.skills` 与 WorkBuddy `~/.workbuddy/skills`，带中英文别名扩展）：
   `python3 <skill-navigator目录>/scripts/skill_find.py "圣诞屋 Blender 建模 贴图"`
   返回 Top 技能：中文名、slug、描述、SKILL.md 绝对路径；`--limit 10` 可调数量，`--json` 给程序读，`--root /path/to/skills` 可追加额外技能根（可重复）。
2. 对在用的任务，Read 命中的 `SKILL.md`（至少 Top 1–2 条），按里面的流程与校验执行；命中多条（如 blender-* 套件）时按「入口 → 专项 → QA」组合加载。
3. 交付前自检：是否按命中技能执行了它的验证步骤？没用就在交付说明里写明原因。

## 常见任务 → 优先检索关键词

- **3D / Blender**：`建模` `材质` `贴图` `打光` `布光` `渲染` `白模` `拆件` `塑料感` `质感` `导出` `星隼` `场景` `道具`（命中 blender-* 全套、wordplay-3d-game-models、visual-quality-pipeline，以及 57 个画风卡如 anime-style / realistic-style / genre-*）
- **质感 / 验收（跨领域）**：`质感` `廉价感` `塑料感` `高级感` `验收` `流程` `小样` `逐帧` `封板`（命中 visual-quality-pipeline，覆盖 3D、视频、课件、海报、插画、UI/小游戏/网页、纯文字的七步流程与三级验收）
- **课件 / 视频**：`课件` `拆层` `图层` `PPT` `微课` `讲解视频` `手绘风格`
- **演示 / 文档 / 表格**：`PPT` `幻灯片` `Excel 表格` `Word 文档` `飞书文档`
- **图文视频**：`图片` `海报` `视频` `剪辑` `剪映` `配音` `旁白` `音乐`
- **网页 / 开发**：`HTML` `网页` `前端` `小游戏` `应用`
- **生活服务 / 其他**：`二维码` `地图` `打车` `火车票` `机票` `录音` `转写` `礼品卡`

关键词太泛或没命中时：换更短的词，或直接
`grep -il "关键词" "$HOME/Library/Application Support/Doubao/Default/.doubao/agent_mode/workspace/.user_skills"/*/SKILL.md "$HOME/Library/Application Support/Doubao/Default/.doubao/agent_mode/workspace/.skills"/*/SKILL.md "$HOME/.workbuddy/skills"/*/SKILL.md`
完整清单见 `references/skill-index.md`。

## 边界

- 旧代际纯英文名 Blender 技能（materials / lighting / lookdev / hard-surface / rendering / procedural-modeling 等 36 个废弃存根）已由检索器屏蔽，不再进索引与结果；豆包 `.user_skills` 目录里仍留有带「已废弃（deprecated）」标记的旧存根（含旧名 `blender-model-quality-pipeline` 重定向存根），不要加载、不要手工翻出；统一改用 `blender-*` 套件与 `visual-quality-pipeline`（视觉质感与验收）。若检索结果里出现带“已废弃 / deprecated”的技能或已删除的 `ppt-visual-style`、`interactive-courseware`，请视为异常并告知用户。
- 已删除技能（2026-12-25 用户裁定，退出治理）：`ppt-visual-style`、`interactive-courseware`。检索器通过 `EXCLUDED_SKILLS` 在所有技能根中统一排除，不因豆包副本残留而召回。
- 画风卡（`*-style` / `*-worlds` / `genre-*`）只管美术方向与色彩/造型口径，具体 bpy 操作仍回 `blender-*` 技术套件。
- 技能里的写法与项目当前约定冲突时，以用户最新指示和项目经验为准，并在回复里说明。
- 不要为了“用技能”硬套不相关的技能；只加载确实匹配任务的。
- 与 `delivery-desk` 的分工：本技能只做**找谁做**的检索入口；`delivery-desk` 的“现查”步骤也调用本脚本，不再维护第二份 `inventory.mjs` 名录逻辑。

## 自我进化（轻量层）

- 每轮任务收尾回答 `teaching-ppt-workflow/references/evolution.md` 的三问；可复用结论写入 `teaching-ppt-workflow/references/evolution-ledger.md` 候选池，达门槛后晋升；本目录 `CHANGELOG.md` 记版本变化。不纳入 `rule_audit.py` 治理名单。
- 修 bug 或用户明确裁定可直接落地；新规则先记候选。

## 资源

- `scripts/skill_find.py` — 统一检索器（纯标准库，自动解析豆包 `.user_skills` / `.skills` 与 WorkBuddy `~/.workbuddy/skills`，支持 `--root` 追加根）
- `references/skill-index.md` — 全量索引（数量以重建输出为准，按 Blender 套件 / 画风美术方向 / 其他用户技能 / 内置技能 分组；`python3 scripts/skill_find.py --build-index` 可重建）
- `CHANGELOG.md` — 本技能版本变更记录