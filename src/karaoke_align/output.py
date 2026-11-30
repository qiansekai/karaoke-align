"""LRC, JSON and review-report output."""
from __future__ import annotations

import json
import os
from pathlib import Path

from .models import Alignment
from .quality import low_confidence, summary


def stamp(seconds: float) -> str:
    minutes = int(max(0.0, seconds) // 60)
    return "[%02d:%05.2f]" % (minutes, max(0.0, seconds) - minutes * 60)


def lrc_text(alignment: Alignment, starts: list[float]) -> str:
    rows = []
    for line, start in zip(alignment.lines, starts):
        rows.append("%s %s" % (stamp(start), line.line.text))
    return "\n".join(rows) + "\n"


def alignment_json(alignment: Alignment, starts: list[float]) -> dict:
    return {
        "schema": 1,
        "model": alignment.model,
        "duration": alignment.duration,
        "elapsedSeconds": alignment.elapsed_seconds,
        "lines": [
            {
                "index": line.line.index,
                "text": line.line.text,
                "romaji": line.line.romaji,
                "start": start,
                "end": line.end,
                "score": line.score,
                "lowScoreFraction": line.low_score_fraction,
                "flags": line.flags,
            }
            for line, start in zip(alignment.lines, starts)
        ],
    }


def review_markdown(alignment: Alignment, starts: list[float], title: str) -> str:
    info = summary(alignment.lines)
    rows = [
        "# %s" % (title or "lyrics"),
        "",
        "- model: `%s`" % alignment.model,
        "- duration: %.2f s" % alignment.duration,
        "- lines: %d" % info["lines"],
        "- low confidence: %d" % info["lowConfidence"],
        "- score: median %.3f, min %.3f, max %.3f"
        % (info["medianScore"], info["minScore"], info["maxScore"]),
        "",
        "Scores are CTC posteriors on the forced path, not timing accuracy.",
        "Listen to every low-confidence line before trusting its time.",
        "",
    ]
    low = low_confidence(alignment.lines)
    if low:
        rows.append("## Lines to review")
        rows.append("")
        rows.append("| line | start | score | text |")
        rows.append("|---|---|---|---|")
        for line in low:
            start = starts[line.line.index - 1]
            rows.append("| %d | %.2f | %.3f | %s |"
                        % (line.line.index, start, line.score, line.line.text))
        rows.append("")
    else:
        rows.append("No line fell below the review threshold; spot-check anyway.")
        rows.append("")
    return "\n".join(rows)


def write_outputs(out_dir: str, alignment: Alignment, starts: list[float],
                  title: str) -> dict:
    directory = Path(out_dir)
    directory.mkdir(parents=True, exist_ok=True)
    lrc_path = directory / "lyrics.lrc"
    json_path = directory / "alignment.json"
    review_path = directory / "review.md"
    lrc_path.write_text(lrc_text(alignment, starts), encoding="utf-8")
    json_path.write_text(
        json.dumps(alignment_json(alignment, starts), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    review_path.write_text(review_markdown(alignment, starts, title), encoding="utf-8")
    return {"lrc": os.fspath(lrc_path), "json": os.fspath(json_path),
            "review": os.fspath(review_path)}
