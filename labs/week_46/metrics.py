"""Metrics written out, so that you can explain each one at a whiteboard.

The tests check them against scikit-learn.
"""

from __future__ import annotations

import numpy as np


def _checked(y: np.ndarray, scores: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    y, scores = np.asarray(y, dtype=float), np.asarray(scores, dtype=float)
    if y.shape != scores.shape or y.ndim != 1 or not len(y):
        raise ValueError("y and scores must be equal, non-empty lists")
    if not 0 < y.sum() < len(y):
        raise ValueError("both classes are needed")
    return y, scores


def roc_auc(y: np.ndarray, scores: np.ndarray) -> float:
    """The chance that a random leaver scores above a random stayer (ties are half)."""
    y, scores = _checked(y, scores)
    stay = np.sort(scores[y == 0])
    leave = scores[y == 1]
    below = np.searchsorted(stay, leave, side="left")
    below_or_tied = np.searchsorted(stay, leave, side="right")
    return float((below + below_or_tied).sum() / 2 / (len(stay) * len(leave)))


def average_precision(y: np.ndarray, scores: np.ndarray) -> float:
    """Walk down the ranking and average the precision each time you gain recall."""
    y, scores = _checked(y, scores)
    order = np.argsort(-scores, kind="stable")
    hits, ranked = np.cumsum(y[order]), scores[order]
    # Tied scores are one step: nothing says which of them comes first.
    ends = np.append(np.flatnonzero(np.diff(ranked)), len(ranked) - 1)
    precision = hits[ends] / (ends + 1)
    recall = hits[ends] / y.sum()
    return float(np.sum(np.diff(recall, prepend=0.0) * precision))


def at_k(y: np.ndarray, scores: np.ndarray, k: int) -> tuple[float, float]:
    """Precision and recall if you act on the k highest scores."""
    y, scores = _checked(y, scores)
    if not 0 < k <= len(y):
        raise ValueError("k must be between 1 and the number of rows")
    found = float(y[np.argsort(-scores, kind="stable")[:k]].sum())
    return found / k, found / float(y.sum())


def brier(y: np.ndarray, probability: np.ndarray) -> float:
    y, probability = _checked(y, probability)
    return float(np.mean((probability - y) ** 2))


def calibration_table(
    y: np.ndarray, probability: np.ndarray, groups: int = 5
) -> list[dict[str, float]]:
    """Sort by predicted risk, cut into equal groups, compare promise with outcome."""
    y, probability = _checked(y, probability)
    parts = np.array_split(np.argsort(probability, kind="stable"), groups)
    return [
        {
            "customers": len(part),
            "predicted": round(float(probability[part].mean()), 4),
            "happened": round(float(y[part].mean()), 4),
        }
        for part in parts
    ]
