# examples

- `lyrics-sample.txt`：自创的 8 行日语歌词，含重复句，用于演示输入格式。
- `make_demo_audio.py`：合成 12 秒测试音频，仅验证 CLI 能跑通；合成音没有语音，
  对齐结果没有意义。

```bash
python examples/make_demo_audio.py --out out/demo.wav
karaoke-align align --audio out/demo.wav --lyrics examples/lyrics-sample.txt --out out/demo
```

真实使用请自备歌曲音频与准确歌词；仓库不附带任何第三方歌曲或歌词。
