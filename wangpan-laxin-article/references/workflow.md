# 生产流程详解（步骤 0–9）

本文件是网盘拉新文章生产的详细操作指南，含每步命令模板、校验点与踩坑经验。命令中的路径按本机实际环境，执行前确认存在。

> **迁移与依赖说明**：本技能已复制到豆包用户技能目录（`~/.workbuddy/skills/wangpan-laxin-article/`）；下表 `gzh-design`、`wechat-publisher`、`quark-drive` 是 WorkBuddy 侧第三方技能，未随迁。执行前先核对路径/能力是否可用；缺失时如实告知用户，只做本技能自带脚本能覆盖的步骤。项目工作区 `.workbuddy/`（数据、脚本、台账、记忆）沿用原名。

## 前置准备

确认以下工具路径可用（执行前核对，缺失则如实告知用户）：

| 工具 | 路径 |
|---|---|
| 夸克 CLI | `/Volumes/D/MacData/WorkBuddyData/.workbuddy/skills/quark-drive/scripts/quark_cli.py` |
| 排版校验 | `~/.workbuddy/skills/gzh-design/scripts/validate_gzh_html.py` |
| 预览页生成 | `~/.workbuddy/skills/gzh-design/scripts/wrap_preview.py` |
| 推送 | `~/.workbuddy/skills/wechat-publisher/scripts/node_modules/.bin/tsx` + `scripts/publish.ts` |
| 公众号凭证 | `网盘拉新/公众号账号/<账号>/.env` |
| 网盘拉新根目录 fid | 用 `quark_cli.py list` 查「网盘拉新」目录 fid |

Python 执行：优先用 WorkBuddy 自带 `python3`（含 PIL）；系统 `/usr/bin/python3` 无 PIL。

---

## 步骤 0：选题防重（2026-12-24 用户新规）

写新文章前先读工作区 `.workbuddy/对标库-写作进度.md`（唯一防重复依据）：
- 只能写状态为 `⬜待写` 的新选题；
- 已有 `✅已写` 的选题不重复写（确需重写走台账「是否需重写」流程）；
- 写完立即把该选题状态改为 `✅已写`，填日期与文章链接。

**校验**：进度文件里该选题当前为 `⬜待写`；完成后回读为 `✅已写`。

---

## 步骤 1：抓取对标文章

**用桌面 Chrome UA**（手机 UA 会被微信「失效验证页」拦截）。

```bash
curl -s -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36" \
  -H "Referer: https://mp.weixin.qq.com/" \
  -H "Accept: text/html,application/xhtml+xml" \
  "<文章链接>" -o /tmp/wx.html
```

确认 `grep -c js_content /tmp/wx.html` > 0（正文存在）。用 `scripts/fetch_weixin_article.py` 解析标题、正文、配图 data-src 并下载配图到 `{主题}-配图/`。

**校验**：标题、正文完整；配图全部下载成功（数量与原文一致）。

### 配图去水印（按需）

若原文配图带第三方推广水印（公众号名/素材库名/扫码等），**根据水印特点选方案**，用 `scripts/remove_watermark.py` 处理。不盲目套单一算法，按成本与可靠性排序：

| 水印特点 | 方案 | 命令示例 |
|---|---|---|
| 边缘固定带，裁掉不伤主体 | 裁剪 crop | `remove_watermark.py 图.jpg`（自动检测） |
| 压主体、背景纯色 | 重盖 fill | `remove_watermark.py 图.jpg --region x,y,w,h`（脚本自动判 fill） |
| 压主体、背景复杂 | 修复 inpaint | `remove_watermark.py 图.jpg --region x,y,w,h --method inpaint` |
| 半透明水印叠复杂主体、方差法检测不到 | 裁剪顶部标题区 | `remove_watermark.py 图.jpg --crop-ratio 0.18` |

```bash
# 自动分析每张图的水印特点，只推荐方案不处理
python3 scripts/remove_watermark.py 配图目录/ --analyze

# 自动选方案处理（单张或目录），输出到 干净/ 子目录
python3 scripts/remove_watermark.py 配图目录/

# 半透明水印叠主体，直接裁顶部 18%
python3 scripts/remove_watermark.py 图.jpg --crop-ratio 0.18 --out 配图目录/干净/
```

**校验**：处理后逐张放大目检，确认无水印残留、无主体损伤。排版引用干净图。

---

## 步骤 2：转存夸克资源

**转存前先查资源库，同一份资源复用已有链接（2026-12-16 约定；2026-12-24 边界澄清）**：
先 `smartcanvas.read`（format=blocks）读资源文档 `NuZOhMdkFLKz` 的现有资源名/链接，与本次对标资源比对：
- **确认是同一份资源**（链接一致，或链接不同但 `quark_cli.py peek` 网盘实证目录/文件名相同）→ **直接复用文档里已有的那条链接**写文案，跳过转存/清引流/编号/生成新链接（步骤2-4 全部跳过），不产生第二份重复资源。
- **只是标题/主题相似但网盘实证内容不同** → 不跳过，按全**新资源**走下面转存流程，并在步骤9入库（重名换标题区分）。
- 注意：查库复用的判据是「同一份资源」，不能仅凭重名跳过转存；转存查库也不等于入库查重（入库必加规则见步骤9）。

从对标文提取夸克链接，peek 验证：

```bash
python3 quark_cli.py peek <分享id>      # 验证有效，看顶层内容
python3 quark_cli.py save <分享id> <网盘拉新fid>   # 转存
python3 quark_cli.py list <网盘拉新fid>   # 定位转存后的文件夹/文件 fid
```

**校验**：转存成功；记录转存后 fid（文件夹或单文件）。

---

## 步骤 3：清引流 + 编号

转存后 `list` 内部结构，排查引流：

- 引流话术、公众号名、二维码、扫码加微、第三方平台、网址
- 纯引流文件（如「免费领取1T内存步骤.doc」）→ 删除
- 破解软件/违规内容（如「工具箱」内会员破解）→ 删除
- 配图/封面清引流：封面用 PIL 自绘纯色文字图（1000×426），不截公众号页面；正文配图不得直接来自带公众号名/二维码/扫码引导的公众号截图；原文配图带第三方水印按步骤1去水印并逐张目检
- 文件名/文件夹名带公众号引流词 → 去引流重命名（重命名不改 fid；文件夹名不可删除）；纯引流文件 → 删

**删除安全操作（重要坑）**：
- **严禁**多目标 + `--dir` + `--hard` 一次性删，会误删整包且报 Traceback。
- **正确做法**：逐个 fid 删除、不带 `--dir`、不带 `--hard`（进回收站可恢复）：

```bash
python3 quark_cli.py delete <引流子目录fid> --yes   # 进回收站
```

删除后 `list` 确认剩余内容正常。

**编号**：对文件夹编号重命名（单文件不编号）：

```bash
python3 quark_cli.py rename <fid> "01_<用途名>"
```

**校验**：引流项已删；文件夹已编号；无文件被编号。

---

## 步骤 4：生成免码链接

```bash
python3 quark_cli.py share <fid> --no-pwd   # 必须 --no-pwd
python3 quark_cli.py peek <生成的分享id>     # 验证可读、免码
```

**校验**：链接返回顶层内容正常；无提取码（passcode 为 null）。

**坑**：不带 `--no-pwd` 会生成私密链接 + 随机4位码，必须避免。

---

## 步骤 5：写拉新文案

产出 `{主题}-拉新文案.md`，结构（2026-12-24 顶部双入口新规已并入）：

- 标题（含关键词+卖点）
- 前言（痛点引入）
- **顶部双入口（导语卡片下方、亮点速览上方，固定两卡）**：
  - ① 本篇资源直达：本篇专属二维码 + 免码文字链接 + 转存提示
  - ② 免费资源总库：资源总库二维码 + 腾讯文档链接 `https://docs.qq.com/aio/DTnVaT2hNZGtGTEt6?_fid=NuZOhMdkFLKz`
- 资源清单（表格或列表；合集按分类逐条列，每条对应各自独立免码链接）
- 模板/资源特点
- 适合谁用
- 领取方式（复制链接 → 打开夸克 → 先转存再下载 → 下载使用）
- 温馨提醒
- 版权与免责声明
- **更多资源合集（三件套）**：资源总库二维码 + 大按钮超链接 + 文字链接兜底

**规则**：无提取码行、无朋友圈/微信群短版、夸克链接用自有免码链接（步骤4生成的）；二维码与链接一一对应；文案资源名用网盘实名，不用营销标题前缀+编号。

**校验**：`grep` 确认无原文链接残留、无提取码行、无"朋友圈/短版"字样；顶部双入口两卡与底部三件套齐全；资源总库二维码固定指向 `公共配图/资源总库二维码.png` 对应链接。

---

## 步骤 6：排版

**优先用固定生成器**：项目工作区存在 `.workbuddy/scripts/gen_html.py` 时，用它按当前轮换主题生成 HTML（自动带顶部双入口、二维码缓存与底部「更多资源合集」三件套，主题 key 见生成器；缺失当前主题时再用 `gzh-design` 对应配方渲染）。生成后照旧跑校验。

**主题轮换（2026-12-16 用户裁定，最高优先）**：不再固定摸鱼绿。按 4 套主题顺序循环——① 只此青绿(zhici-qinglv) → ② 摸鱼绿(moyu-green) → ③ 红白色系(red-white) → ④ 石墨极简风(graphite-minimal)。每写一篇取下一套。

轮换进度存于工作区 `.workbuddy/theme-rotation.json`，格式 `{"last_index": 0}`（0..3 对应上述四套）。操作：
1. 读取计数器（不存在则视为 -1）；`next = (last_index + 1) % 4`；
2. 用 `next` 对应的主题调用 `gzh-design` skill（资源盘点/清单类用盘点配方：table + pill-list + ordered-list + 预览图）；
3. 排版完成并校验通过后，回写 `{"last_index": next}`。

已有旧文章不回溯改主题。同一篇文章只用一套主题，不混搭。

产物（标识随主题变）：
- `{名}_排版_{中文名}({标识}).html`（正式，推送用）
- `{名}_排版_{中文名}({标识})_预览.html`（带复制按钮）

**校验**（不可跳过）：

```bash
python3 ~/.workbuddy/skills/gzh-design/scripts/validate_gzh_html.py "<排版html路径>"
python3 ~/.workbuddy/skills/gzh-design/scripts/wrap_preview.py "<排版html路径>"
```

要求 0 ERROR；半角标点 WARNING 也要修到 0 再交付。

---

## 步骤 7：推送草稿箱

调用 `wechat-publisher` skill。多公众号：先 `cd` 到目标账号目录（凭证从该目录 `.env` 读）。

```bash
cd "网盘拉新/公众号账号/<账号>" && \
"$HOME/.workbuddy/skills/wechat-publisher/scripts/node_modules/.bin/tsx" \
"$HOME/.workbuddy/skills/wechat-publisher/scripts/publish.ts" \
"<排版html绝对路径>" \
--title "<文章标题>" \
--author "<账号名>" \
--cover "<封面图绝对路径>" \
--digest "<含关键词的精准摘要，可选但推荐>"
```

**必须传 `--cover`**，否则报 "A cover image is required"。

**推送前配图检查**：微信正文图上限 1MB。若报 "Body image too large"，用 `scripts/compress_images.py` 压缩超限图，并同步更新 HTML 内引用后缀（.png→.jpg 等）。

**校验**：草稿创建成功，返回 media_id；配图全部上传成功。

**注意**：推送是新建草稿，微信不支持原地改正文。需更新文章时重新推送（会产生新草稿）。

### 多图文群发（一次推多篇、每篇独立）

当用户要求「多篇合并发布 / 一起推送 / 头条+次条」时，用 `publish_multi.ts` 一次草稿装 N 篇（最多 8），群发时作为一条推送发出，但每篇仍是独立文章。

先在账号目录写一个清单 JSON（顺序 = 头条 → 次条，头条放转化最高的那篇）：

```json
{
  "author": "木木",
  "articles": [
    { "file": "<排版html绝对路径1>", "title": "<标题1>", "cover": "<封面绝对路径1>", "digest": "<摘要1>" },
    { "file": "<排版html绝对路径2>", "title": "<标题2>", "cover": "<封面绝对路径2>", "digest": "<摘要2>" }
  ]
}
```

```bash
cd "网盘拉新/公众号账号/<账号>" && \
TSX="$HOME/.workbuddy/skills/wechat-publisher/scripts/node_modules/.bin/tsx" && \
SCRIPTS="$HOME/.workbuddy/skills/wechat-publisher/scripts" && \
"$TSX" "$SCRIPTS/publish_multi.ts" "/abs/manifest.json" --dry-run && \
"$TSX" "$SCRIPTS/publish_multi.ts" "/abs/manifest.json"
```

**校验**：`--dry-run` 先看篇目顺序无误 → 实际推送后返回单个 media_id（整组草稿）。每篇正文图/封面独立上传，全部 <1MB。

**上限**：一次草稿最多 8 篇；超 8 篇拆成多个草稿（订阅号每天仅 1 次群发，需分天发）。

---

## 步骤 8：更新台账

把文章信息登记到「公众号文章发布台账.xlsx」（工作区根目录），字段：序号、文章名称、文案文件、排版文件、配图目录、夸克链接、发布公众号、推送状态、草稿media_id、推送日期、是否需重写、重写目标公众号、备注。

后续重写分发到其他公众号时，在对应行更新：是否需重写→是，重写目标公众号→目标号，推送状态→待重写/已重写待推送，推送后更新发布公众号/media_id/日期。

---

## 步骤 9：更新资源库（每次写文章必做）

资源库**只用一份智能文档**，既是唯一数据源、也是读者落地页：

| 文档 | file_id | 用途 |
|---|---|---|
| 免费资源总库·图文版 | `NuZOhMdkFLKz` | 唯一数据源 + 读者落地页，直接在文档里追加资源；文章里的资源入口就指向它 |

链接（长期不变，已发到文章里的旧链接不会失效）：
- `https://docs.qq.com/aio/DTnVaT2hNZGtGTEt6?_fid=NuZOhMdkFLKz`

**操作流程（2026-12-24 新规，最高优先）**：
- 每篇文章的新资源，**直接在智能文档 `NuZOhMdkFLKz` 里追加**，按对应分类（Callout 卡片）添加一行「资源名（超链接）+ 平台/提取码」。
- **表格 `NBrpegPErxzP` 已弃用，不再维护**；不要再把资源录入表格，也不要跑同步脚本。
- file_id/URL 固定不变，已发布文章里的入口链接永久有效。

**新资源一律必须追加资源库（2026-12-24 用户新规，最高优先）**：
- **不得以"重名/已有"为由跳过入库**；不同内容的资源即使标题重名也必须入库，**重名时换标题区分**（如加课名/年级/年份/分类）。
- 判定是否已入库看「**同一份资源**」而非标题相似：同一份资源只是换了新链接 → 复用原条目并另建免码链接，不重复入库；网盘 `peek` 实证内容不同的，一律入库。
- 转存前查库（步骤2）只用于判断是否同一份资源、能否复用链接，不得拿来当跳过入库的借口。

**资源名一律用网盘实名（2026-12-24 用户新规）**：
- 条目标题、文章文案、台账统一用**网盘实际资源文件名**，不加营销标题前缀和编号；改写后必须重新用网盘实名覆盖。
- 名实一致必须 `quark_cli.py peek` 实证：生肖/年份/套数一律以网盘实际为准，不能凭上下文印象判断。
- 同一链接被多篇文案引用时，核对各篇套数/主题是否一致。

**追加后必须核对四维并给结论**：
1. **名实一致**：文档资源名与文章文案/网盘实际内容对得上（必须 peek 实证）。
2. **无引流残留**：不含公众号名、"扫码加微信""关注领更多"等引流词。
3. **平台/提取码正确**：平台标注准确；免码链接不写提取码，带码链接才写。
4. **无错别字/年份错写**。
核对方法：`smartcanvas.read` 读回对应 Callout 区块，与文章文案 md、网盘 peek 结果逐项比对；给用户明确结论（新增几条、更正几条、原因）。

**发布前自检与回读（2026-12-24 新规）**：
- 台账/文章里的每条资源链接逐条检查是否在资源库能查到；**不在库里的必须补**。
- 写入后的 url 字段按 workflow 踩坑处理：先文本写入再改 url 类型；编辑链接后重挂并回读验证。
- 补/改完成后：回读文档确认落地、更新镜像/台账、核对前后计数，确认工具端与镜像端一致。

**为何简化为单文档**：资源每篇文章都在增加，用户在文档里直接追加最省事；双文档+同步脚本的中间层已被用户否决（2026-12-16）。

---

## 踩坑经验汇总

| 场景 | 现象 | 处理 |
|---|---|---|
| 微信反爬 | 抓取返回「失效验证页」/「未知错误」 | 换桌面 Chrome UA（见步骤1） |
| 图床超限 | 推送报 "Body image too large (X MB > 1MB)" | compress_images.py 压缩超限图，同步改 HTML 引用后缀 |
| 夸克删除误删 | 多目标+`--dir`+`--hard` 报 Traceback 且清空整包 | 单条 fid 删除、进回收站（见步骤3） |
| 腾讯文档 url 假成功 | add_records 返回 ok 但链接字段不落地 | 链接先文本写入，再 update_fields 改 url 类型 |
| 推送缺封面 | 报 "A cover image is required" | 必须传 `--cover` |
| 系统 Python 无 PIL | compress 脚本 ModuleNotFoundError | 用 WorkBuddy 自带 python3（含 PIL） |
| 沙箱拦截 | shell 命令带 `/dev/null` 重定向报 exit 127 | 避免 `2>/dev/null`；用 `/bin/ls`、绝对路径 python3 |
| 公众号错误码 | 40164=IP未加白名单；40125=AppSecret失效；40113=封面类型不支持 | 40164 让用户加白名单；40125 后台重置 AppSecret；40113 见下行 |
| 封面上传 40113 unsupported file type | 封面「扩展名 .jpg、实际 WebP/PNG」，微信按扩展名判 MIME 拒绝（正文图上传正常，仅封面失败） | `file -b 封面.jpg` 查真实格式；PIL `Image.open(...).convert('RGB').save('cover.jpg','JPEG',quality=90)` 转真 JPEG，清单 cover 指向转换后的图 |
| 半透明水印检测不到 | 水印叠加复杂主体，方差法检测不到边缘带，自动分析报"需手动指定" | 用 `--crop-ratio 0.18` 裁顶部标题区；或 `--region` 指定后按背景自动选 fill/inpaint |
| 资源库重名跳过 | 旧版“名称相似就跳过入库”，导致新资源漏库 | 新资源必加；重名换标题区分；是否同一份资源靠 peek 实证 |
| 顶部入口缺失 | 旧文案只有资源清单，无二维码/总库入口 | 优先用 `.workbuddy/scripts/gen_html.py`；核对顶部双入口与底部三件套 |
| 对标重复写 | 没查 `.workbuddy/对标库-写作进度.md` 写了 `✅已写` 的题 | 先读进度表，只写 `⬜待写`，写完回填 `✅已写` |
