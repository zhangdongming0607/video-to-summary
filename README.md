# video-to-summary · 视频/播客转文字与防幻觉总结全流程

> 把 B 站视频（含 `b23.tv` 分享口令、几小时直播回放、分 P 视频）、小宇宙播客、YouTube 链接或本地音视频，变成**带精确秒数时间戳、逐句核对过原话、拒绝“领导开会腔”的深度总结 + 报刊风高清分享长图**。
>
> 🌐 **在线交互演示站 & 零基础图文教程**：**[https://zhangdongming0607.github.io/video-to-summary/](https://zhangdongming0607.github.io/video-to-summary/)**

---

## 一眼看懂：最后做出来是什么样？（公开实测案例）

以一条无 CC 字幕的真实 B 站视频（[`BV1BZCMzmExT`](https://www.bilibili.com/video/BV1BZCMzmExT/)，时长 `08:29`）为例，直接把手机复制的分享口令扔给装好本 Skill 的 AI：

- **① 免登录抽纯音轨**：`8.4 秒` 拉下 `3.98 MB` 轻量音频（自动走 `1MB Range` 分片请求，绕开常规 `yt-dlp` 裸拉 B 站音轨必撞的 `HTTP Error 567`）；
- **② 本地离线转写**：`17.6 秒` 经 `mlx-whisper` 转出完整 **308 句**带精确秒数文本（[`transcript.tsv`](./examples/public-case-BV1BZCMzmExT/transcript.tsv)）；
- **③ 原话防幻觉对账**：AI 对照原始转写逐句核验双引号金句（[`quote-check.md`](./examples/public-case-BV1BZCMzmExT/quote-check.md)，修正 `常数夸→长处夸`、`球伤→球商` 等语音同音错字，模糊词绝不硬塞引号）；
- **④ 输出带秒数直达链接的文字笔记（[`summary.md`](./examples/public-case-BV1BZCMzmExT/summary.md)）+ 自动渲染 2 倍超清报刊长图**：

<p align="center">
  <img src="examples/public-case-BV1BZCMzmExT/summary-card.png" alt="公开案例报刊风总结长图" width="680">
</p>

👉 查看该案例全部中间文件与核对记录：[examples/public-case-BV1BZCMzmExT/](./examples/public-case-BV1BZCMzmExT/)

---

## 全景流程图：一条视频经历了哪五步？

```mermaid
flowchart LR
    A["1. 输入源解析<br/>B站/b23口令/小宇宙/本地视频<br/>免登录分片直取纯音频"] --> B["2. 16kHz 降维与分窗转写<br/>Mac: mlx-whisper<br/>Win/Linux: faster-whisper"]
    B --> C["3. 场记分段去噪<br/>筛除唱歌纯歌词与伴奏幻觉<br/>保留中后段完整干货/口播"]
    C --> D["4. 去班味撰稿 + 原话对账<br/>按逻辑重组并绑 HH:MM:SS<br/>双引号逐句回查 transcript.tsv"]
    D --> E["5. 报刊长图渲染（可选）<br/>1080px HTML 模板<br/>Chrome/Edge 2x 超清裁边截图"]
```

---

## 你需要准备什么？（按人群对号入座）

| 你的使用方式 | 需要准备什么 | 耗时与门槛 |
| :--- | :--- | :--- |
| **路线一：我有 AI 编程/桌面助手**<br>（Claude Code / Cursor / Codex / Trae / Antigravity） | 本机装有 **`Python 3.9+`**、**`FFmpeg`**、**`uv`**（出长图需有 Chrome 或 Edge 浏览器）。不用手动配 Python 虚拟环境，脚本会自动拉起隔离语音模型！ | **装一次永久一句话调用** |
| **路线二：纯零基础小白（不敲代码）** | 电脑装免费无广告图形软件 **[Bili23-Downloader](https://bili23.scott-sloan.cn/doc/releases.html)**（只勾下载音频流）+ **[通义听悟](https://tingwu.aliyun.com)** / **飞书妙记**（导出勾选时间戳）+ 任意大模型聊天框（Kimi / 豆包 / DeepSeek / Gemini） | **0 代码，看在线图文站 3 分钟上手** |

<details>
<summary>💡 路线一缺 <code>ffmpeg</code> 或 <code>uv</code> 怎么一键安装？（点此展开）</summary>

- **macOS**：
  ```bash
  brew install ffmpeg uv
  ```
- **Windows（PowerShell）**：
  ```powershell
  winget install Gyan.FFmpeg
  winget install astral-sh.uv
  ```
</details>

---

## 怎么把这个 Skill 扔给你的 AI 用？（三种方式任选）

### 方式 A：零安装！直接复制一句话扔进 AI 对话框（最快）

哪怕你还没安装任何插件，直接把下面这段话发给 **Claude Code / Cursor / Codex / Trae / Antigravity**：

```text
请先完整阅读 https://raw.githubusercontent.com/zhangdongming0607/video-to-summary/main/SKILL.md ，严格遵守其中的「必须要做什么」与「绝对不要做什么」，帮我把下面这条视频转成带精确时间戳、核对过原话的深度总结，并渲染一张报刊风高清总结长图：
【在这里粘贴视频链接、b23.tv 分享口令或本地文件路径】
```

### 方式 B：`uvx` 一行命令永久安装到本机所有 AI 助手（推荐）

无需克隆仓库，直接运行：

```bash
uvx --from git+https://github.com/zhangdongming0607/video-to-summary video-to-summary install
```

它会自动把 `SKILL.md`、转写脚本与排版脚本装进 `~/.claude/skills/`、`~/.cursor/skills/`、`~/.codex/skills/` 和 `~/.agents/skills/`，并自动体检本机 `ffmpeg` / `uv` / 浏览器状态。装好后在任意目录对 AI 说 **“帮我总结这个视频：<链接>”** 即可自动触发！

只装单个目标或单独做环境体检：

```bash
uvx --from git+https://github.com/zhangdongming0607/video-to-summary video-to-summary install --target claude
uvx --from git+https://github.com/zhangdongming0607/video-to-summary video-to-summary check
```

### 方式 C：直接克隆本仓库并用 AI 打开

本仓库根目录自带 [`SKILL.md`](./SKILL.md)、[`CLAUDE.md`](./CLAUDE.md) 与 [`AGENTS.md`](./AGENTS.md)，直接 `git clone` 后用 Claude Code 或 Cursor 打开本目录发视频链接即可工作：

```bash
git clone https://github.com/zhangdongming0607/video-to-summary.git
cd video-to-summary
```

---

## 扔进 AI 后，规范了哪些「要做什么」与「不要做什么」？

核心规则定义在 [`SKILL.md`](./SKILL.md)，确保 AI 拿到手立刻守规矩、不翻车：

| ✅ 必须要做什么（DO） | ❌ 绝对不要做什么（DO NOT） |
| :--- | :--- |
| **1. 先跑完整转写再动笔**：调 `prepare_transcript.py` 产出四列 `transcript.tsv`，核对末尾秒数覆盖整支视频。 | **1. 严禁看标题盲猜**：没拿到字幕或音频转写前，绝不凭标题和简介编造内容。 |
| **2. 超 35 分钟视频必做分段摘录**：按 20～30 分钟切段去噪，筛掉纯唱歌歌词与伴奏幻觉词（如“优优独播剧场”），保住中后段干货。 | **2. 严禁裸跑默认 `yt-dlp` 拉无登录 B 站音轨**：会撞 CDN `HTTP 567` 失败；必须走内置分片 Range 下载器。 |
| **3. 按逻辑模块重组并绑死秒数**：每条结论或故事必须标注 `[HH:MM:SS]` 时间戳（B 站附 `?t=秒数` 直跳锚点）。 | **3. 严禁乱下几个 G 的高清视频流**：转文字只需纯音轨（1 小时仅约 30MB）。 |
| **4. 双引号原话逐句对账**：引号内金句必须回查 `transcript.tsv`（只修同音错字，模糊词改为无引号叙述）。 | **4. 严禁写“领导开会纪要”与伪造金句**：禁止“作者探讨了XX”套话，禁止把概括句塞进双引号。 |
| **5. 渲染长图后必须肉眼验图**：调用 `render_card.py` 出图后必须读图检查报头无折行、底部无截断。 | **5. 严禁私自上传本地隐私音频**：默认一律走本机离线 Whisper 转写。 |

---

## 零代码群友一图流省流海报（可直接保存转发）

不敲命令行的朋友，除了访问 **[在线图文教程站](https://zhangdongming0607.github.io/video-to-summary/)** 一键复制 Prompt 模板外，也可以直接保存下面这张一图流长图：

<p align="center">
  <img src="site/assets/guide-poster.png" alt="零基础三步把长视频变成神仙总结" width="680">
</p>

---

## 目录说明

```text
SKILL.md                             AI 核心行动规范（环境检查 + DO/DO NOT + 四步流程）
scripts/prepare_transcript.py        免登录取纯音频 + 本地 MLX / Faster-Whisper / 百炼转写
scripts/render_card.py               1080px HTML 渲染为 2 倍超清自动裁边长图 PNG
references/prompts-and-card.md       干货/直播双体例写作规范、原话对账表与报刊 HTML 骨架
examples/public-case-BV1BZCMzmExT/   公开实测完整案例（meta + 308句转写 + 核对表 + 总结 + 长图）
site/                                GitHub Pages 静态演示网站源码
src/video_to_summary_cli/            `uvx ... video-to-summary install/check` 命令行安装器
tests/                               仓库完整性与隐私脱敏自检单测
```

## License

[MIT](./LICENSE)
