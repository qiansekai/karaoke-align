# AGENTS.md — karaoke-align

一句话定位：把纯文本日语歌词对齐到音频，输出行级 LRC + 低置信复核清单；CLI 为核心，
`skills/lyric-align/SKILL.md` 是 agent 包装。

## 目录

| 路径 | 内容 |
|---|---|
| `src/karaoke_align/` | `corpus`（歌词/罗马音）· `ctc`（numpy Viterbi）· `aligner`（模型与分窗）· `models` · `quality` · `output` · `cli` |
| `skills/lyric-align/` | Claude Code / DSH skill（安装到 `~/.claude/skills/`） |
| `examples/` | 自创歌词与合成音频脚本；不含第三方素材 |
| `tests/` | 纯函数测试，不加载模型、不需要 GPU |

## 关键坑

- **模型不在 PyPI**：`NextFire/mms-300m-ForcedAligner-karaoke-ja-Latn` 走 HF 下载；离线运行前
  设 `HF_HOME` 指向已有缓存并 `HF_HUB_OFFLINE=1`，否则会卡在联网。
- **模型许可 CC-BY-NC-SA-4.0**：仅非商业；权重不随仓库分发。
- **score 是概率**（平均帧后验），不是准确率；阈值 0.35 / 0.5 只用于排序复核。
- **词游标与 token 游标不同步**是已修过的 bug：一个词可编码成多个 token，行映射必须分开累加。
- **mp3** 不在 soundfile 默认可读范围，文档提示先转 wav。
- **分窗**控制显存；显存不足调小 `--chunk-seconds`，不要改对齐算法顺序。

## 约定

- 不提交音频、歌词素材、模型权重、对齐缓存（`.gitignore` 已覆盖）。
- 测试必须保持无需 GPU；模型路径只在 CLI 集成时验证。
- 对外输出保持中文注释、英文标识符；路径与端口不得硬编码。
