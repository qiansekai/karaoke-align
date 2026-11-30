"""Lyric text loading and romaji normalization.

The aligner only ever sees plain text: one lyric line per input line, with no
timestamps and no reference timing. Repeated lines are kept as separate
occurrences because the CTC path must match every sung repetition.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class LyricLine:
    index: int          # 1-based ordinal in the input
    text: str           # display text exactly as supplied
    romaji: str         # normalized lowercase romaji, space separated


def read_lines(path: str) -> list[str]:
    """Return non-empty lyric lines, preserving order and duplicates."""
    lines = []
    with open(path, encoding="utf-8-sig") as fh:
        for raw in fh:
            text = raw.strip()
            if text:
                lines.append(text)
    if not lines:
        raise ValueError("lyrics file has no non-empty lines")
    return lines


def normalize_romaji(value: str) -> str:
    """Fold full-width forms and macrons; keep a-z, apostrophes and spaces."""
    value = unicodedata.normalize("NFKC", value).lower().replace("’", "'")
    for long_vowel, expanded in {"ā": "aa", "ī": "ii", "ū": "uu",
                                 "ē": "ee", "ō": "ou"}.items():
        value = value.replace(long_vowel, expanded)
    return re.sub(r" +", " ", re.sub(r"[^a-z' ]", " ", value)).strip()


def _kakasi() -> "object":  # pykakasi.kakasi, lazily constructed
    from pykakasi import kakasi
    return kakasi()


def romanize(text: str) -> str:
    """Hepburn romaji fallback. Kanji reading is dictionary-based and can be
    wrong for names or unusual readings; a supplied romaji file is preferred."""
    converter = _kakasi()
    pieces = [converter.convert(chunk) for chunk in text.split(" ")]
    out = []
    for piece in pieces:
        out.append("".join(item.get("hepburn") or "" for item in piece))
    return normalize_romaji(" ".join(out))


def build_lines(texts: list[str], romaji: list[str] | None) -> list[LyricLine]:
    if romaji is not None and len(romaji) != len(texts):
        raise ValueError("romaji has %d lines, lyrics have %d"
                         % (len(romaji), len(texts)))
    lines = []
    for i, text in enumerate(texts, start=1):
        source = romaji[i - 1] if romaji is not None else None
        roman = normalize_romaji(source) if source else romanize(text)
        if not roman:
            raise ValueError("line %d has no alignable romaji: %r" % (i, text))
        lines.append(LyricLine(index=i, text=text, romaji=roman))
    return lines
