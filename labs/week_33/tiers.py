"""The two synthetic model tiers the gateway can call.

``strong`` is a large hosted or self-hosted model; ``cheap`` is a small,
quantised or older model. Ratios matter more than absolutes: the cheap tier
costs about a tenth per token, decodes about twice as fast, has more
concurrent slots and is clearly weaker on hard requests.
"""

from __future__ import annotations

from labs.week_33.models import ModelTier

STRONG = ModelTier(
    name="strong",
    input_usd_per_mtok=3.0,
    output_usd_per_mtok=15.0,
    cached_input_multiplier=0.1,
    base_ms=300.0,
    prefill_tokens_per_ms=8.0,
    ms_per_output_token=16.0,
    slots=32,
    batch_slowdown=0.6,
    accuracy_easy=0.98,
    accuracy_hard=0.94,
)

CHEAP = ModelTier(
    name="cheap",
    input_usd_per_mtok=0.25,
    output_usd_per_mtok=1.25,
    cached_input_multiplier=0.1,
    base_ms=150.0,
    prefill_tokens_per_ms=20.0,
    ms_per_output_token=7.0,
    slots=48,
    batch_slowdown=0.5,
    accuracy_easy=0.96,
    accuracy_hard=0.62,
)

TIERS: dict[str, ModelTier] = {tier.name: tier for tier in (STRONG, CHEAP)}
