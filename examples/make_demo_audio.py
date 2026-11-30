"""Synthesize a short WAV for a smoke test of the CLI.

The tone carries no speech, so the alignment it produces is meaningless: this
script only proves that the pipeline (decode -> windows -> CTC -> outputs)
runs end to end on a machine. Use real audio for actual alignment.
"""
from __future__ import annotations

import argparse
import math
import struct
import wave

RATE = 16000


def write_tone(path: str, seconds: float = 12.0) -> None:
    frames = int(RATE * seconds)
    data = bytearray()
    for i in range(frames):
        t = i / RATE
        # Two alternating tones with short gaps, loud enough for the feature
        # extractor but far from a real vocal.
        freq = 220.0 if (int(t) % 3) < 2 else 440.0
        value = 0.25 * math.sin(2 * math.pi * freq * t)
        data += struct.pack("<h", int(value * 32767))
    with wave.open(path, "wb") as fh:
        fh.setnchannels(1)
        fh.setsampwidth(2)
        fh.setframerate(RATE)
        fh.writeframes(bytes(data))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="out/demo.wav")
    parser.add_argument("--seconds", type=float, default=12.0)
    args = parser.parse_args()
    import os
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    write_tone(args.out, args.seconds)
    print("wrote", args.out)


if __name__ == "__main__":
    main()
