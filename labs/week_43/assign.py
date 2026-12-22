"""Sticky assignment: the same user always gets the same arm of an experiment."""

from __future__ import annotations

from hashlib import sha256
from typing import Literal

Arm = Literal["control", "treatment"]
BUCKETS = 10_000


def bucket(experiment: str, user_id: str) -> int:
    """A stable number from 0 to 9,999. The experiment name is the salt."""
    digest = sha256(f"{experiment}:{user_id}".encode()).digest()
    return int.from_bytes(digest[:8], "big") % BUCKETS


def assign(experiment: str, user_id: str, treatment_share: float = 0.5) -> Arm:
    """Raising the share moves users into treatment and never out of it."""
    if not 0 <= treatment_share <= 1:
        raise ValueError("treatment_share must be between 0 and 1")
    cutoff = round(treatment_share * BUCKETS)
    return "treatment" if bucket(experiment, user_id) < cutoff else "control"
