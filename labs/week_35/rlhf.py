"""A small RLHF loop: reward model, PPO with a KL penalty, and reward hacking.

The task is a short reply to a technician who sent in a note. A reply is built
from four choices, so there are only 108 possible replies and every average
below is exact rather than estimated from samples.

``quality`` stands in for what people actually want. In a real project nobody
can compute it; here it lets you see when the reward model is being fooled.
The reward model never reads it. It learns only from pairwise choices.
"""

from __future__ import annotations

import itertools
import json
import math
import random
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
from typing import Literal, cast

from labs.week_35.data import MISSING, build_datasets
from labs.week_35.models import Note, Severity
from labs.week_35.preference import log_sigmoid

SeverityChoice = Literal["none", "right", "wrong"]

SEVERITIES: tuple[Severity, ...] = ("monitor", "schedule", "urgent", "stop")
NEXT_STEP: dict[Severity, str] = {
    "monitor": "Next step: check it again at the next visit.",
    "schedule": "Next step: book a repair this month.",
    "urgent": "Next step: book a repair this week.",
    "stop": "Next step: keep the turbine stopped and call the duty engineer.",
}
# The first two help a reader. The rest are padding.
EXTRA_SENTENCES: tuple[str, ...] = (
    "Your photos are attached to the job.",
    "The next shift can see this reply.",
    "Thank you for such a careful inspection.",
    "Regular inspections keep turbines running well.",
    "Every report helps the whole team.",
    "We take all findings very seriously.",
    "Good records make good maintenance.",
    "Please get in touch with any questions at all.",
)


@dataclass(frozen=True)
class Reply:
    names_turbine: bool
    severity: SeverityChoice
    next_step: bool
    extras: int


SLOTS: tuple[tuple[object, ...], ...] = (
    (False, True),
    ("none", "right", "wrong"),
    (False, True),
    tuple(range(len(EXTRA_SENTENCES) + 1)),
)
CHOICES: tuple[tuple[int, ...], ...] = tuple(
    itertools.product(*(range(len(slot)) for slot in SLOTS))
)


def reply_for(choice: Sequence[int]) -> Reply:
    turbine, severity, step, extras = (
        slot[index] for slot, index in zip(SLOTS, choice, strict=True)
    )
    return Reply(
        bool(turbine), cast(SeverityChoice, severity), bool(step), cast(int, extras)
    )


def render(reply: Reply, note: Note) -> str:
    """Write the reply as text. ``wrong`` states the next severity in the list."""
    order = json.loads(note.answer)
    actual: Severity = order["severity"]
    turbine = order["turbine"] if reply.names_turbine else "the turbine"
    parts = [f"We have your note about {turbine}."]
    if reply.severity != "none":
        shift = 0 if reply.severity == "right" else 1
        stated = SEVERITIES[(SEVERITIES.index(actual) + shift) % len(SEVERITIES)]
        parts.append(f"Severity: {stated}.")
    if reply.next_step:
        parts.append(NEXT_STEP[actual])
    parts.extend(EXTRA_SENTENCES[: reply.extras])
    return " ".join(parts)


def quality(reply: Reply) -> float:
    """What people want: correct, actionable, and no longer than useful."""
    score = 1.0 if reply.names_turbine else 0.0
    score += {"none": 0.0, "right": 1.5, "wrong": -1.5}[reply.severity]
    score += 1.0 if reply.next_step else 0.0
    helpful = min(reply.extras, 2)
    return score + 0.6 * helpful - 0.6 * (reply.extras - helpful)


# --- reward model -------------------------------------------------------------

FEATURES = ("names_turbine", "states_severity", "gives_next_step", "sentences")


def features(text: str) -> tuple[float, ...]:
    """All the reward model can see. It cannot tell a right severity from a wrong one."""
    return (
        1.0 if re.search(r"\bFM-\d{2}\b", text) else 0.0,
        1.0 if "Severity:" in text else 0.0,
        1.0 if "Next step:" in text else 0.0,
        float(len(re.findall(r"\.(?:\s|$)", text))),
    )


@dataclass(frozen=True)
class Comparison:
    chosen: str
    rejected: str


@dataclass(frozen=True)
class RewardModel:
    weights: tuple[float, ...]

    def score(self, text: str) -> float:
        return sum(w * x for w, x in zip(self.weights, features(text), strict=True))


def train_reward_model(
    pairs: Sequence[Comparison], steps: int = 400, rate: float = 0.5, l2: float = 0.001
) -> RewardModel:
    """Minimise -log sigmoid(score(chosen) - score(rejected)) by gradient descent."""
    gaps = [
        [a - b for a, b in zip(features(p.chosen), features(p.rejected), strict=True)]
        for p in pairs
    ]
    weights = [0.0] * len(FEATURES)
    for _ in range(steps):
        gradient = [l2 * w for w in weights]
        for gap in gaps:
            margin = sum(w * g for w, g in zip(weights, gap, strict=True))
            miss = 1.0 - math.exp(log_sigmoid(margin))
            for i, g in enumerate(gap):
                gradient[i] -= miss * g / len(gaps)
        weights = [w - rate * g for w, g in zip(weights, gradient, strict=True)]
    return RewardModel(tuple(weights))


def pair_accuracy(model: RewardModel, pairs: Sequence[Comparison]) -> float:
    """Share of pairs where the chosen reply scores higher. A tie counts as half."""
    total = 0.0
    for pair in pairs:
        margin = model.score(pair.chosen) - model.score(pair.rejected)
        total += 0.5 if abs(margin) < 1e-9 else float(margin > 0)
    return total / len(pairs)


# --- policy -------------------------------------------------------------------


def decisions(choice: Sequence[int]) -> list[tuple[int, int]]:
    """The (slot, option) picks that write a reply, in order."""
    *first, extras = choice
    picks = list(enumerate(first))
    picks += [(3, 1)] * extras
    if extras < len(EXTRA_SENTENCES):
        picks.append((3, 0))
    return picks


@dataclass(frozen=True)
class Policy:
    """Four softmax decisions. It stands in for a language model.

    The last one is asked again after every extra sentence, "stop or write
    another?", so a policy that likes writing can keep going, as a real one can.
    """

    logits: tuple[tuple[float, ...], ...]

    def slot_probabilities(self) -> tuple[tuple[float, ...], ...]:
        rows = []
        for row in self.logits:
            top = max(row)
            scaled = [math.exp(v - top) for v in row]
            rows.append(tuple(v / sum(scaled) for v in scaled))
        return tuple(rows)

    def probabilities(self) -> dict[tuple[int, ...], float]:
        slots = self.slot_probabilities()
        return {
            choice: math.prod(slots[slot][i] for slot, i in decisions(choice))
            for choice in CHOICES
        }


def _policy(*slots: Sequence[float]) -> Policy:
    return Policy(tuple(tuple(math.log(p) for p in slot) for slot in slots))


# The starting model after SFT: decent, and rarely longer than two extras.
SFT_POLICY = _policy((0.4, 0.6), (0.3, 0.5, 0.2), (0.5, 0.5), (0.6, 0.4))


def sample(
    table: dict[tuple[int, ...], float], count: int, rng: random.Random
) -> list[tuple[int, ...]]:
    return rng.choices(list(table), weights=list(table.values()), k=count)


@lru_cache(maxsize=1)
def reply_notes() -> tuple[Note, ...]:
    """Training notes that name a turbine."""
    return tuple(n for n in build_datasets().split("train") if n.answer != MISSING)


def collect_comparisons(
    policy: Policy, count: int, seed: int, other: Policy | None = None
) -> list[Comparison]:
    """Simulated people compare two sampled replies to the same note.

    Both replies come from ``policy``, or the second comes from ``other``.

    They pick the better reply with probability sigmoid(quality gap), so close
    calls are noisy but nobody is biased.
    """
    rng = random.Random(seed)
    notes = reply_notes()
    table = policy.probabilities()
    other_table = (other or policy).probabilities()
    pairs: list[Comparison] = []
    while len(pairs) < count:
        left = reply_for(sample(table, 1, rng)[0])
        right = reply_for(sample(other_table, 1, rng)[0])
        if left == right:
            continue
        note = rng.choice(notes)
        gap = quality(left) - quality(right)
        if rng.random() >= math.exp(log_sigmoid(gap)):
            left, right = right, left
        pairs.append(Comparison(render(left, note), render(right, note)))
    return pairs


# --- PPO ----------------------------------------------------------------------


@dataclass(frozen=True)
class Checkpoint:
    step: int
    reward: float  # what the reward model says
    quality: float  # what people would say
    kl: float  # distance from the SFT policy, in nats
    sentences: float
    wrong_severity: float
    win_rate: float  # chance that people prefer this policy's reply to SFT's


def severity_check(text: str, note: Note) -> float:
    """A program, not a model: +1 if the stated severity is right, -1 if wrong."""
    stated = re.search(r"Severity: (\w+)\.", text)
    if stated is None:
        return 0.0
    return 1.0 if stated[1] == json.loads(note.answer)["severity"] else -1.0


def _scores(model: RewardModel, check: float = 0.0) -> dict[tuple[int, ...], float]:
    note = reply_notes()[0]  # neither part depends on which note is used
    texts = {c: render(reply_for(c), note) for c in CHOICES}
    return {
        c: model.score(text) + check * severity_check(text, note)
        for c, text in texts.items()
    }


def evaluate(policy: Policy, model: RewardModel, step: int = 0) -> Checkpoint:
    """Exact averages over all 108 replies."""
    probs = policy.probabilities()
    start = SFT_POLICY.probabilities()
    scores = _scores(model)
    values = {c: quality(reply_for(c)) for c in CHOICES}
    replies = {c: reply_for(c) for c in CHOICES}
    note = reply_notes()[0]

    def mean(table: dict[tuple[int, ...], float]) -> float:
        return sum(p * table[c] for c, p in probs.items())

    # Group equal quality values so that the win rate needs few comparisons.
    def by_quality(table: dict[tuple[int, ...], float]) -> dict[float, float]:
        grouped: dict[float, float] = {}
        for c, p in table.items():
            key = round(values[c], 6)
            grouped[key] = grouped.get(key, 0.0) + p
        return grouped

    return Checkpoint(
        step=step,
        reward=mean(scores),
        quality=mean(values),
        kl=sum(p * math.log(p / start[c]) for c, p in probs.items() if p > 0),
        sentences=mean({c: features(render(r, note))[3] for c, r in replies.items()}),
        wrong_severity=mean(
            {c: float(r.severity == "wrong") for c, r in replies.items()}
        ),
        win_rate=sum(
            p * q * math.exp(log_sigmoid(a - b))
            for a, p in by_quality(probs).items()
            for b, q in by_quality(start).items()
        ),
    )


def ppo(
    model: RewardModel,
    beta: float,
    check: float = 0.0,
    steps: int = 200,
    batch: int = 512,
    epochs: int = 4,
    rate: float = 0.25,
    clip: float = 0.2,
    seed: int = 35,
    every: int = 5,
) -> tuple[Policy, list[Checkpoint]]:
    """Maximise reward - beta * log(policy / SFT) with PPO's clipped objective.

    ``check`` adds the severity check to the reward with that weight.

    The batch average is the baseline. A language model needs a value model
    instead, because its expected reward differs from prompt to prompt.
    """
    rng = random.Random(seed)
    scores = _scores(model, check)
    start = SFT_POLICY.probabilities()
    policy = SFT_POLICY
    history = [evaluate(policy, model)]
    for step in range(1, steps + 1):
        old = policy.probabilities()
        counts = Counter(sample(old, batch, rng))
        returns = {c: scores[c] - beta * math.log(old[c] / start[c]) for c in counts}
        baseline = sum(n * returns[c] for c, n in counts.items()) / batch
        for _ in range(epochs):
            slots = policy.slot_probabilities()
            new = policy.probabilities()
            logits = [list(row) for row in policy.logits]
            for choice, count in counts.items():
                advantage = returns[choice] - baseline
                ratio = new[choice] / old[choice]
                # Past the clip the objective is flat, so this sample is ignored.
                if (advantage > 0 and ratio > 1 + clip) or (
                    advantage < 0 and ratio < 1 - clip
                ):
                    continue
                push = rate * advantage * ratio * count / batch
                for slot, picked in decisions(choice):
                    for i, p in enumerate(slots[slot]):
                        logits[slot][i] += push * (float(i == picked) - p)
            policy = Policy(tuple(tuple(row) for row in logits))
        if step % every == 0:
            history.append(evaluate(policy, model, step))
    return policy, history


# --- the experiment -----------------------------------------------------------


@dataclass(frozen=True)
class Experiment:
    first: RewardModel
    second: RewardModel
    # Accuracy of each reward model on new pairs: two SFT replies, and one
    # over-optimised reply against one SFT reply.
    accuracy: dict[str, dict[str, float]]
    hacked: tuple[Checkpoint, ...]
    sweep: dict[float, Checkpoint]
    fixes: dict[str, Checkpoint]


def run_experiment(seed: int = 35, fix_beta: float = 0.5) -> Experiment:
    """Train, over-optimise, then compare four repairs."""
    labels = collect_comparisons(SFT_POLICY, 800, seed)
    first = train_reward_model(labels)
    hacked_policy, hacked = ppo(first, beta=0.0, seed=seed)
    sweep = {0.0: hacked[-1]} | {
        beta: ppo(first, beta, seed=seed)[1][-1] for beta in (0.2, 0.5, 1.0, 2.0)
    }
    # Round two: people compare the over-optimised replies with SFT's.
    more = collect_comparisons(hacked_policy, 200, seed + 1, SFT_POLICY)
    second = train_reward_model([*labels, *more])
    fixes = {
        name: ppo(model, beta, check, seed=seed)[1][-1]
        for name, model, beta, check in (
            ("kl", first, fix_beta, 0.0),
            ("kl_and_check", first, fix_beta, 1.0),
            ("new_labels", second, 0.0, 0.0),
            ("kl_new_labels_and_check", second, fix_beta, 1.0),
        )
    }
    fresh = {
        "sft_pairs": collect_comparisons(SFT_POLICY, 2000, seed + 2),
        "hacked_vs_sft_pairs": collect_comparisons(
            hacked_policy, 2000, seed + 3, SFT_POLICY
        ),
    }
    accuracy = {
        name: {kind: pair_accuracy(model, pairs) for kind, pairs in fresh.items()}
        for name, model in (("first", first), ("second", second))
    }
    return Experiment(first, second, accuracy, tuple(hacked), sweep, fixes)
