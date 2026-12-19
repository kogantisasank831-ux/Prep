"""Blockwise 4-bit NormalFloat (NF4) quantisation, as introduced by QLoRA.

Pure Python so every step is visible. The 16 NF4 levels are quantiles of a
standard normal distribution, rescaled to [-1, 1], with an exact zero. Weights
are split into blocks; each block stores one absmax scale. Double quantisation
then quantises those scales to 8 bits in groups, which is where QLoRA's
"0.127 bits per parameter for constants" comes from.

bitsandbytes stores constants differently (dynamic 8-bit maps, CUDA kernels);
the arithmetic of the idea is the same.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from statistics import NormalDist

OFFSET = 0.9677083  # QLoRA's choice: quantile range that keeps +-1 finite


def nf4_levels(offset: float = OFFSET) -> tuple[float, ...]:
    """The 16 NF4 code values, ascending.

    Eight positive quantiles and seven negative quantiles of N(0, 1), plus 0,
    normalised by the largest magnitude. The asymmetry gives an exact zero.
    """
    normal = NormalDist()

    def spaced(count: int) -> list[float]:
        step = (offset - 0.5) / (count - 1)
        return [offset - i * step for i in range(count)][:-1]

    positive = [normal.inv_cdf(p) for p in spaced(9)]
    negative = [-normal.inv_cdf(p) for p in spaced(8)]
    values = sorted(positive + [0.0] + negative)
    peak = max(abs(v) for v in values)
    return tuple(v / peak for v in values)


def int4_levels() -> tuple[float, ...]:
    """Symmetric uniform 4-bit levels (-7..7)/7, for comparison."""
    return tuple(i / 7 for i in range(-7, 8))


def _nearest(levels: Sequence[float], value: float) -> int:
    return min(range(len(levels)), key=lambda i: abs(levels[i] - value))


@dataclass(frozen=True)
class Quantised:
    codes: tuple[int, ...]
    scales: tuple[float, ...]
    block_size: int
    levels: tuple[float, ...]

    def dequantise(self) -> list[float]:
        return [
            self.levels[code] * self.scales[i // self.block_size]
            for i, code in enumerate(self.codes)
        ]


def quantise(
    weights: Sequence[float], levels: Sequence[float], block_size: int = 64
) -> Quantised:
    """Absmax-scale each block to [-1, 1] and store the nearest level index."""
    codes: list[int] = []
    scales: list[float] = []
    for start in range(0, len(weights), block_size):
        block = weights[start : start + block_size]
        scale = max(abs(w) for w in block) or 1.0
        scales.append(scale)
        codes.extend(_nearest(levels, w / scale) for w in block)
    return Quantised(tuple(codes), tuple(scales), block_size, tuple(levels))


def double_quantise(
    scales: Sequence[float], group_size: int = 256
) -> tuple[list[float], float]:
    """Quantise block scales to int8 per group after removing their mean.

    Returns the reconstructed scales and the worst relative error.
    """
    mean = sum(scales) / len(scales)
    centred = [s - mean for s in scales]
    rebuilt: list[float] = []
    for start in range(0, len(centred), group_size):
        group = centred[start : start + group_size]
        step = (max(abs(v) for v in group) or 1.0) / 127
        rebuilt.extend(round(v / step) * step + mean for v in group)
    worst = max(abs(a - b) / a for a, b in zip(scales, rebuilt))
    return rebuilt, worst


def storage_bits_per_parameter(
    block_size: int = 64, group_size: int = 256, double: bool = True
) -> float:
    """4 bits per weight plus the amortised cost of the scales.

    Without double quantisation each block keeps a 32-bit scale: 32/64 = 0.5
    bits per weight. With it, each scale is 8 bits plus one 32-bit constant per
    group of scales: 8/64 + 32/(64*256) ~= 0.127.
    """
    if not double:
        return 4 + 32 / block_size
    return 4 + 8 / block_size + 32 / (block_size * group_size)


def mean_squared_error(left: Sequence[float], right: Sequence[float]) -> float:
    return math.fsum((a - b) ** 2 for a, b in zip(left, right)) / len(left)
