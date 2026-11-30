"""LRC/JSON/review output and ordering rules."""
from karaoke_align.corpus import LyricLine
from karaoke_align.models import Alignment, LineResult
from karaoke_align.output import alignment_json, lrc_text, review_markdown
from karaoke_align.quality import enforce_order, low_confidence


def make_alignment() -> Alignment:
    lines = [
        LineResult(LyricLine(1, "さくら", "sakura"), 11.062, 12.5, 0.9, 0.0),
        LineResult(LyricLine(2, "夜", "yoru"), 89.442, 90.0, 0.2, 0.8,
                   ["near_boundary"]),
    ]
    return Alignment(model="m", duration=100.0, elapsed_seconds=1.0, lines=lines)


def test_lrc_stamps_two_decimals():
    text = lrc_text(make_alignment(), [11.062, 89.442])
    assert text.splitlines()[0] == "[00:11.06] さくら"
    assert text.splitlines()[1] == "[01:29.44] 夜"


def test_json_keeps_romaji_and_scores():
    data = alignment_json(make_alignment(), [11.062, 89.442])
    assert data["lines"][0]["romaji"] == "sakura"
    assert data["lines"][1]["score"] == 0.2
    assert data["lines"][1]["flags"] == ["near_boundary"]


def test_review_lists_low_confidence_lines_only():
    report = review_markdown(make_alignment(), [11.062, 89.442], "テスト")
    assert "Lines to review" in report
    assert "夜" in report
    assert "さくら" not in report.split("## Lines to review")[1]


def test_enforce_order_nudges_regressions():
    assert enforce_order([1.0, 1.0, 0.5]) == [1.0, 1.01, 1.02]


def test_low_confidence_thresholds():
    low = low_confidence(make_alignment().lines)
    assert [line.line.index for line in low] == [2]
