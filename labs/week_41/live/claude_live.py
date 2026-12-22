"""Watch prompt caching and a small batch on the real Claude API.

    pip install -r labs/week_41/live/requirements.txt
    export ANTHROPIC_API_KEY=...          # or sign in with `ant auth login`
    python -m labs.week_41.live.claude_live cache --yes
    python -m labs.week_41.live.claude_live batch --yes
    python -m labs.week_41.live.claude_live batch --yes --resume msgbatch_...

Costs a few US cents or less. Nothing is sent without --yes.
"""

from __future__ import annotations

import argparse
import sys
import time
from typing import Any

import anthropic

from labs.week_41.batch import Label, Result, custom_id, judge
from labs.week_41.config import load_config
from labs.week_41.live.shared import REPORTS, RUBRIC, show
from labs.week_41.usage import from_claude

PROVIDER = load_config().providers["claude"]


def params(report: str, ttl: str) -> dict[str, Any]:
    return {
        "model": PROVIDER.model,
        "max_tokens": 2_000,  # leaves room for thinking, which counts as output
        "system": [
            {
                "type": "text",
                "text": RUBRIC,
                "cache_control": {"type": "ephemeral", "ttl": ttl},
            }
        ],
        "messages": [{"role": "user", "content": f"<report>{report}</report>"}],
        "output_config": {
            "effort": "low",
            "format": {"type": "json_schema", "schema": Label.model_json_schema()},
        },
    }


def body(message: Any) -> str:
    return next((b.text for b in reversed(message.content) if b.type == "text"), "")


def cache(client: anthropic.Anthropic) -> None:
    previous: str | None = None
    for i, report in enumerate(REPORTS[:3], start=1):
        message = client.messages.create(
            **params(report, "5m"), diagnostics={"previous_message_id": previous}
        )
        previous = message.id
        show(f"call {i}", from_claude(message.usage.to_dict()), PROVIDER)
        print("   ", body(message), "| diagnostics:", message.diagnostics)


def batch(client: anthropic.Anthropic, resume: str | None) -> None:
    ids = {custom_id(f"rep-{i:04d}", "v3", r): r for i, r in enumerate(REPORTS)}
    if resume:
        job = client.messages.batches.retrieve(resume)
    else:
        requests: Any = [
            {"custom_id": cid, "params": params(report, "1h")}
            for cid, report in ids.items()
        ]
        job = client.messages.batches.create(requests=requests)
    print(f"batch {job.id}: if this stops, rerun with --resume {job.id}")
    while job.processing_status != "ended":
        time.sleep(30)
        job = client.messages.batches.retrieve(job.id)
        print("  ", job.processing_status, job.request_counts.to_dict())
    for line in client.messages.batches.results(job.id):  # any order
        outcome = line.result
        if outcome.type == "succeeded":
            message = outcome.message
            result = Result(
                line.custom_id, "succeeded", body(message), message.stop_reason or ""
            )
            show(
                line.custom_id,
                from_claude(message.usage.to_dict()),
                PROVIDER,
                batch=True,
            )
        elif outcome.type == "errored":
            result = Result(line.custom_id, "errored", error=outcome.error.error.type)
        else:  # expired or canceled: never sent, never billed, safe to resend
            result = Result(line.custom_id, "expired")
        print("   ", judge(result))


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("command", choices=("cache", "batch"))
    parser.add_argument("--yes", action="store_true", help="agree to spend money")
    parser.add_argument("--resume", help="collect an existing batch")
    args = parser.parse_args()
    if not args.yes:
        sys.exit("This calls a paid API. Add --yes to run it.")
    client = anthropic.Anthropic()
    if args.command == "cache":
        cache(client)
    else:
        batch(client, args.resume)


if __name__ == "__main__":
    main()
