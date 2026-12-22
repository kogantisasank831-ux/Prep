"""Watch prompt caching and a small batch on the real OpenAI API.

    pip install -r labs/week_41/live/requirements.txt
    export OPENAI_API_KEY=...
    python -m labs.week_41.live.openai_live cache --yes
    python -m labs.week_41.live.openai_live batch --yes
    python -m labs.week_41.live.openai_live batch --yes --resume batch_...

Costs a few US cents or less. Nothing is sent without --yes.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from typing import Any

import openai

from labs.week_41.batch import Label, Result, custom_id, judge
from labs.week_41.config import load_config
from labs.week_41.live.shared import REPORTS, RUBRIC, show
from labs.week_41.usage import from_openai

PROVIDER = load_config().providers["openai"]


def params(report: str) -> dict[str, Any]:
    # Top-level `instructions` cannot carry a breakpoint, so the rubric goes in
    # a developer message whose block marks the end of the reusable prefix.
    rubric = {
        "type": "input_text",
        "text": RUBRIC,
        "prompt_cache_breakpoint": {"mode": "explicit"},
    }
    return {
        "model": PROVIDER.model,
        "max_output_tokens": 2_000,
        "reasoning": {"effort": "low"},
        "prompt_cache_options": {"mode": "explicit", "ttl": "30m"},
        "input": [
            {"role": "developer", "content": [rubric]},
            {"role": "user", "content": f"<report>{report}</report>"},
        ],
        "text": {
            "format": {
                "type": "json_schema",
                "name": "label",
                "strict": True,
                "schema": Label.model_json_schema(),
            }
        },
    }


def cache(client: openai.OpenAI) -> None:
    for i, report in enumerate(REPORTS[:3], start=1):
        response = client.responses.create(**params(report))
        assert response.usage is not None
        show(f"call {i}", from_openai(response.usage.to_dict()), PROVIDER)
        print("   ", response.output_text)


def output_text(body: dict[str, Any]) -> str:
    return "".join(
        part["text"]
        for item in body["output"]
        if item["type"] == "message"
        for part in item["content"]
        if part["type"] == "output_text"
    )


def judge_line(line: dict[str, Any]) -> tuple[str, str]:
    cid, error, response = line["custom_id"], line.get("error"), line.get("response")
    if error:
        kind = "expired" if error["code"] == "batch_expired" else "errored"
        return judge(Result(cid, kind, error=error["code"]))  # type: ignore[arg-type]
    if response["status_code"] >= 400:
        permanent = response["status_code"] in (400, 404, 422)
        reason = "invalid_request_error" if permanent else "api_error"
        return judge(Result(cid, "errored", error=reason))
    body = response["body"]
    show(cid, from_openai(body["usage"]), PROVIDER, batch=True)
    stop = "end_turn" if body["status"] == "completed" else body["status"]
    return judge(Result(cid, "succeeded", output_text(body), stop))


def batch(client: openai.OpenAI, resume: str | None) -> None:
    if resume:
        job = client.batches.retrieve(resume)
    else:
        lines = "".join(
            json.dumps(
                {
                    "custom_id": custom_id(f"rep-{i:04d}", "v3", report),
                    "method": "POST",
                    "url": "/v1/responses",
                    "body": params(report),
                }
            )
            + "\n"
            for i, report in enumerate(REPORTS)
        )
        upload = client.files.create(
            file=("reports.jsonl", lines.encode()), purpose="batch"
        )
        job = client.batches.create(
            input_file_id=upload.id,
            endpoint="/v1/responses",
            completion_window="24h",
            metadata={"job": "report-labels", "prompt_version": "v3"},
        )
    print(f"batch {job.id}: if this stops, rerun with --resume {job.id}")
    while job.status not in ("completed", "failed", "expired", "cancelled"):
        time.sleep(30)
        job = client.batches.retrieve(job.id)
        print("  ", job.status)
    if job.status == "failed":  # the whole file was rejected, nothing ran
        sys.exit(f"batch rejected: {job.errors}")
    for file_id in (job.output_file_id, job.error_file_id):  # either can be absent
        if file_id:
            for raw in client.files.content(file_id).text.splitlines():
                print("   ", judge_line(json.loads(raw)))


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
    client = openai.OpenAI()
    if args.command == "cache":
        cache(client)
    else:
        batch(client, args.resume)


if __name__ == "__main__":
    main()
