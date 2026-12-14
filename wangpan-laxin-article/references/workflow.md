# 生产流程详解（8 步）

本文件是网盘拉新文章生产的详细操作指南，含每步命令模板、校验点与踩坑经验。命令中的路径按本机实际环境，执行前确认存在。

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

产出 `{主题}-拉新文案.md`，结构：

- 标题（含关键词+卖点）
- 前言（痛点引入）
- 资源清单（表格或列表）
- 模板/资源特点
- 适合谁用
- 领取方式（复制链接 → 打开夸克 → 先转存再下载 → 下载使用）
- 温馨提醒
- 版权与免责声明
- 更多资源合集（腾讯文档链接，可选）

**规则**：无提取码行、无朋友圈短版、夸克链接用自有免码链接（步骤4生成的）。

**校验**：`grep` 确认无原文链接残留、无提取码行、无"朋友圈/短版"字样。

---

## 步骤 6：排版

调用 `gzh-design` skill，用**摸鱼绿**主题。资源盘点/清单类用盘点配方（table + pill-list + ordered-list + 预览图）。

产物：
- `{名}_排版_摸鱼绿(moyu-green).html`（正式，推送用）
- `{名}_排版_摸鱼绿(moyu-green)_预览.html`（带复制按钮）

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

---

## 步骤 8：更新台账

把文章信息登记到「公众号文章发布台账.xlsx」（工作区根目录），字段：序号、文章名称、文案文件、排版文件、配图目录、夸克链接、发布公众号、推送状态、草稿media_id、推送日期、是否需重写、重写目标公众号、备注。

后续重写分发到其他公众号时，在对应行更新：是否需重写→是，重写目标公众号→目标号，推送状态→待重写/已重写待推送，推送后更新发布公众号/media_id/日期。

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
| 公众号错误码 | 40164=IP未加白名单；40125=AppSecret失效 | 40164 让用户加白名单；40125 到后台重置 AppSecret |
| 半透明水印检测不到 | 水印叠加复杂主体，方差法检测不到边缘带，自动分析报"需手动指定" | 用 `--crop-ratio 0.18` 裁顶部标题区；或 `--region` 指定后按背景自动选 fill/inpaint |

