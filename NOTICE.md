# NOTICE

## Model

This project uses, but does not redistribute, the model:

- `NextFire/mms-300m-ForcedAligner-karaoke-ja-Latn`
- Source: https://huggingface.co/NextFire/mms-300m-ForcedAligner-karaoke-ja-Latn
- License: **CC-BY-NC-SA-4.0** (Attribution-NonCommercial-ShareAlike 4.0 International)
- Base model: `facebook/mms-300m`
- Training data: `NextFire/karaoke-mugen-timings` (see the model card)

The model weights are downloaded by the user from Hugging Face and are not part
of this repository. **Use of the model is limited to non-commercial purposes.**
If you need commercial use, replace the model with one whose license allows it.

## References

- [Japan7/yohane](https://github.com/Japan7/yohane) (MIT) — an earlier karaoke
  alignment tool built around the same model family. This repository shares the
  overall idea (windowed acoustic frames plus one global CTC alignment) but the
  alignment code is an independent numpy implementation; no source code from
  yohane is copied here.
- [torchaudio](https://github.com/pytorch/audio) and
  [transformers](https://github.com/huggingface/transformers) are used as
  libraries under their own licenses.

## Media

This repository contains no song audio or lyrics from third parties. The
`examples/` directory only includes original text and a script that synthesizes
a short tone for a smoke test.
