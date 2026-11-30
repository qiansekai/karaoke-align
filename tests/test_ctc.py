"""CTC alignment behavior on synthetic posteriors (no model, no GPU)."""
import numpy as np
import pytest

from karaoke_align.ctc import align_tokens


def make_log_probs(frames: int, vocab: int, segments) -> np.ndarray:
    """frames x vocab log-probabilities: blank frames prefer the blank token,
    segment frames prefer their token. Uniform blank frames would leave the
    DP indifferent about where a token starts."""
    probs = np.full((frames, vocab), 0.003 / (vocab - 1))
    probs[:, 0] = 0.997
    for start, end, token in segments:
        probs[start:end] = 0.003 / (vocab - 1)
        probs[start:end, 0] = 0.001
        probs[start:end, token] = 0.997
    probs /= probs.sum(axis=1, keepdims=True)
    return np.log(probs)


def test_aligns_two_tokens_in_order():
    log_probs = make_log_probs(20, 4, [(2, 6, 1), (10, 15, 2)])
    spans, labels = align_tokens(log_probs, [1, 2], blank=0)
    assert spans[0][0] in (1, 2, 3)
    assert abs(spans[0][1] - 6) <= 1
    assert spans[1][0] in (9, 10, 11)
    assert abs(spans[1][1] - 15) <= 1
    assert spans[0][1] <= spans[1][0]
    assert set(np.unique(labels)) <= {-1, 1, 2}


def test_repeated_token_uses_blank_gap():
    log_probs = make_log_probs(16, 3, [(2, 4, 1), (6, 8, 1)])
    spans, _ = align_tokens(log_probs, [1, 1], blank=0)
    assert spans[0][1] <= spans[1][0]
    assert spans[1][0] >= 5


def test_scores_are_probabilities():
    log_probs = make_log_probs(12, 3, [(2, 8, 1)])
    spans, _ = align_tokens(log_probs, [1], blank=0)
    assert 0.0 <= spans[0][2] <= 1.0


def test_rejects_empty_or_blank_targets():
    log_probs = make_log_probs(8, 3, [(1, 4, 1)])
    with pytest.raises(ValueError):
        align_tokens(log_probs, [], blank=0)
    with pytest.raises(ValueError):
        align_tokens(log_probs, [0, 1], blank=0)
