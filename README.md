# video-to-summary · 把视频链接扔给 AI，直接出深度总结与报刊长图

> 专为 **腾讯 WorkBuddy、豆包桌面端、字节 Trae、Cursor、Claude** 等 AI Agent 工具打造的免费视频总结技能包（Skill）。
> 不用懂代码，把 B 站视频、几小时直播回放、小宇宙播客或本地录屏扔进去，自动听完全片、保留精确时间点、核对真原话金句、生成可直接发微信群/小红书的高清报刊长图。
>
> 🌐 **宣传主页 & 1 分钟小白安装指南**：**[https://zhangdongming0607.github.io/video-to-summary/](https://zhangdongming0607.github.io/video-to-summary/)**

---

## 一、先看实际效果：扔一条无字幕视频进去，出来什么？

测试输入：随手从手机 B 站复制的一条 `08:29` 无现成字幕视频分享口令（[`BV1BZCMzmExT`](https://www.bilibili.com/video/BV1BZCMzmExT/)）：

- **❌ 普通 AI 默认总结**：“视频回顾了赛前事件，对比了球员特点，分析了战术并呼吁保持好心态……”（全是干巴巴的开会套话，好梗全丢，也不知道精彩片段在第几秒）
- **✅ 装上本 Skill 后自动产出的两样成品**：
  1. **带秒数直跳的真原话总结**（[`summary.md`](./examples/public-case-BV1BZCMzmExT/summary.md)）：点击 `[00:02:56]` 直接跳回 B 站原片那一秒听原声，双引号内金句全部回查听写稿逐字核对（自动把语音识别同音错字 `常数夸` 修回 `长处夸`，绝不瞎编台词）；
  2. **自动排好版的 2 倍超清《报刊风总结长图》**：

<p align="center">
  <img src="site/assets/gpt-illustrated-card.png" alt="带AI手绘报头插画的满血报刊长图" width="48%">
  &nbsp;
  <img src="site/assets/deepseek-demo-card.png" alt="纯文本DeepSeek独立盲测生成的报刊长图" width="48%">
</p>

> **🔍 实测能力界限说明（左图 vs 右图）**：
> - **核心界限只在「报头那张手绘插画」**：如果你的 Agent 工具内置了好用的生图能力——实测 **Gemini（Nano Banana）** 与 **GPT / Codex（内置生图）** 均能直接画出透明底、无乱码文字的温暖报头插画（如左图）；
> - **纯文本模型保底 90 分**：如果你的工具没有生图能力（如右图用纯文本 `DeepSeek Flash` 独立盲测），Skill 会自动跳过插画框走纯净报刊版，**分类分项卡片、数据指标小格、荧光笔真原话对账与版面清晰度完全不打折**！（15 分钟内视频普通默认模型够用；2～3 小时超长直播回放建议切换长文本强模型防漏梗。）

---

## 二、怎么安装？平时要「扔什么」给 Agent 工具？

### 第一步（只做一次）：把技能包装进你的 AI 工具

👉 **[点击直接下载最新 `video-to-summary-skill.zip` 技能包](https://zhangdongming0607.github.io/video-to-summary/assets/video-to-summary-skill.zip)**

| 你正在用的工具 | 1 分钟傻瓜安装方法 |
| :--- | :--- |
| **🟢 腾讯 WorkBuddy** | 打开 WorkBuddy → 左侧点 **「技能（Skills）」** → 点 **「添加技能 → 上传技能」** → 把下载好的 `video-to-summary-skill.zip` 拖进去即可（不用解压）。 |
| **🔵 字节 Trae（含国内版）** | 打开 Trae → 右上角齿轮 **「设置」** → **「规则和技能 → 技能（Skills） → 导入」** → 选中 `video-to-summary-skill.zip` 导入即可。 |
| **🟣 豆包（桌面端 / 网页版）** | **桌面端工作/Agent 模式**：把解压后的技能文件夹拖给它，或直接发下方一步到位口令；<br>**手机/普通网页聊天版豆包**：不能后台抽音频，请看[宣传页底部的纯聊天框 3 步照抄法](https://zhangdongming0607.github.io/video-to-summary/#web-only)。 |
| **🟠 Cursor / Claude / 其他** | 连包都不用手动下，直接复制这句话发给 AI：<br>`请帮我从 https://github.com/zhangdongming0607/video-to-summary 下载并安装 video-to-summary 技能包到全局 skills 目录，缺免费组件也请提示并帮我自动装好。`<br>*(习惯命令行的朋友也可一行装全端：`uvx --from git+https://github.com/zhangdongming0607/video-to-summary video-to-summary install`)* |

### 第二步（平时每次用）：往对话框里扔这一句 + 视频链接

装好后，不管是 **B 站视频链接**、**手机复制的整段 `b23.tv` 分享口令**、**小宇宙播客链接**，还是电脑里的 **`.mp4/.mp3/.m4a` 本地录屏录音**，直接扔进对话框：

```text
用 video-to-summary 技能帮我把下面这条视频转成文字总结，要求保留精确时间点、核对双引号原话不瞎编，并生成一张报刊风高清总结长图：
【在这里粘贴视频链接，或直接把本地视频文件拖进来】
```

---

## 三、需要额外的付费工具和额外步骤吗？（大白话清单）

1. **额外付费工具：¥ 0 元（完全不用！）**
   - **提取视频声音**：免费（免登录，不用开视频网站大会员）。
   - **语音转成文字**：免费（直接用你自己电脑在本地离线听写，**不用**去讯飞、阿里云或 OpenAI 充钱买语音时长包，**不用填任何 API Key**）。
   - **生成报刊长图**：免费（自动调用你电脑自带的 Chrome 或 Edge 浏览器排版截图，不用买设计会员）。
   - **唯一用到的额度**：只有你正在用的那个 AI 工具本身的对话额度（如 WorkBuddy、Trae 国内版、豆包自带的免费额度就够跑）。
2. **唯一的首次额外步骤（仅第一次约 2 分钟）**：
   - 第一次跑的时候，AI 需要调用两个免费的开源听写小组件（`FFmpeg` 和 `uv`）并自动下载一次免费离线语音包（约 1.5GB，只下第一回，之后断网也能转文字）。
   - **不用自己敲命令找安装包**：如果电脑里还没装，AI 会用大白话问你*“要不要帮你免费自动装好？”*，你回一句**“好”**等两分钟，以后每次发链接就全自动秒跑了！

---

## 四、技术原理与工程细节（供感兴趣的人选看）

如果你好奇：
- 为什么直接贴 B 站链接给普通网页 AI 会拿不到字幕甚至报 `HTTP 567`？
- 3 小时的直播歌回是怎么过滤唱歌歌词与伴奏幻觉、确保后半场不漏梗的？
- 《番薯号外小报》的四棒接力防幻觉对账是怎么实现的？

👉 请阅读独立拆出的工程原理页：**[技术原理与防翻车拆解 (how-it-works.html)](https://zhangdongming0607.github.io/video-to-summary/how-it-works.html)**，或直接查看公开实测数据集 [`examples/public-case-BV1BZCMzmExT/`](./examples/public-case-BV1BZCMzmExT/) 与核心规则 [`SKILL.md`](./SKILL.md)。

## License

[MIT](./LICENSE)
