# 写作规范、防幻觉核对与报刊长图 HTML 模板

## 一、双体例写作规范

### 模式 A：干货省流深度笔记（网课 / 访谈 / 播客 / 行业分享 / 球评影评）

- **拒绝“领导开会纪要”**：严禁写“作者首先介绍了背景，随后探讨了原因，最后表达了展望”这种零信息量套话。直接写出**具体结论、论据对比、生动比喻、关键数字或实操方法**。
- **按逻辑模块重组**：把前后散落的同一主题归并为 4～7 个核心版块，每个版块包含：
  - `栏目签`（如 `核心观点`、`深度拆解`、`反常识洞见`、`实操方法`、`避坑指南`）
  - `一句话狠标题`（直击结论）
  - `起始时间戳 [HH:MM:SS]`（若是 B 站视频，Markdown 版可同步写成可点击时间锚点 `[HH:MM:SS](https://www.bilibili.com/video/BVxxx/?t=秒数)`）
  - `正文与原话引用`（保留说话人最鲜活的比喻与金句）

### 模式 B：直播高光号外小报（歌回 / 杂谈直播 / 游戏实况 / 娱乐切片）

- **先筛噪音再写梗**：自动剔除纯唱歌歌词与伴奏期间 ASR 幻觉词（如“优优独播剧场”“请不吝点赞订阅”“字幕by”“谢谢观看”及同一词连续重复十余次）。
- **串起前因后果**：找出全场最有意思的 5～8 个故事点（立 flag 光速打脸、口误救场、连环八卦、弹幕互怼、宠物入镜等），外加 3～5 条一句话边角快讯。
- **报刊栏目感**：使用 `头版头条`、`吃瓜速报`、`名场面回放`、`生活情报`、`边角快讯` 等小报栏目签，语气鲜活自然。

---

## 二、逐句防幻觉核对清单（出稿前必查）

1. **引号铁律**：正文中所有放进 `“...”` 或 `<q>...</q>` 里的句子，必须在 `transcript.tsv` 中找到对应秒数的原话。
   - 允许修正明显的语音识别同音错字（例如把足球视频里的 `看半脸` 修正为 `看曼联`、`常数夸` 修正为 `长处夸`、`身材伪安` 修正为 `身材伟岸`）。
   - **严禁**把自己的总结概括塞进双引号，**严禁**把相隔甚远的两句话硬拼成一句“原话”。找不到原文出处的引号，一律改为间接叙述并去掉引号。
2. **时间戳核验**：每条要点标注的 `[HH:MM:SS]` 必须与 `transcript.tsv` 第三列时间一致（误差不超过数秒），绝不凭印象编造时间。
3. **中后段覆盖检查**：核查总结条目是否覆盖到了视频后半段（50%～100% 进度区间），防止“虎头蛇尾”。

---

## 三、报刊风总结长图 HTML 骨架（宽 1080px，适配 `render_card.py`）

需要生成分享长图时，将核对后的内容填入以下 HTML 结构保存为 `card.html`，再运行 `render_card.py card.html summary-card.png`：

```html
<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=ZCOOL+KuaiLe&display=swap" rel="stylesheet">
<style>
:root{
  --bg:#f9efd2; --paper:#fffdf7; --ink:#523e2e; --sub:#856f5c;
  --line:#dccaa8; --line-dark:#6b523e;
  --orange:#d97236; --purple:#7a599c; --blue:#4d7a94; --sage:#4f856f;
  --hl-yellow:#fce297; --hl-peach:#f9d8c4; --hl-blue:#d7e8f0; --hl-lilac:#eadcf7;
  --hand:'ZCOOL KuaiLe','Yuanti SC','YouYuan','PingFang SC','Microsoft YaHei',sans-serif;
  --font:'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;
}
*{box-sizing:border-box}
html,body{margin:0;background:var(--bg)}
body{width:1080px;font-family:var(--font);color:var(--ink)}
.page{padding:52px 54px 72px}
.masthead{text-align:center}
.edition-bar{
  display:flex;align-items:center;justify-content:space-between;gap:14px;white-space:nowrap;
  border-top:3.5px solid var(--ink);border-bottom:1.5px solid var(--ink);
  padding:10px 6px;font-family:var(--hand);font-size:21px;letter-spacing:1px;color:var(--sub);
}
.edition-bar .mid{color:var(--ink);font-size:23px;letter-spacing:2px}
.edition-bar .mid span{color:var(--orange)}
h1{
  font-family:var(--hand);font-weight:normal;font-size:68px;line-height:1.16;
  margin:22px 0 12px;letter-spacing:2px;color:var(--ink);
}
h1 .accent{color:var(--orange)}
.sub-rule{
  font-size:25px;color:var(--sub);padding-bottom:18px;border-bottom:2px dashed var(--line);
}
.hero-box{
  display:flex;justify-content:center;align-items:center;margin:18px 0 8px;
}
.hero-box img{
  display:block;max-width:760px;width:100%;height:auto;border-radius:16px;
}
.lead{
  display:flex;align-items:flex-start;gap:16px;background:var(--paper);
  border:2px dashed var(--line-dark);border-radius:20px;
  padding:20px 26px;margin:22px 0 26px;font-size:26px;line-height:1.6;
}
.lead-tag{
  flex:none;font-family:var(--hand);font-size:23px;color:#fff;
  background:var(--orange);border-radius:10px;padding:4px 14px;margin-top:2px;
}
.headline-card{
  background:var(--paper);border:2.2px solid var(--ink);border-radius:24px;
  padding:28px 34px 30px;margin-bottom:24px;box-shadow:0 8px 0 #e5d5b3;
}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin-bottom:28px}
.col-card{
  background:var(--paper);border:2px solid var(--line-dark);border-radius:22px;
  padding:24px 26px 26px;box-shadow:0 7px 0 #e5d5b3;display:flex;flex-direction:column;
}
.card-head{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:10px}
.kicker{
  font-family:var(--hand);font-size:21px;letter-spacing:1px;color:#fff;
  border-radius:999px;padding:4px 15px;flex:none;
}
.k-orange{background:var(--orange)} .k-blue{background:var(--blue)}
.k-purple{background:var(--purple)} .k-sage{background:var(--sage)}
.ts{
  margin-left:auto;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;
  font-size:20px;font-weight:700;color:var(--sub);background:#f3ead3;
  border-radius:8px;padding:3px 10px;
}
.card-title{font-family:var(--hand);font-size:36px;line-height:1.2;color:var(--ink);margin:4px 0 12px}
.headline-card .card-title{font-size:42px}
p.body{margin:0;font-size:25.5px;line-height:1.72;color:var(--ink)}
.headline-card p.body{font-size:28px;line-height:1.75}
q{
  quotes:"“" "”";font-weight:600;
  background:linear-gradient(transparent 58%, var(--hl-yellow) 58%, var(--hl-yellow) 93%, transparent 93%);
  padding:0 2px;
}
.flashes{
  background:var(--paper);border:2px solid var(--line-dark);border-radius:22px;
  padding:22px 28px;margin-bottom:32px;box-shadow:0 7px 0 #e5d5b3;
}
.flashes h2{font-family:var(--hand);font-size:32px;margin:0 0 14px;color:var(--orange)}
.flash-list{display:grid;grid-template-columns:1fr 1fr;gap:14px 26px;font-size:23.5px;line-height:1.6}
.colophon{border-top:2px solid var(--ink);padding-top:20px;text-align:center;font-size:22px;color:var(--sub)}
</style>
</head>
<body>
<div class="page">
  <header class="masthead">
    <div class="edition-bar">
      <span>视频省流号外 · YYYY.MM.DD</span>
      <span class="mid"><span>★</span> 重点全留 · 原话核对 <span>★</span></span>
      <span>时长 MM:SS · UP主/来源</span>
    </div>
    <h1>主标题写这里<span class="accent">点睛关键词</span></h1>
    <div class="sub-rule">副标题一句话概括整支视频核心价值</div>
  </header>
  <!-- 若当前环境支持 AI 生图工具（如 Nano Banana / GPT Image），在此放入无文字简笔插画 hero.png；无生图工具则直接删掉此块 -->
  <!-- <div class="hero-box"><img src="hero.png" alt=""></div> -->
  <div class="lead">
    <span class="lead-tag">核心省流</span>
    <div>导语写这里：两三句话讲透整条视频最值得看的主线结论。</div>
  </div>
  <!-- 头条大卡 + 双栏分卡 + 金句快讯 -->
  <footer class="colophon">基于完整语音转写与原话核对生成 · 点击对应时间戳可回看原片</footer>
</div>
</body>
</html>
```
