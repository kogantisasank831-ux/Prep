"""The two ideas at whiteboard size: one split, and boosting on top of small trees."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
from sklearn.tree import DecisionTreeRegressor  # type: ignore[import-untyped]


def gini(positives: float, total: float) -> float:
    """0 when a group is pure, 0.5 when it is half and half."""
    if total <= 0 or not 0 <= positives <= total:
        raise ValueError("positives must be between 0 and a positive total")
    share = positives / total
    return 2 * share * (1 - share)


@dataclass(frozen=True)
class Split:
    threshold: float  # rows at or below it go left
    gain: float  # how much weighted Gini falls


def best_split(values: np.ndarray, y: np.ndarray) -> Split | None:
    """Try every cut point of one feature, and keep the one that separates best."""
    values, y = np.asarray(values, dtype=float), np.asarray(y, dtype=float)
    if len(values) != len(y) or not len(y):
        raise ValueError("values and y must be equal, non-empty lists")
    order = np.argsort(values, kind="stable")
    values, y = values[order], y[order]
    n, total = len(y), float(y.sum())
    before = gini(total, n)
    best: Split | None = None
    left = 0.0
    for i in range(1, n):
        left += float(y[i - 1])
        if values[i] == values[i - 1]:
            continue  # equal values cannot be separated
        after = (i * gini(left, i) + (n - i) * gini(total - left, n - i)) / n
        gain = before - after
        if gain > 1e-12 and (best is None or gain > best.gain):
            best = Split(float((values[i] + values[i - 1]) / 2), float(gain))
    return best


def sigmoid(raw: np.ndarray) -> np.ndarray:
    return np.asarray(1 / (1 + np.exp(-raw)))


@dataclass
class TinyBoost:
    """Gradient boosting for yes-or-no labels, with the library's shortcuts left out."""

    rounds: int = 50
    learning_rate: float = 0.1
    max_depth: int = 3
    start: float = 0.0
    trees: list[Any] = field(default_factory=list)

    def fit(self, x: np.ndarray, y: np.ndarray) -> TinyBoost:
        share = float(np.mean(y))
        if not 0 < share < 1:
            raise ValueError("both classes are needed")
        self.start, self.trees = float(np.log(share / (1 - share))), []
        raw = np.full(len(y), self.start)
        for _ in range(self.rounds):
            chance = sigmoid(raw)
            mistake = y - chance  # what is still unexplained
            tree = DecisionTreeRegressor(max_depth=self.max_depth, random_state=0)
            tree.fit(x, mistake)
            # Set each leaf to the step that lowers log loss, not the mean mistake.
            leaf = tree.apply(x)
            for node in np.unique(leaf):
                here = leaf == node
                weight = float(np.sum(chance[here] * (1 - chance[here])))
                step = float(np.sum(mistake[here])) / max(weight, 1e-12)
                tree.tree_.value[node, 0, 0] = step
            raw += self.learning_rate * tree.predict(x)
            self.trees.append(tree)
        return self

    def predict_proba(self, x: np.ndarray) -> np.ndarray:
        raw = np.full(len(x), self.start)
        for tree in self.trees:
            raw += self.learning_rate * tree.predict(x)
        return sigmoid(raw)
