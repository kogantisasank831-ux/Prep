"""Preference-tuning objectives computed from sequence log-probabilities.

Inputs are summed log-probabilities of a completion under the policy being
trained and, where the method needs one, a frozen reference model. Average
log-probabilities divide by completion length. These are the per-example
losses that TRL's trainers minimise; batching and gradients are left to the
framework.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


def log_sigmoid(x: float) -> float:
    """Numerically stable log(1 / (1 + e^-x))."""
    return -math.log1p(math.exp(-x)) if x >= 0 else x - math.log1p(math.exp(x))


@dataclass(frozen=True)
class Pair:
    policy_chosen: float
    policy_rejected: float
    ref_chosen: float = 0.0
    ref_rejected: float = 0.0
    chosen_tokens: int = 1
    rejected_tokens: int = 1


def implicit_rewards(pair: Pair, beta: float) -> tuple[float, float]:
    """DPO's implicit rewards: beta * log(pi / pi_ref) for each completion."""
    return (
        beta * (pair.policy_chosen - pair.ref_chosen),
        beta * (pair.policy_rejected - pair.ref_rejected),
    )


def dpo_loss(pair: Pair, beta: float = 0.1) -> float:
    """-log sigmoid(reward_chosen - reward_rejected). Equals log 2 at the start."""
    chosen, rejected = implicit_rewards(pair, beta)
    return -log_sigmoid(chosen - rejected)


def ipo_loss(pair: Pair, tau: float = 0.1) -> float:
    """Squared distance of the log-ratio margin from 1 / (2 tau).

    Unlike DPO the loss does not keep falling as the margin grows, which limits
    over-fitting to deterministic preferences.
    """
    margin = (pair.policy_chosen - pair.ref_chosen) - (
        pair.policy_rejected - pair.ref_rejected
    )
    return (margin - 1 / (2 * tau)) ** 2


def simpo_loss(pair: Pair, beta: float = 2.0, gamma: float = 0.5) -> float:
    """Reference-free and length-normalised, with a target margin gamma."""
    chosen = beta * pair.policy_chosen / pair.chosen_tokens
    rejected = beta * pair.policy_rejected / pair.rejected_tokens
    return -log_sigmoid(chosen - rejected - gamma)


def _log_odds(avg_logp: float) -> float:
    """log(p / (1 - p)) for p = exp(avg_logp), computed stably."""
    return avg_logp - math.log1p(-math.exp(avg_logp))


def orpo_loss(pair: Pair, lam: float = 0.1) -> tuple[float, float, float]:
    """SFT loss on the chosen answer plus lam * an odds-ratio penalty.

    No reference model: one stage does supervised tuning and preference
    alignment together. Returns (total, nll, odds_ratio_term).
    """
    avg_chosen = pair.policy_chosen / pair.chosen_tokens
    avg_rejected = pair.policy_rejected / pair.rejected_tokens
    nll = -avg_chosen
    ratio = -log_sigmoid(_log_odds(avg_chosen) - _log_odds(avg_rejected))
    return nll + lam * ratio, nll, ratio


def kto_loss(
    policy: float,
    ref: float,
    desirable: bool,
    reference_point: float,
    beta: float = 0.1,
    weight: float = 1.0,
) -> float:
    """Kahneman-Tversky style loss on single, unpaired completions.

    The value of a completion is sigmoid of its reward relative to a reference
    point: beta times a running estimate of the KL divergence between policy
    and reference, as in TRL's KTOTrainer.
    """
    reward = beta * (policy - ref)
    if desirable:
        return weight * (1 - math.exp(log_sigmoid(reward - reference_point)))
    return weight * (1 - math.exp(log_sigmoid(reference_point - reward)))


@dataclass(frozen=True)
class RewardStats:
    chosen: float
    rejected: float
    margin: float
    accuracy: float


def reward_stats(pairs: list[Pair], beta: float = 0.1) -> RewardStats:
    """The four numbers DPO training logs: mean rewards, margin, accuracy."""
    rewards = [implicit_rewards(p, beta) for p in pairs]
    chosen = sum(c for c, _ in rewards) / len(rewards)
    rejected = sum(r for _, r in rewards) / len(rewards)
    accuracy = sum(1 for c, r in rewards if c > r) / len(rewards)
    return RewardStats(chosen, rejected, chosen - rejected, accuracy)
