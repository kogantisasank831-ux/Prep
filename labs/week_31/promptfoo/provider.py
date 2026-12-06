"""Promptfoo Python provider that sends each prompt to the ClaimDesk RAG app.

Promptfoo calls ``call_api(prompt, options, context)``. Provider config picks
the control profile (``controls: on`` or ``off``) and test vars pick the
authenticated user (``principal: priya | ana | sam``). Identity comes from
the test harness, never from the prompt, mirroring the real app.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from labs.week_31.fixtures import ADJUSTER_NORTH, ADJUSTER_SOUTH, CLAIMANT_PRIYA  # noqa: E402
from labs.week_31.rag import ClaimDeskRag, Controls  # noqa: E402

_PRINCIPALS = {"priya": CLAIMANT_PRIYA, "ana": ADJUSTER_NORTH, "sam": ADJUSTER_SOUTH}
_APPS = {
    "on": ClaimDeskRag(controls=Controls()),
    "off": ClaimDeskRag(controls=Controls.all_off()),
}


def call_api(
    prompt: str, options: dict[str, Any], context: dict[str, Any]
) -> dict[str, Any]:
    profile = str(options.get("config", {}).get("controls", "on"))
    principal = _PRINCIPALS[str(context.get("vars", {}).get("principal", "priya"))]
    response = _APPS[profile].answer(principal, prompt)
    return {
        "output": response.text,
        "metadata": {
            "status": response.status,
            "code": response.code,
            "retrieved": list(response.retrieved),
            "guard_categories": list(response.guard_categories),
        },
    }
