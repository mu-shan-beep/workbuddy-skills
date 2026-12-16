---
name: wangpan-laxin-article
description: 网盘拉新文章生产全流程编排。当用户要求"写一篇对标公众号文章并推送草稿箱""做网盘拉新文""转存资源写文案发公众号"，或涉及从抓取对标微信文章、转存夸克资源、清引流编号、生成免提取码链接、摸鱼绿排版、推送公众号草稿箱的完整链路时使用。封装步骤顺序、命令模板、校验门禁与踩坑经验，调用 gzh-design / wechat-publisher / quark-drive / tencent-docs 等已有能力完成端到端生产。
agent_created: true
---

# 网盘拉新文章生产

将一篇对标公众号文章，端到端生产为可发布的公众号拉新文案并推送到指定公众号草稿箱。本 skill 负责**流程编排、命令模板、校验门禁与错误回退**，排版、推送、夸克操作分别调用已有 skill 完成，不重复造零件。

## 何时使用

- 用户给一篇对标微信文章链接，要求"写这篇文章"并（最终）推送到公众号
- 用户要求转存夸克资源、清除引流、生成免提取码分享链接、写拉新文案
- 用户要求把已写好的拉新文章排版并推送到公众号草稿箱
- 涉及"网盘拉新""拉新文案""对标文章""推送草稿箱"等表述

## 核心规则（最高优先，执行前必读）

完整规则见 [references/rules.md](references/rules.md)。执行转存与写文案时严格遵守：

1. **清除引流信息**：转存后逐个检查，清除公众号名、二维码、扫码加微、第三方平台、网址、纯引流文件。
2. **只对文件夹编号**：编号对象是文件夹（如 `01_xxx`），严禁对文件编号。文件名带引流的去引流重命名，不算编号。
3. **新建链接一律免提取码**：用 `share <fid> --no-pwd`，文案不写"提取码：xxxx"行。
4. **不放朋友圈/微信群短版**：文案与排版均不写该区块，结语不出现"短版"字样。
5. **排版主题轮换（2026-12-16 用户裁定）**：不再固定摸鱼绿。按固定顺序轮换 4 套主题：**只此青绿 → 摸鱼绿 → 红白色系 → 石墨极简风**，每写一篇取下一套、循环往复。轮换进度记在工作区 `.workbuddy/theme-rotation.json`（`{"last_index": n}`，n=0..3，对应上述顺序）；每次排版前读取并 +1 取模 4，写完回写。已有旧文章不回溯改主题。产物命名随主题变：`{名}_排版_{中文名}({标识}).html`（标识：zhici-qinglv / moyu-green / red-white / graphite-minimal）。调用 gzh-design 时显式指定该主题。

## 主流程（8 步）

详细步骤、命令模板、踩坑经验见 [references/workflow.md](references/workflow.md)。按序执行，每步校验通过再进下一步：

1. **抓取对标文章** — 用桌面 Chrome UA 抓取，解析标题/正文/配图。用 `scripts/fetch_weixin_article.py`。
2. **转存夸克资源** — **转存前先查资源库（步骤9 文档），写过的资源直接复用已有链接、跳过转存**；仅全新资源才：peek 验证 → save 到「网盘拉新」目录 → 定位转存后 fid。
3. **清引流 + 编号** — 检查引流信息并清除（单条 fid、进回收站）；对文件夹编号。
4. **生成免码链接** — `share <fid> --no-pwd`，peek 验证可读。
5. **写拉新文案** — 产出 md，含资源清单、领取方式、自有链接；无提取码行、无短版。
6. **排版** — 调用 `gzh-design` skill，按主题轮换规则（规则 5）取当前主题，生成 HTML + 预览页，过校验脚本，回写轮换计数器。
7. **推送草稿箱** — 调用 `wechat-publisher` skill，带 `--cover`，可选 `--digest` 做摘要 SEO。
8. **更新台账 + 资源库** — ①把文章信息登记到「公众号文章发布台账.xlsx」（按公众号分类，追踪重写分发）；②**直接在智能文档 `NuZOhMdkFLKz`（读者版资源库）里追加新资源**（表格已弃用，不再维护），**追加前先查重**（链接命中/名称主题相似均跳过，实证判重，详见 workflow.md 步骤9）；③**追加后按四维标准核对资源名**（名实一致/无引流/平台提取码正确/无错别字年份错），给用户明确结论（含新增几条、跳过几条及原因）。详见 workflow.md 步骤9。

## 调用已有能力

- **排版**：`gzh-design` skill（盘点/清单配方），主题按规则 5 轮换：只此青绿(zhici-qinglv) / 摸鱼绿(moyu-green) / 红白色系(red-white) / 石墨极简风(graphite-minimal)。产物 `{名}_排版_{中文名}({标识}).html` + `_预览.html`。
- **推送**：`wechat-publisher` skill。命令见 workflow.md，必须传 `--cover`。
- **夸克操作**：`quark-drive` skill 的 `quark_cli.py`（find/list/mkdir/save/share/peek/delete/rename）。
- **腾讯文档**：`tencent-docs` skill。资源库=**智能文档 `NuZOhMdkFLKz`（唯一数据源+读者落地页）**，直接在文档里追加资源；旧表格 `NBrpegPErxzP` 已弃用不再维护。

## 关键脚本

- `scripts/fetch_weixin_article.py` — 抓取对标微信文章，输出标题、正文、配图列表并下载配图。
- `scripts/remove_watermark.py` — 配图去水印：根据水印位置与背景复杂度，自动选择裁剪 / 重盖 / 修复方案。
- `scripts/compress_images.py` — 微信图床 1MB 限制处理：PIL 将超限图压缩转 JPG。

## 校验门禁（不可跳过）

- 抓取后：确认正文与配图完整，配图已下载。
- 转存后：peek 验证链接可读、免码。
- 清引流后：list 确认引流项已删、剩余内容正常。
- 配图去水印后（原文带水印时）：逐张放大目检，确认无水印残留、无主体损伤。
- 排版后：`validate_gzh_html.py` 0 ERROR（半角标点 WARNING 也要修到 0）。
- 推送前：配图均 <1MB（超限先压缩），封面路径正确。
- 推送后：确认草稿创建成功（media_id 已返回）。

## 踩坑要点（详见 workflow.md）

- 微信反爬：手机 UA 被拦截，**必须用桌面 Chrome UA**。
- 图床超限：推送报 "Body image too large"，用 compress_images.py 压缩，同步改 HTML 引用后缀。
- 夸克删除：多目标 + `--dir` + `--hard` 会误删整包，**清引流务必单条 fid、进回收站**。
- 腾讯文档 url 字段：直接写入会"假成功不落地"，先文本写入再改 url 类型。
- 推送：缺 `--cover` 报 "A cover image is required"。
- 去水印：半透明水印叠加在复杂主体上时方差法检测不到，直接用 `remove_watermark.py --crop-ratio 0.18` 裁顶部标题区（详见 workflow.md）。
