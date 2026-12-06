"""Application metrics in the Prometheus text exposition format.

A real service would normally use ``prometheus_client``. This small registry
shows exactly what Prometheus scrapes: counters that only go up and
histograms made of cumulative buckets, a sum and a count.
"""

from __future__ import annotations

import threading
from collections.abc import Sequence

LATENCY_BUCKETS_MS: tuple[float, ...] = (5, 10, 25, 50, 100, 250, 500, 1000, 2500)


def _labels(pairs: Sequence[tuple[str, str]]) -> str:
    if not pairs:
        return ""
    body = ",".join(
        f'{key}="{value.replace(chr(92), chr(92) * 2).replace(chr(34), chr(92) + chr(34))}"'
        for key, value in pairs
    )
    return "{" + body + "}"


class MetricsRegistry:
    def __init__(self, buckets: Sequence[float] = LATENCY_BUCKETS_MS) -> None:
        if list(buckets) != sorted(set(buckets)) or not buckets:
            raise ValueError("buckets_must_be_sorted_and_unique")
        self._buckets = tuple(float(bound) for bound in buckets)
        self._lock = threading.Lock()
        self._counters: dict[tuple[str, tuple[tuple[str, str], ...]], float] = {}
        self._hist_counts: dict[str, list[int]] = {}
        self._hist_sum: dict[str, float] = {}

    def inc(self, name: str, labels: dict[str, str] | None = None) -> None:
        key = (name, tuple(sorted((labels or {}).items())))
        with self._lock:
            self._counters[key] = self._counters.get(key, 0.0) + 1.0

    def observe(self, name: str, value: float) -> None:
        if value < 0:
            raise ValueError("negative_observation")
        with self._lock:
            counts = self._hist_counts.setdefault(name, [0] * (len(self._buckets) + 1))
            for index, bound in enumerate(self._buckets):
                if value <= bound:
                    counts[index] += 1
            counts[-1] += 1  # +Inf bucket counts everything
            self._hist_sum[name] = self._hist_sum.get(name, 0.0) + value

    def render(self) -> str:
        lines: list[str] = []
        with self._lock:
            names = sorted({name for name, _ in self._counters})
            for name in names:
                lines.append(f"# TYPE {name} counter")
                for (metric, labels), value in sorted(self._counters.items()):
                    if metric == name:
                        lines.append(f"{name}{_labels(labels)} {value:g}")
            for name in sorted(self._hist_counts):
                counts = self._hist_counts[name]
                lines.append(f"# TYPE {name} histogram")
                for bound, count in zip(self._buckets, counts, strict=False):
                    lines.append(f'{name}_bucket{{le="{bound:g}"}} {count}')
                lines.append(f'{name}_bucket{{le="+Inf"}} {counts[-1]}')
                lines.append(f"{name}_sum {self._hist_sum[name]:g}")
                lines.append(f"{name}_count {counts[-1]}")
        return "\n".join(lines) + "\n"
