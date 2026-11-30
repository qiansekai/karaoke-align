# karaoke-align

把**纯文本歌词**对齐到歌曲音频，输出行级 LRC 时间轴、逐行分数与低置信复核清单。

为日语卡拉OK（ニコカラ/歌词视频）场景设计：输入不需要任何时间戳，也不参考旧时间轴，
由歌唱专用 CTC 模型在整曲上做一次全局强制对齐。附带一个 Claude Code / DSH 兼容的
skill 包装（`skills/lyric-align`），也可以完全脱离 agent 直接作为 CLI 使用。

English summary: line-level forced alignment of Japanese karaoke lyrics with a
karaoke-finetuned CTC model. Plain text in, LRC/JSON out, low-confidence lines
flagged for human review. Model is CC-BY-NC-SA-4.0 (non-commercial).

## 为什么不用通用对齐器

- 通用 ASR/forced aligner 在唱歌上会塌缩：长间奏、密集段、重复副歌容易把一行拉长十几秒，
  而且不报错。
- 逐行分片对齐是负收益：每行给一个小窗口，结果常全部落在窗口起点。
- 这里用的是 `NextFire/mms-300m-ForcedAligner-karaoke-ja-Latn`（日语卡拉OK微调），
  整段歌词作为一个单调序列在整曲声学帧上做 CTC 对齐，30 秒重叠窗口控制显存。

## 安装

需要 Python 3.11+。强烈建议 NVIDIA GPU；CPU 可跑但慢。

```bash
git clone https://github.com/qiansekai/karaoke-align.git
cd karaoke-align
python -m venv .venv
.venv\Scripts\activate        # Linux/macOS: source .venv/bin/activate
pip install -e .
```

首次运行会从 Hugging Face 下载模型（约 1.2 GB）。已缓存时可设置：

```bash
set HF_HOME=<缓存目录>          # PowerShell: $env:HF_HOME="..."
set HF_HUB_OFFLINE=1           # 只用本地缓存，不联网
```

## 用法

```bash
karaoke-align align --audio song.wav --lyrics lyrics.txt --out out/
```

- `--lyrics`：一行一句，UTF-8；空行忽略；重复句保留，因为每一遍都要单独对齐。
- `--romaji`：可选，逐行罗马音；不提供时用 pykakasi 词典生成（汉字多音/人名可能不准，建议提供）。
- `--romaji` 行数必须与歌词行数一致。
- `--device auto|cuda|cpu`，`--chunk-seconds`（默认 30），`--context-seconds`（默认 1）。

输出：

| 文件 | 内容 |
|---|---|
| `out/lyrics.lrc` | `[mm:ss.xx] 歌词`，行级时间 |
| `out/alignment.json` | 每行 start/end/score/lowScoreFraction/flags 与罗马音 |
| `out/review.md` | 低置信行清单与统计 |

`--json` 把摘要打到 stdout，适合脚本调用。

示例：

```bash
karaoke-align align --audio demo.wav --lyrics examples/lyrics-sample.txt --out out/demo
```

## 输出怎么读

- `score` 是 CTC 强制路径上的平均帧后验，**不是时间准确率**。0.4–0.6 属于正常区间。
- 低置信判定：`score < 0.35` 或 `lowScoreFraction > 0.5`。这些行必须人工听一遍。
- `flags`：`near_boundary`（贴近音频首尾）、`long_line`（单行超过 12 秒，通常意味着塌缩或长间奏）。
- 行时间严格递增；重复或回退的时间会被 +0.01 秒修正。

## 实测

《好きすぎて・・・》（HASU / 可不，167 秒，54 行）：全曲对齐 4–5 秒（RTX 5060 Ti，
30 秒分窗，声学缓存命中后更快）；与内部流水线（yohane 实现）逐行对比，
54 行最大差异 0.04 秒、中位 0.000；人工只微调了一两句。

来自 3 首ニコカラ制作与 1 次完整歌词提交的验证：正常速度的歌人工只需抽查；
快歌、rap、和声重叠段仍需逐行听。

## 局限

- 只支持日语（模型基于罗马化日语训练）。其他语言需要换模型。
- 不分双声部：同一时刻两条人声按出现顺序排成单序列，可能出现时间重叠或挤在一起。
- 音频只读 wav/flac/ogg（libsndfile）。mp3 请先转 wav，例如 `ffmpeg -i in.mp3 out.wav`。
- 不做翻译、不做视频渲染、不提交到任何平台。
- 不自动改歌词文本；文本与读音以输入为准。

## 许可与声明

- 本仓库代码：Apache-2.0，见 `LICENSE`。
- 模型 `NextFire/mms-300m-ForcedAligner-karaoke-ja-Latn`：**CC-BY-NC-SA-4.0**，
  仅限非商业使用；权重不随本仓库分发。详见 `NOTICE.md`。
- 本仓库不含任何歌曲音频或歌词素材；示例为自创文本与合成音频。
- 对齐思路参考了 [Japan7/yohane](https://github.com/Japan7/yohane)（MIT）；本仓库的
  实现为独立编写的 numpy Viterbi，不复制其代码。

## 开发

```bash
pip install -e ".[dev]"
ruff check src tests
pytest -q
```
