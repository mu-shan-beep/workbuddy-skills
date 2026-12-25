# WorkBuddy 技能库 · 自建技能备份仓库

本仓库是 `~/.workbuddy/skills/` 下**自建技能**的版本备份：只收录本机自建／自行维护的技能目录，
技能市场、技能中心、GitHub 克隆的第三方技能一律不入库。

- **本地根目录**：`~/.workbuddy/skills/`
- **远程仓库**：`git@github.com:mu-shan-beep/workbuddy-skills.git`
- **主分支**：`main`

> **收录原则（2026-12-25 用户裁定，取代 2026-11-08「一律全量备份」口径）**
> 只备份自建技能：新增**自建**技能目录直接提交，无需改 `.gitignore`；
> 新增**第三方**技能目录须登记进 `.gitignore`「第三方技能」段，不得入库。
> 口径变更须同步 `.gitignore`、本文件与全局长期记忆三处。

**本文件只写仓库级规则。** 各技能的用途、流程、版式参数与实现细节，一律以该技能自己的
`SKILL.md` 及其 `references/` 为准，此处不复述，避免两处规则打架或随版本漂移。

---

## 一、收录范围

| 类别 | 目录 |
|---|---|
| 自建·治理名单（6，`rule_audit.py` 纳管） | `teaching-ppt-workflow`、`lesson-transcript`、`lesson-typeset`、`xhs-lesson-notes`、`rule-review`、`wangpan-laxin-article` |
| 自建·检索（1，接入轻量自我进化，不纳 `rule_audit.py`） | `skill-navigator`（`CHANGELOG.md` + 统一 `evolution.md` 候选池） |
| 自建·调度（1，接入轻量自我进化，不纳 `rule_audit.py`） | `delivery-desk`（`CHANGELOG.md` + 统一 `evolution.md` 候选池） |

> **已删除技能（2026-12-25 用户裁定）**：`ppt-visual-style`（风格选择）、`interactive-courseware`（交互 HTML 课件）
> 已删除——本地目录 `/usr/bin/trash` 移入废纸篓（可恢复），同时退出治理名单、路由表、备份与 `rule_audit.py` 名单；
> 其职能不合并到其他技能。历史提交中仍可 `git checkout` 取回。

> **自建判定标准（沿用 2026-11-13 用户裁定）**：目录内含 `_skillhub_meta.json`（市场／技能中心安装标志）
> 的一律判为**第三方**，即便 frontmatter 误标 `agent_created: true` 也不算自建。
> 无 `_skillhub_meta.json` 但可考为上游开源仓库或官方分发的，同样判第三方（见下表）。

**已移出索引的第三方技能（34，2026-12-25，本地文件原样保留）**

| 来源 | 目录 |
|---|---|
| 市场／技能中心安装（10） | `baidu-pan-ops`、`buddy-gas-station`、`gzh-design`、`ima-skills`、`pdfkit-py`、`quark-drive`、`smartedu-download`、`totorosir-workbuddy-checkin`、`wechat-article-workflow`、`wps-office-suite__skillhub` |
| 官方分发／上游开源（6） | `quarkclouddrive`、`seewo-easinote-assistant-skill`、`ppt-master`、`teachable-figures`、`forma`、`handdraw-style-prompter` |
| Remotion 官方技能（12） | `remotion-captions`、`remotion-create`、`remotion-docs`、`remotion-elements`、`remotion-interactivity`、`remotion-license`、`remotion-maps`、`remotion-multimedia`、`remotion-render`、`remotion-saas`、`remotion-studio`、`remotion-upgrade` |
| 学科教学交互与视频（6，用户 2026-12-25 确认非本机自建） | `edu-analytic-geometry`、`edu-solid-geometry`、`edu-chem-reaction`、`edu-math-video`、`edu-physics-video`、`edu-chem-video` |

**同步移出的附属目录**：`remotion-best-practices`、`remotion-markup`（软链集合，无 `SKILL.md`）、
`generated-images`（渲染产物）、`teardown`（原 submodule，gitlink 已从索引移出，`.gitmodules` 同步清空）。

**独立 `.git` 的嵌套仓库（非自建，不入库）**：`teardown`、`chinese-poetry`、`edulab`、
`huashu-art-motion`、`mukun-md-push-wechat`、`remotion-official`、`tongjiang-lab`、`wang-motion`、
`wechat-publisher`、`wise-motion`。

> **历史说明**：第三方技能曾在 2026-11-08「全量口径」下入库，2026-12-25 按新口径从索引移出，
> 其文件仍留在既有提交历史中（公开仓库可见）。如需彻底清除历史，须重写历史并强推，另行决定。

**备份范围 ≠ 自动触发范围**：入库只决定「哪些文件进版本库」；哪些技能可被自动调用，
由会话路由表与 `settings.json` 的 `skillOverrides` 决定，两套口径互不影响。

---

## 二、忽略规则（与 `.gitignore` 一致）

除第三方技能目录外，只排除运行时数据、凭证与垃圾：

| 类别 | 内容 |
|---|---|
| 第三方技能 | 上表 34 个目录、2 个 Remotion 附属目录、9 个嵌套仓库与 `teardown` |
| 运行时数据 | `/.workbuddy/`、根目录 `*_migration.json` 等应用迁移标记 |
| 凭证 / 密钥（严禁入库） | `*.env`、`*-cred.json`、`*-rt.json`、`cookie.txt`、`*.key`、`*.pem`、`*.p12`、`*.pfx`、`notify_config.json`、`quarkclouddrive/workbuddy/config.json`、`smartedu-download/smartedu_token.txt` |
| 编译与编辑器垃圾 | `__pycache__/`、`*.pyc`、`.venv/`、`.DS_Store`、`._*`、`.idea/`、`.vscode/`、`*.swp` |
| 排版产物 | `/output/`、`~$*`、`*.log`、`*.tmp`、`/generated-images/` |

凭证类文件不在仓库内，换机后需重新授权；自建技能文件可完整恢复。

---

## 三、在新机器上恢复

```bash
ssh -T git@github.com                                             # 确认密钥可用
git clone git@github.com:mu-shan-beep/workbuddy-skills.git ~/.workbuddy/skills
```

已有目录时先改名留存再 clone，不要直接覆盖；恢复后重启 WorkBuddy 刷新技能列表。
第三方技能不在本仓库内，**需要时从技能中心／插件市场或上游仓库单独安装**。

---

## 四、维护约定

- **提交粒度**：一次改动一个技能，提交信息写清「改了哪个技能的哪个文件、改了什么」，不用 `update`、`fix` 这类无信息量的词。
- **强制流程**：修改技能内容一律走「先出效果 → 用户确认 → 再固化进 `SKILL.md` 与 `scripts/`」，不得边改边写。
- **自动备份**：每日 23:30 检查变更，有改动则提交推送，无改动不产生空提交。
- **推送失败**：只报告原因，不使用 `--force` 强推。
- **口径变更**：收录原则若再调整，必须同步 `.gitignore`、本文件与全局长期记忆三处，不得只改其一。
- **历史文件**：`backup-manifest.json` 是 2026-11-05 旧口径下的校验清单，仅作追溯，不再作为收录依据。

---

_最后整理：2026-12-26（8 个自建技能均已接入统一自我进化机制：治理层 6 个＋编排轻量层 2 个）_
