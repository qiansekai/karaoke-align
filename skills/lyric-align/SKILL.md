---
name: lyric-align
description: Align plain Japanese lyric lines to a song and produce a line-level LRC timeline plus a low-confidence review list. Use when the user asks to align lyrics to audio, make or fix an LRC timing, do karaoke alignment, 对轴, 打轴, 歌词对齐, 歌词对时, or needs line-level timestamps from a song file and untimed lyrics.
---

# lyric-align

把逐行歌词对到音频上，产出 `lyrics.lrc` + `alignment.json` + `review.md`。
输入不需要任何时间戳；模型是日语卡拉OK专用 CTC。

## 何时使用

- 用户给了音频 + 无时间戳歌词，要求「对轴 / 打轴 / 生成 LRC / 对时」。
- 已有时间轴不可信（占位轴、官方轴系统性偏移），需要从头生成候选。
- 卡拉OK视频、歌词视频的前置步骤。

## 环境

- Python 3.11+；NVIDIA GPU 推荐（CPU 可跑但慢）。
- 安装：`pip install -e .`（仓库根目录），首次运行下载模型约 1.2 GB。
- 已缓存模型时设 `HF_HOME` 指向缓存目录，需要断网运行再设 `HF_HUB_OFFLINE=1`。
- 音频支持 wav/flac/ogg；mp3 先转 wav（`ffmpeg -i in.mp3 out.wav`）。

## 流程

1. **整理歌词文本**：一行一句，UTF-8，去掉时间戳与空行；重复出现的句子保留
   （每一遍都要单独对齐）。确认没有占位行或说明文字。
2. **罗马音**（强烈建议）：逐行提供罗马音，行数与歌词一致。不提供时用 pykakasi
   生成，汉字多音、人名、特殊读音可能出错。特殊唱法（何者=なんじゃ 之类）必须显式给读音。
3. **运行**：

   ```bash
   karaoke-align align --audio song.wav --lyrics lyrics.txt --romaji romaji.txt --out out/ --title "<曲名>"
   ```

4. **读结果**：打开 `out/review.md`。低置信行（score < 0.35 或 lowScoreFraction > 0.5）
   必须逐行听。`flags` 里的 `long_line` 通常意味着塌缩或长间奏，重点检查。
5. **交付**：`lyrics.lrc` 可直接导入播放器、剪辑软件或字幕工具；`alignment.json`
   保留完整分数与罗马音供复审。

## 结果解读

- `score` 是 CTC 强制路径上的平均帧后验，不是时间准确率。0.4–0.6 属正常。
- 时间严格递增，重复/回退会被 +0.01 秒修正。
- 低置信 ≠ 时间错误，低分也可能时间正确；只能靠听确认。

## 边界

- 只支持日语。其他语言需换模型。
- 不分双声部/和声：同一时刻两条人声按顺序排成单序列，重叠段可能挤在一起。
- 不翻译、不渲染视频、不提交到任何平台、不自动改歌词文本。
- 模型许可为 CC-BY-NC-SA-4.0，仅限非商业用途（见仓库 `NOTICE.md`）。

## 常见问题

| 现象 | 处理 |
|---|---|
| 模型下载卡住 | 检查 `HF_HOME` 是否已有缓存；国内网络需代理或提前下载 |
| `soundfile` 读不了 mp3 | 用 ffmpeg 转 wav 后再跑 |
| 显存不足 | 调小 `--chunk-seconds`（如 15） |
| 行数不匹配报错 | `--romaji` 行数必须与 `--lyrics` 完全一致 |
| 快歌/rap 大量低分 | 正常；逐行听，必要时缩小 `--chunk-seconds` 重跑 |
