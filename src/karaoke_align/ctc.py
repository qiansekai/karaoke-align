"""CTC forced alignment by Viterbi, implemented with numpy only.

The model emits one log-probability vector per frame; the lyric tokens are
aligned as one strict monotonic sequence. Repeating tokens are supported
through the standard blank-skip transitions.
"""
from __future__ import annotations

import numpy as np

NEG = -1e30


def align_tokens(log_probs: np.ndarray, targets: list[int], blank: int = 0):
    """Align ``targets`` to ``log_probs``.

    Parameters
    ----------
    log_probs : (T, V) array of log probabilities
    targets   : token ids to align, in order; blanks are not allowed
    blank     : blank token id

    Returns
    -------
    spans  : list of ``(start_frame, end_frame, score)`` per target token,
             end frame exclusive, score is the mean frame probability
    labels : (T,) array with the chosen token id per frame, ``-1`` for blank
    """
    log_probs = np.asarray(log_probs, dtype=np.float64)
    if log_probs.ndim != 2:
        raise ValueError("log_probs must be a 2-D array")
    frames = log_probs.shape[0]
    count = len(targets)
    if frames == 0 or count == 0:
        raise ValueError("need at least one frame and one target token")
    if blank in targets:
        raise ValueError("blank token cannot appear in targets")

    states = 2 * count + 1
    ext = np.full(states, blank, dtype=np.int64)
    ext[1::2] = targets

    # Transition masks, precomputed once.
    # prev: s-1 -> s is allowed when s is blank or differs from its neighbour.
    ok_prev = np.zeros(states, dtype=bool)
    ok_prev[1:] = (ext[1:] == blank) | (ext[1:] != ext[:-1])
    # skip: s-2 -> s is allowed only to repeat the same token across its blank.
    ok_skip = np.zeros(states, dtype=bool)
    ok_skip[2:] = (ext[2:] == ext[:-2]) & (ext[2:] != blank)

    back = np.zeros((frames, states), dtype=np.uint8)
    dp = np.full(states, NEG)
    dp[0] = log_probs[0, ext[0]]
    dp[1] = log_probs[0, ext[1]]
    current = dp
    for t in range(1, frames):
        prev = np.full(states, NEG)
        prev[1:] = current[:-1]
        prev[~ok_prev] = NEG
        skip = np.full(states, NEG)
        skip[2:] = current[:-2]
        skip[~ok_skip] = NEG
        stacked = np.stack([current, prev, skip])
        choice = stacked.argmax(axis=0)
        current = stacked.max(axis=0) + log_probs[t, ext]
        back[t] = choice

    end_state = states - 1
    if end_state > 0 and current[end_state - 1] > current[end_state]:
        end_state -= 1
    if not np.isfinite(current[end_state]):
        raise RuntimeError("lyrics cannot be aligned to this audio")

    state_of_frame = np.empty(frames, dtype=np.int64)
    state = end_state
    for t in range(frames - 1, -1, -1):
        state_of_frame[t] = state
        if t:
            state -= int(back[t, state])

    labels = ext[state_of_frame]
    frame_score = log_probs[np.arange(frames), labels]
    spans = []
    for k in range(count):
        mask = state_of_frame == 2 * k + 1
        hit = np.flatnonzero(mask)
        if not len(hit):
            raise RuntimeError("token %d received no frames" % k)
        start, end = int(hit[0]), int(hit[-1]) + 1
        spans.append((start, end, float(np.exp(frame_score[hit].mean()))))
    labels = np.where(state_of_frame % 2 == 0, -1, labels)
    return spans, labels
