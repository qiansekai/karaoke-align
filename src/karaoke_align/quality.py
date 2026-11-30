"""Quality flags for an alignment result.

Model scores are CTC posteriors on the forced path, not calibrated timing
accuracy. They are useful for ranking lines that deserve a listen; they are
never a pass/fail gate.
"""
from __future__ import annotations

from .models import LineResult

SCORE_FLOOR = 0.35
LOW_FRACTION = 0.5


def is_low_confidence(line: LineResult) -> bool:
    return line.score < SCORE_FLOOR or line.low_score_fraction > LOW_FRACTION


def low_confidence(lines: list[LineResult]) -> list[LineResult]:
    return [line for line in lines if is_low_confidence(line)]


def enforce_order(starts: list[float]) -> list[float]:
    """Keep times strictly increasing by nudging duplicates/regressions."""
    out: list[float] = []
    previous = -1.0
    for start in starts:
        value = round(float(start), 3)
        if value <= previous:
            value = round(previous + 0.01, 3)
        out.append(value)
        previous = value
    return out


def summary(lines: list[LineResult]) -> dict:
    scores = sorted(line.score for line in lines)
    middle = scores[len(scores) // 2]
    return {
        "lines": len(lines),
        "lowConfidence": len(low_confidence(lines)),
        "medianScore": middle,
        "minScore": scores[0],
        "maxScore": scores[-1],
    }
