"""Open-loop load test for any OpenAI-compatible streaming endpoint.

Works against ``vllm serve``, a provider, or this lab's gateway service:

    python -m labs.week_33.loadtest --base-url http://localhost:8033/v1 \
        --model auto --rate 5 --requests 100

*Open loop* means request i is scheduled at time i / rate whatever happens
to earlier requests, and latency is measured from the scheduled time. A
closed-loop tester waits for each response before sending the next one, so
when the server slows down it quietly sends less traffic and hides the
queueing it caused ("coordinated omission").

Only the standard library is used, so it runs anywhere the lab runs.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import Counter
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from labs.week_33.bench import nearest_rank
from labs.week_33.workload import build_trace


@dataclass(frozen=True)
class Sample:
    status: int
    cache: str
    ttft_ms: float
    latency_ms: float
    tokens: int
    finish: str


def stream_once(
    base_url: str,
    model: str,
    prompt: str,
    user: str,
    max_tokens: int,
    scheduled: float,
    timeout_s: float = 60.0,
    api_key: str | None = None,
) -> Sample:
    """Send one streaming request; time from the scheduled send time."""
    body = json.dumps(
        {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
            "stream": True,
            "user": user,
        }
    ).encode()
    headers = {"content-type": "application/json"}
    if api_key:
        headers["authorization"] = f"Bearer {api_key}"
    request = urllib.request.Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=body,
        headers=headers,
        method="POST",
    )
    ttft = 0.0
    tokens = 0
    finish = ""
    try:
        with urllib.request.urlopen(request, timeout=timeout_s) as response:
            cache = response.headers.get("x-cache", "")
            for raw in response:
                line = raw.decode().strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                event = json.loads(data)
                for choice in event.get("choices", []):
                    content = choice.get("delta", {}).get("content") or ""
                    if content:
                        if not ttft:
                            ttft = (time.monotonic() - scheduled) * 1_000
                        tokens += 1
                    if choice.get("finish_reason"):
                        finish = str(choice["finish_reason"])
            status = response.status
    except urllib.error.HTTPError as error:
        return Sample(
            error.code, "", 0.0, (time.monotonic() - scheduled) * 1_000, 0, "error"
        )
    latency = (time.monotonic() - scheduled) * 1_000
    return Sample(status, cache, ttft or latency, latency, tokens, finish)


def run_load(
    base_url: str,
    model: str,
    prompts: Sequence[tuple[str, str]],
    rate_rps: float,
    max_tokens: int = 256,
    workers: int = 64,
    seed: int = 7,
    api_key: str | None = None,
) -> list[Sample]:
    """Fire ``prompts`` as (user, text) pairs with Poisson arrivals at ``rate_rps``."""
    rng = random.Random(seed)
    offsets: list[float] = []
    clock = 0.0
    for _ in prompts:
        clock += rng.expovariate(rate_rps)
        offsets.append(clock)
    start = time.monotonic() + 0.05
    lock = threading.Lock()
    samples: list[Sample] = []

    def fire(index: int) -> None:
        scheduled = start + offsets[index]
        pause = scheduled - time.monotonic()
        if pause > 0:
            time.sleep(pause)
        user, text = prompts[index]
        sample = stream_once(
            base_url, model, text, user, max_tokens, scheduled, api_key=api_key
        )
        with lock:
            samples.append(sample)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(fire, range(len(prompts))))
    return samples


def summarise_samples(samples: Sequence[Sample]) -> dict[str, object]:
    ok = [sample for sample in samples if sample.status == 200]
    summary: dict[str, object] = {
        "requests": len(samples),
        "ok": len(ok),
        "statuses": dict(Counter(str(sample.status) for sample in samples)),
        "cache": dict(Counter(sample.cache or "none" for sample in ok)),
        "finish": dict(Counter(sample.finish for sample in ok)),
    }
    if ok:
        for name, values in (
            ("ttft", [sample.ttft_ms for sample in ok]),
            ("latency", [sample.latency_ms for sample in ok]),
        ):
            for percentile in (50, 95, 99):
                summary[f"{name}_p{percentile}_ms"] = round(
                    nearest_rank(values, percentile), 1
                )
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://localhost:8033/v1")
    parser.add_argument("--model", default="auto")
    parser.add_argument("--rate", type=float, default=5.0)
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--max-tokens", type=int, default=256)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument(
        "--api-key-env", default="", help="Name of an env var holding a key"
    )
    args = parser.parse_args(argv)
    api_key = os.environ.get(args.api_key_env) if args.api_key_env else None
    trace = build_trace(args.seed, requests=args.requests, rate_rps=args.rate)
    prompts = [(request.tenant, request.text) for request in trace]
    samples = run_load(
        args.base_url,
        args.model,
        prompts,
        args.rate,
        args.max_tokens,
        seed=args.seed,
        api_key=api_key,
    )
    sys.stdout.write(
        json.dumps(summarise_samples(samples), indent=2, sort_keys=True) + "\n"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
