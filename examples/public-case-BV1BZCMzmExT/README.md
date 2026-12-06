# 公开实测案例：`BV1BZCMzmExT` 全流程输入与产出对照

本目录完整保留了一次端到端真实运行的所有中间数据与最终产物，直观展示 **“扔一条无字幕 B 站视频进去，每一步跑出了什么、最后做出来是什么样”**。

## 1. 输入（模拟手机端直接复制的分享口令）

```text
【看曼联学做人：少索取多肯定，哄对情绪才有惊喜-哔哩哔哩】 https://www.bilibili.com/video/BV1BZCMzmExT/?share_source=copy_web
```

- **视频时长**：`08:29`（`509.49 秒`）
- **难点特征**：未登录状态下 B 站仅返回弹幕 XML、无现成 AI 字幕；直接用常规 `yt-dlp` 裸拉音轨会触发 CDN `HTTP Error 567` 失败；口语中含有大量球星译名、北方俚语比喻与语音识别同音词。

## 2. 执行命令

```bash
python3 scripts/prepare_transcript.py \
  "【看曼联学做人：少索取多肯定，哄对情绪才有惊喜-哔哩哔哩】 https://www.bilibili.com/video/BV1BZCMzmExT/?share_source=copy_web" \
  -o examples/public-case-BV1BZCMzmExT
```

## 3. 逐步耗时与本目录文件清单

| 阶段 | 耗时 | 对应产物文件 | 说明 |
| :--- | :--- | :--- | :--- |
| **① 免登录抽纯音轨** | `8.4 秒` | [meta.json](./meta.json) | 自动走 1MB Range 分片请求拉下纯音频（仅 **`3.98 MB`**，无需下载上百 MB 视频画面） |
| **② 本地离线语音转写** | `17.6 秒` | [transcript.tsv](./transcript.tsv) | `mlx-whisper (whisper-large-v3-turbo)` 完整转出 **`308 句`** 带精确秒数文本（`00:00:00` ~ `00:08:29` 零遗漏） |
| **③ 原话防幻觉对账** | AI 复核 | [quote-check.md](./quote-check.md) | 逐句核对双引号金句：修正 `常数夸→长处夸`、`球伤→球商` 等同音错字，拦截模糊词不入引号 |
| **④ 去班味结构化总结** | AI 成稿 | [summary.md](./summary.md) | 按“赢球动因 → 可复制/不可复制拆解 → 处世哲学”重组，每条附带可点击跳回原片对应秒数的锚点 |
| **⑤ 报刊风长图渲染** | `3.2 秒` | [card.html](./card.html) → [summary-card.png](./summary-card.png) | `1080px` 报刊模板经无头浏览器 2 倍超清截图并自动裁边，产出 `2160×3646` 分享长图 |

## 4. 最终渲染成品预览

![公开案例报刊总结长图](./summary-card.png)
