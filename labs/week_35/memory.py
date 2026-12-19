"""Parameter counts and training-memory estimates for a dense decoder.

Counts come from the architecture, so they can be checked against
``sum(p.numel() for p in model.parameters())``. Memory figures are planning
estimates; always confirm peak memory on the real GPU.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from labs.week_35.nf4 import storage_bits_per_parameter

Method = Literal["full", "lora", "qlora"]
GIB = 2**30

ATTENTION = ("q_proj", "k_proj", "v_proj", "o_proj")
MLP = ("gate_proj", "up_proj", "down_proj")
ALL_LINEAR = ATTENTION + MLP


@dataclass(frozen=True)
class ModelSpec:
    """The handful of config values that decide a decoder's size."""

    name: str
    hidden: int
    layers: int
    intermediate: int
    heads: int
    kv_heads: int
    vocab: int
    tied_embeddings: bool

    @property
    def head_dim(self) -> int:
        return self.hidden // self.heads

    @property
    def kv_dim(self) -> int:
        return self.kv_heads * self.head_dim

    def module_shape(self, module: str) -> tuple[int, int]:
        """(in_features, out_features) of one linear module in one layer."""
        h, kv, i = self.hidden, self.kv_dim, self.intermediate
        shapes = {
            "q_proj": (h, h),
            "k_proj": (h, kv),
            "v_proj": (h, kv),
            "o_proj": (h, h),
            "gate_proj": (h, i),
            "up_proj": (h, i),
            "down_proj": (i, h),
        }
        return shapes[module]

    @property
    def linear_parameters(self) -> int:
        """Weights inside the transformer blocks' linear layers (quantisable)."""
        per_layer = sum(a * b for a, b in map(self.module_shape, ALL_LINEAR))
        return per_layer * self.layers

    @property
    def other_parameters(self) -> int:
        """Embeddings, output head and norms: kept in 16-bit by QLoRA."""
        embeddings = self.vocab * self.hidden
        head = 0 if self.tied_embeddings else self.vocab * self.hidden
        norms = self.hidden * (2 * self.layers + 1)
        return embeddings + head + norms

    @property
    def total_parameters(self) -> int:
        return self.linear_parameters + self.other_parameters


# Shapes typical of current open small and mid-size decoders (GQA, SwiGLU MLP).
SPECS: dict[str, ModelSpec] = {
    "dense-0.5b": ModelSpec("dense-0.5b", 896, 24, 4864, 14, 2, 151_936, True),
    "dense-1.7b": ModelSpec("dense-1.7b", 2048, 28, 6144, 16, 8, 151_936, True),
    "dense-8b": ModelSpec("dense-8b", 4096, 32, 14_336, 32, 8, 128_256, False),
}


def lora_parameters(
    spec: ModelSpec, rank: int, targets: tuple[str, ...] = ALL_LINEAR
) -> int:
    """Each adapted module adds A (r x in) and B (out x r): r * (in + out)."""
    if rank < 1:
        raise ValueError("rank_must_be_positive")
    per_layer = sum(rank * sum(spec.module_shape(m)) for m in targets)
    return per_layer * spec.layers


@dataclass(frozen=True)
class MemoryEstimate:
    method: Method
    weights_gib: float
    trainable_state_gib: float
    activations_gib: float
    overhead_gib: float

    @property
    def total_gib(self) -> float:
        return (
            self.weights_gib
            + self.trainable_state_gib
            + self.activations_gib
            + self.overhead_gib
        )

    def fits(self, gpu_gib: float) -> bool:
        return self.total_gib <= gpu_gib


def activation_gib(
    spec: ModelSpec, batch: int, seq_len: int, checkpointing: bool
) -> float:
    """Rough 16-bit activation memory with flash attention.

    Without checkpointing a layer keeps about 34 * hidden bytes per token
    (Korthikanti et al., 2022, without the sequence-squared attention term that
    flash attention removes). With checkpointing only each layer's input
    (2 * hidden bytes per token) is kept, plus one layer recomputed at a time.
    """
    tokens = batch * seq_len
    per_layer_full = 34 * spec.hidden * tokens
    if checkpointing:
        return (2 * spec.hidden * tokens * spec.layers + per_layer_full) / GIB
    return per_layer_full * spec.layers / GIB


def estimate(
    spec: ModelSpec,
    method: Method,
    rank: int = 16,
    targets: tuple[str, ...] = ALL_LINEAR,
    batch: int = 4,
    seq_len: int = 512,
    checkpointing: bool = True,
    overhead_gib: float = 1.0,
) -> MemoryEstimate:
    """Weights + trainable state + activations + a fixed CUDA/framework overhead.

    Trainable state for mixed-precision AdamW is 16 bytes per trainable
    parameter: 16-bit weight copy 2, gradient 2, fp32 master 4, two fp32 moments
    8. Full fine-tuning pays it for every parameter; adapters only for theirs.
    """
    total = spec.total_parameters
    if method == "full":
        weights = 0.0  # the trainable copy is counted in trainable state
        trainable = total
    else:
        trainable = lora_parameters(spec, rank, targets)
        if method == "lora":
            weights = 2.0 * total
        else:
            bits = storage_bits_per_parameter()
            weights = spec.linear_parameters * bits / 8 + 2.0 * spec.other_parameters
    return MemoryEstimate(
        method=method,
        weights_gib=weights / GIB,
        trainable_state_gib=16 * trainable / GIB,
        activations_gib=activation_gib(spec, batch, seq_len, checkpointing),
        overhead_gib=overhead_gib,
    )
