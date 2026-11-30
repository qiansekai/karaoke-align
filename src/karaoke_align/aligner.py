"""Acoustic inference with the NextFire Japanese karaoke CTC model."""
from __future__ import annotations

import time

import numpy as np
import soundfile as sf
import torch
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor

from .corpus import LyricLine
from .ctc import align_tokens
from .models import Alignment, LineResult

DEFAULT_MODEL = "NextFire/mms-300m-ForcedAligner-karaoke-ja-Latn"


def _geometry(config) -> tuple[int, int]:
    jump, receptive = 1, 1
    for kernel, stride in zip(config.conv_kernel, config.conv_stride):
        receptive += (kernel - 1) * jump
        jump *= stride
    return jump, receptive


def _read_audio(path: str, rate: int) -> torch.Tensor:
    samples, sample_rate = sf.read(path, dtype="float32", always_2d=True)
    mono = samples.mean(axis=1)
    waveform = torch.from_numpy(np.ascontiguousarray(mono))
    if sample_rate != rate:
        import torchaudio.functional as F
        waveform = F.resample(waveform, sample_rate, rate)
    return waveform


def _emit_windows(model, processor, waveform: torch.Tensor, chunk_seconds: float,
                  context_seconds: float):
    rate = processor.feature_extractor.sampling_rate
    stride, receptive = _geometry(model.config)
    audio = waveform.numpy()
    core = max(stride, int(chunk_seconds * rate) // stride * stride)
    context = max(stride, int(context_seconds * rate) // stride * stride)
    emissions, centers = [], []
    for begin in range(0, len(audio), core):
        end = min(len(audio), begin + core)
        left, right = max(0, begin - context), min(len(audio), end + context)
        samples = audio[left:right]
        if len(samples) < receptive:
            samples = np.pad(samples, (0, receptive - len(samples)))
        inputs = processor(audio=samples, sampling_rate=rate, return_tensors="pt")
        with torch.inference_mode():
            logits = model(**inputs.to(model.device)).logits[0]
            log_probs = logits.log_softmax(-1).cpu()
        t = (left + np.arange(len(log_probs)) * stride + (receptive - 1) / 2) / rate
        keep = (t >= begin / rate) & (t < end / rate)
        emissions.append(log_probs[keep])
        centers.append(t[keep])
    return torch.cat(emissions), np.concatenate(centers), stride / rate


def load_model(model_id: str = DEFAULT_MODEL, device: str = "auto"):
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    processor = Wav2Vec2Processor.from_pretrained(model_id)
    model = Wav2Vec2ForCTC.from_pretrained(model_id).to(device).eval()
    return model, processor


def align_file(audio_path: str, lines: list[LyricLine], model_id: str = DEFAULT_MODEL,
               device: str = "auto", chunk_seconds: float = 30.0,
               context_seconds: float = 1.0) -> Alignment:
    """Align every lyric line to ``audio_path``; returns absolute times."""
    if not lines:
        raise ValueError("no lyric lines")
    if chunk_seconds < 2 or context_seconds < 0:
        raise ValueError("chunk must be >= 2 seconds and context non-negative")
    started = time.perf_counter()
    model, processor = load_model(model_id, device)
    rate = processor.feature_extractor.sampling_rate
    waveform = _read_audio(audio_path, rate)
    duration = len(waveform) / rate
    emission, centers, step = _emit_windows(model, processor, waveform,
                                            chunk_seconds, context_seconds)

    tokenizer = processor.tokenizer
    words = [word for line in lines for word in line.romaji.split()]
    token_ids = [tokenizer.encode(word, add_special_tokens=False) for word in words]
    tokens = [tok for group in token_ids for tok in group]
    if not tokens:
        raise ValueError("no tokens to align")
    spans, _labels = align_tokens(emission.numpy(), tokens, blank=model.config.pad_token_id)

    # Word cursor and token cursor advance at different rates: one word can
    # encode to several tokens.
    word_cursor = 0
    token_cursor = 0
    word_sizes = [len(group) for group in token_ids]
    results: list[LineResult] = []
    for line in lines:
        piece_count = len(line.romaji.split())
        token_count = sum(word_sizes[word_cursor:word_cursor + piece_count])
        line_spans = spans[token_cursor:token_cursor + token_count]
        if not line_spans:
            raise RuntimeError("line %d mapped to no tokens" % line.index)
        word_cursor += piece_count
        token_cursor += token_count
        first = line_spans[0]
        last = line_spans[-1]
        start = max(0.0, float(centers[first[0]]) - step / 2)
        end = min(duration, float(centers[last[1] - 1]) + step / 2)
        score = round(sum(span[2] for span in line_spans) / len(line_spans), 4)
        low = sum(1 for span in line_spans if span[2] < 0.2) / len(line_spans)
        flags = []
        if start < 0.5 or duration - end < 0.5:
            flags.append("near_boundary")
        if end - start > 12:
            flags.append("long_line")
        results.append(LineResult(line=line, start=round(start, 3), end=round(end, 3),
                                  score=score, low_score_fraction=round(low, 3),
                                  flags=flags))
    return Alignment(model=model_id, duration=round(duration, 3),
                     elapsed_seconds=round(time.perf_counter() - started, 2),
                     lines=results)
