# Agent Instructions (video-to-summary)

当用户在本仓库中发来任何视频链接（B 站 BV 号、`b23.tv` 分享口令、小宇宙播客、YouTube 等）或本地音视频文件路径，要求转文字、做总结、提炼高光或生成报刊长图时：

1. **必须先完整阅读根目录的 [SKILL.md](./SKILL.md)**，严格遵守其中的「✅ 必须要做什么」与「❌ 绝对不要做什么」。
2. 直接调用本仓库自带的 `./scripts/prepare_transcript.py` 与 `./scripts/render_card.py`，将中间与最终产物输出到独立的临时目录或 `outputs/<任务名>/`（已在 `.gitignore` 忽略，不要把临时音视频提交进 Git）。
3. 若用户在修改或维护本仓库代码，请同步运行 `python3 -m unittest discover -s tests` 确保完整性测试全部通过，且绝不在公开仓库中写入任何个人路径、Cookie 或密钥。
