"""Result models shared by the aligner and the output writers."""
from __future__ import annotations

from dataclasses import dataclass, field

from .corpus import LyricLine


@dataclass
class LineResult:
    line: LyricLine
    start: float
    end: float
    score: float
    low_score_fraction: float
    flags: list[str] = field(default_factory=list)


@dataclass
class Alignment:
    model: str
    duration: float
    elapsed_seconds: float
    lines: list[LineResult]
