"""Trainable-parameter counts and trade-offs for fine-tuning methods.

Every count is derived from the same :class:`ModelSpec`, so methods can be
compared on one model. "Mergeable" means the learned change can be folded into
the base weights, leaving inference cost unchanged.
"""

from __future__ import annotations

from dataclasses import dataclass

from labs.week_35.memory import ALL_LINEAR, ModelSpec, lora_parameters


@dataclass(frozen=True)
class MethodCard:
    name: str
    family: str
    trains: str
    mergeable: bool
    inference_cost: str
    note: str


CARDS: dict[str, MethodCard] = {
    "full": MethodCard(
        "full",
        "full",
        "every weight",
        True,
        "none",
        "Most capacity, most memory, highest forgetting risk; one full copy per task.",
    ),
    "lora": MethodCard(
        "lora",
        "reparameterisation",
        "low-rank A and B beside chosen linears",
        True,
        "none once merged",
        "Default PEFT choice; rank and targets set capacity.",
    ),
    "qlora": MethodCard(
        "qlora",
        "reparameterisation",
        "LoRA adapters over a frozen 4-bit base",
        True,
        "none once merged into a 16-bit base (re-evaluate after merging)",
        "Same trainable parameters as LoRA; the saving is in the frozen base.",
    ),
    "dora": MethodCard(
        "dora",
        "reparameterisation",
        "LoRA direction plus one magnitude per output feature",
        True,
        "none once merged; slower training step",
        "Splits each weight into magnitude and direction; often closes part of the gap to full tuning at low rank.",
    ),
    "adapter": MethodCard(
        "adapter",
        "additive",
        "small bottleneck MLPs inserted after sublayers",
        False,
        "extra sequential layers on every token",
        "The original PEFT idea; adds latency because it cannot be merged.",
    ),
    "prefix": MethodCard(
        "prefix",
        "soft prompt",
        "virtual key/value vectors at every layer",
        False,
        "uses part of the attention context",
        "Strong for generation with tiny storage; trained through a reparameterising MLP for stability.",
    ),
    "prompt": MethodCard(
        "prompt",
        "soft prompt",
        "virtual token embeddings at the input only",
        False,
        "uses part of the context",
        "Fewest parameters; competitive mainly on large models.",
    ),
    "ia3": MethodCard(
        "ia3",
        "scaling",
        "learned vectors that rescale keys, values and MLP activations",
        True,
        "none once merged",
        "Even fewer parameters than LoRA; less capacity for new formats.",
    ),
    "bitfit": MethodCard(
        "bitfit",
        "selective",
        "bias terms only",
        True,
        "none",
        "Needs biases: many current decoders have none or only on q/k/v.",
    ),
}


def dora_parameters(
    spec: ModelSpec, rank: int, targets: tuple[str, ...] = ALL_LINEAR
) -> int:
    magnitudes = sum(spec.module_shape(m)[1] for m in targets) * spec.layers
    return lora_parameters(spec, rank, targets) + magnitudes


def adapter_parameters(spec: ModelSpec, bottleneck: int) -> int:
    """Two bottleneck adapters per layer (after attention and after the MLP).

    Each is down (h x m + m) and up (m x h + h).
    """
    one = spec.hidden * bottleneck + bottleneck + bottleneck * spec.hidden + spec.hidden
    return 2 * one * spec.layers


def prefix_parameters(spec: ModelSpec, virtual_tokens: int) -> int:
    """Stored prefix: one key and one value vector per virtual token per layer.

    With grouped-query attention the cache width is ``kv_dim``, not ``hidden``.
    The reparameterising MLP used during training is discarded afterwards.
    """
    return virtual_tokens * spec.layers * 2 * spec.kv_dim


def prompt_tuning_parameters(spec: ModelSpec, virtual_tokens: int) -> int:
    return virtual_tokens * spec.hidden


def ia3_parameters(spec: ModelSpec) -> int:
    """Scale keys, values and the MLP's inner activation in every layer."""
    return (2 * spec.kv_dim + spec.intermediate) * spec.layers


def bitfit_parameters(spec: ModelSpec, qkv_bias: bool) -> int:
    if not qkv_bias:
        return 0
    return (spec.hidden + 2 * spec.kv_dim) * spec.layers


def trainable_table(
    spec: ModelSpec,
    rank: int = 16,
    bottleneck: int = 64,
    virtual_tokens: int = 20,
    qkv_bias: bool = False,
) -> dict[str, int]:
    """Trainable parameters per method on one model."""
    lora = lora_parameters(spec, rank)
    return {
        "full": spec.total_parameters,
        "lora": lora,
        "qlora": lora,
        "dora": dora_parameters(spec, rank),
        "adapter": adapter_parameters(spec, bottleneck),
        "prefix": prefix_parameters(spec, virtual_tokens),
        "prompt": prompt_tuning_parameters(spec, virtual_tokens),
        "ia3": ia3_parameters(spec),
        "bitfit": bitfit_parameters(spec, qkv_bias),
    }


def merged_weight(
    base: list[list[float]],
    a: list[list[float]],
    b: list[list[float]],
    alpha: float,
    rank: int,
    rslora: bool = False,
) -> list[list[float]]:
    """W' = W + scale * B @ A, with scale alpha/r (or alpha/sqrt(r) for rsLoRA).

    ``base`` is out x in, ``b`` is out x r, ``a`` is r x in.
    """
    scale = alpha / (rank**0.5 if rslora else rank)
    return [
        [
            base[o][i] + scale * sum(b[o][k] * a[k][i] for k in range(rank))
            for i in range(len(base[0]))
        ]
        for o in range(len(base))
    ]
