"""What the two live scripts share: the rubric, sample reports and a printer."""

from __future__ import annotations

from pathlib import Path

from labs.week_41.config import Provider
from labs.week_41.usage import Usage, cost

RUBRIC = (Path(__file__).parents[1] / "data" / "rubric.md").read_text(encoding="utf-8")

REPORTS = (
    "Will not empty. Filter blocked with labels, cleared, two test cycles fine.",
    "Pump hums, no movement. Fitted CG-P210, tested.",
    "Cold water only. Relay scorched, burning smell. Isolated, part on order.",
    "Door will not lock. Strike plate bent, replaced CG-D034.",
    "Annual service. No fault found.",
)


def show(label: str, usage: Usage, provider: Provider, *, batch: bool = False) -> None:
    print(
        f"{label}: fresh {usage.fresh}, read {usage.read},"
        f" written {dict(usage.written)}, output {usage.output},"
        f" ${cost(usage, provider, batch=batch):.6f}"
    )
