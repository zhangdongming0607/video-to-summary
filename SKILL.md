---
name: video-to-summary
description: >-
  将 B 站视频（含 b23.tv 分享口令、直播回放、多 P 视频）、小宇宙播客、YouTube 链接或本地音视频文件，
  免登录提取轻量纯音频并转写为带精确秒数时间戳的文字稿（transcript.tsv），再经“分段去噪摘录 → 去班味深度总结 →
  原话逐句核对防幻觉”生成结构化总结，并可渲染 2 倍超清报刊风分享长图（PNG）。当用户发来视频/播客链接或本地音视频，
  要求转文字、做省流总结、提炼直播高光或生成总结卡片/长图时使用。
---

# 视频/播客转文字与防幻觉总结规范（video-to-summary）

当你收到用户的视频链接、手机分享口令、播客链接或本地音视频文件时，**请立即按本规范执行，不要跳步，不要自行猜测**。

---

## 一、前置环境自检（照顾零基础用户：缺什么用大白话询问并代装）

**重要沟通原则**：使用本技能的用户大多是不懂底层代码的普通用户（在腾讯 WorkBuddy、字节 Trae、豆包桌面端、Cursor 或 Claude 中调用）。切忌向用户抛出一堆技术术语或报错堆栈！

执行脚本前，先静默检查本机是否具备以下 3 个免费基础工具：

```bash
python3 --version && ffmpeg -version | head -n 1 && uv --version
```

- **若全部存在**：直接进入下方工作流，无需打扰用户。脚本会通过 `uv` 自动拉起隔离的免费离线语音识别模型（Apple 芯片自动用 `mlx-whisper`，Windows / Linux / Intel Mac 自动用 `faster-whisper`），无需用户手动配置 Python 环境，也无需任何付费 API Key。
- **若缺少 `ffmpeg` 或 `uv`**：请用通俗友好的大白话告诉用户：
  > *“第一次使用视频转文字功能，需要在电脑上安装两个免费的开源小工具（用于提取视频声音和离线语音识别，完全免费、不绑卡）。需要我现在自动帮你安装好吗？”*
  经用户同意后，按系统自动执行安装并继续任务：
  - **macOS**：`brew install ffmpeg uv`
  - **Windows（PowerShell）**：`winget install --id Gyan.FFmpeg -e` 与 `winget install --id astral-sh.uv -e`
- **若需渲染报刊风长图（PNG）**：自动调用本机已有的 **Google Chrome** 或 **Microsoft Edge** 浏览器，无需额外付费工具。
- **零克隆直跑兜底**：如果用户只是把本 `SKILL.md` 的在线链接或口令发给你、本机尚未下载配套 `scripts/` 脚本，请先自动把仓库克隆到临时目录再运行脚本（无需让用户手动操作）：
  `git clone --depth 1 https://github.com/zhangdongming0607/video-to-summary.git /tmp/video-to-summary-skill`

---

## 二、红线边界：✅ 必须要做什么 vs ❌ 绝对不要做什么

### ✅ 必须要做什么（DO）
1. **必须先拿完整带秒数文字稿再动笔**：统一运行 `scripts/prepare_transcript.py` 生成 `meta.json` 与 `transcript.tsv`，并检查 `transcript.tsv` 最后一行的时间戳是否接近视频总时长（确保转写覆盖了**整支视频**）。
2. **超过 35 分钟的长视频必须先分段摘录去噪**：长录播或长网课不可一口气笼统总结，必须按每 20～30 分钟切段通读，先整理出带 `HH:MM:SS` 的干净摘录，剔除纯唱歌歌词与伴奏期间的语音识别幻觉词（如“优优独播剧场”“请不吝点赞订阅”“字幕by…”），确保中后段内容不遗漏。
3. **必须按逻辑重组并附精确时间戳**：告别流水账，按议题模块（干货视频）或高光故事点（直播杂谈）组织，每条核心结论或故事末尾**必须标明 `[HH:MM:SS]` 时间戳**（B 站视频可同步附上直跳链接 `https://www.bilibili.com/video/<BVID>/?t=<秒数>`）。
4. **双引号原话必须逐句回查 `transcript.tsv` 对账**：凡是放进 `“...”` 或 `<q>...</q>` 里的金句，必须在原始转写稿对应秒数处找到原句——**只允许修正明显的同音错别字**（例如把球评里的 `看半脸` 修回 `看曼联`、`常数夸` 修回 `长处夸`），听不清原词的地方改用不带引号的间接叙述。
5. **渲染长图后必须肉眼打开检查**：调用 `scripts/render_card.py` 生成 PNG 后，必须用读图工具查看图片，确认报头不折行、文字不溢出、底部未截断后再交付给用户。

### ❌ 绝对不要做什么（DO NOT）
1. **不要只看网页标题、简介或评论区就脑补总结**：没拿到完整字幕或音频转写前，严禁输出任何假装看过视频的摘要。
2. **不要对未登录 B 站链接裸跑默认 `yt-dlp` 下音轨**：B 站未登录接口只返回弹幕不返回 AI 字幕，且直接裸跑默认 `yt-dlp` 极易触发 CDN `HTTP Error 567` 连续重试失败；必须使用本技能内置的分片 Range 下载器 `scripts/prepare_transcript.py`。
3. **不要去下载几个 GB 的高清视频流**：语音转写只需要人声音轨（1 小时纯音频仅 25～45 MB），严禁无故拉取 1080P/4K 视频浪费用户带宽与磁盘。
4. **不要写成“领导开会纪要”公文腔**：严禁出现“作者首先介绍了背景，随后探讨了若干问题，最后表达了积极展望”这类零信息量废话；必须直接写出具体结论、案例、比喻或数字。
5. **不要把 AI 自己润色或拼凑的话塞进双引号**：严禁篡改说话人句式，严禁把前后相隔很远的两句话硬拼成一句“原话”。
6. **不要把本地音频悄悄上传到第三方云端**：默认一律走本机离线 Whisper 转写；仅在用户主动配置 `DASHSCOPE_API_KEY` 并显式同意使用云端加速时才传 `--backend dashscope`。

---

## 三、标准四步执行流程

### 第 1 步：一键取音与带时间戳转写

选定独立工作目录 `<WORK_DIR>`（如 `/tmp/v2s-<短标识>`），执行 [prepare_transcript.py](./scripts/prepare_transcript.py)：

```bash
python3 "<SKILL_DIR>/scripts/prepare_transcript.py" "<视频链接、手机分享口令或本地文件路径>" -o "<WORK_DIR>"
```

- 支持直接传入手机复制的整段分享文案（如 `【标题-哔哩哔哩】 https://b23.tv/xxxx`）、分 P 链接（`?p=2`）、小宇宙单集链接、YouTube 链接或本地 `.mp4/.mov/.mp3/.m4a/.wav`。
- 可选参数：`--language zh|en|yue|auto`（默认 `zh`）、`--backend auto|mlx|faster|dashscope`（默认 `auto`）、`--cookies cookies.txt`。
- **检查点**：读取 `<WORK_DIR>/meta.json`，核对 `duration_hms`、`segment_count`，并确认 `<WORK_DIR>/transcript.tsv`（四列：`开始秒\t结束秒\tHH:MM:SS\t文字`）首尾完整。

### 第 2 步：全量通读与场记去噪

- **时长 ≤ 35 分钟**：从头到尾完整读取 `<WORK_DIR>/transcript.tsv` 每一行。
- **时长 > 35 分钟**：分段读取全文，先写出 `<WORK_DIR>/excerpt.md`，将纯歌词、静音重复幻觉剔除，按时间顺序保留全部实质讨论与聊天梗。

### 第 3 步：撰写深度总结 + 原话防幻觉核对

阅读 [prompts-and-card.md](./references/prompts-and-card.md) 中的详细体例模板：
- **干货网课 / 播客访谈 / 行业球评影评** → 使用 **模式 A（逻辑重组深度省流版）**。
- **直播回放 / 歌回杂谈 / 娱乐切片** → 使用 **模式 B（高光号外小报版）**。
- 对照 `transcript.tsv` 完成双引号原话与 `[HH:MM:SS]` 秒数逐条核验，将成稿保存至 `<WORK_DIR>/summary.md`。

### 第 4 步（按需或用户要求出图时）：渲染 2 倍超清报刊风长图（自动适配有无生图工具）

参照 [prompts-and-card.md](./references/prompts-and-card.md) 中的 `1080px` 报刊 HTML 骨架生成 `<WORK_DIR>/card.html`：

- **自动判断头图模式（生图能力自适应）**：
  - **若你当前环境内置了可用的 AI 生图工具**（如 Gemini / Nano Banana 生图、Codex 内置 `image_gen` / GPT Image、豆包生图等）：请先调用内置生图工具生成一张贴合本期视频核心梗的**暖白纸底（`#fffdf7`）或透明底、深棕单线简笔手绘风报头插画**（保存为 `<WORK_DIR>/hero.png`），**画面中严禁出现任何文字、字母或数字**，将其嵌入报头下方的 `.hero-box` 中。
  - **若你当前环境没有内置 AI 生图工具**（如纯文本 DeepSeek、默认未挂生图的 Cursor / Claude Code / WorkBuddy / Trae）：不要报错，也**严禁用简陋的几何 SVG 硬凑插画**，直接省略 `.hero-box` 走纯净字体报刊卡片版（可在卡片内用 CSS 数据指标小格丰富视觉）。

随后调用 [render_card.py](./scripts/render_card.py)：

```bash
python3 "<SKILL_DIR>/scripts/render_card.py" "<WORK_DIR>/card.html" "<WORK_DIR>/summary-card.png" --height 12000
```

打开 `summary-card.png` 视觉自检（确认报头无折行、插画底色与报纸无缝融合无黑边、底部未截断）后，把文字总结与长图路径一并交付给用户。
