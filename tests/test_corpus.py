"""Lyric loading and romaji normalization."""
import pytest

from karaoke_align.corpus import build_lines, normalize_romaji, read_lines


def test_read_lines_skips_blank_keeps_duplicates(tmp_path):
    path = tmp_path / "lyrics.txt"
    path.write_text("﻿さくら\n\nさくら\n夜\n", encoding="utf-8")
    assert read_lines(str(path)) == ["さくら", "さくら", "夜"]


def test_read_lines_rejects_empty_file(tmp_path):
    path = tmp_path / "empty.txt"
    path.write_text("\n\n", encoding="utf-8")
    with pytest.raises(ValueError):
        read_lines(str(path))


def test_normalize_romaji_folds_width_and_macrons():
    assert normalize_romaji("Sakurā 　GA") == "sakuraa ga"
    assert normalize_romaji("「Nē」") == "nee"


def test_build_lines_uses_supplied_romaji():
    lines = build_lines(["さくら"], ["sakura"])
    assert lines[0].text == "さくら"
    assert lines[0].romaji == "sakura"


def test_build_lines_rejects_line_count_mismatch():
    with pytest.raises(ValueError):
        build_lines(["さくら", "夜"], ["sakura"])


def test_build_lines_rejects_unalignable_line():
    with pytest.raises(ValueError):
        build_lines(["..."], [""])
