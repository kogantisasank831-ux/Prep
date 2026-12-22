"""CLI for the Week 41 caching and batching lab (offline, no API key).

python -m labs.week_41.demo agent                    # one tool loop, six prompt layouts
python -m labs.week_41.demo agent --provider openai
python -m labs.week_41.demo calls --layout clock-first   # usage of every model call
python -m labs.week_41.demo doctor                   # name the cause of five cache misses
python -m labs.week_41.demo lifetime                 # which cache lifetime pays at which gap
python -m labs.week_41.demo fanout                   # 20 parallel workers, cold and warmed
python -m labs.week_41.demo lanes                    # sync, batch, and batch plus cache
python -m labs.week_41.demo batch                    # failures, retries and a lost reply
python -m labs.week_41.demo deadline                 # wait for the batch or cut over
python -m labs.week_41.demo smoke                    # everything, with assertions, for CI
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, replace

from labs.week_41 import agent as loop
from labs.week_41.batch import (
    FakeBatches,
    Item,
    Ledger,
    LostReply,
    custom_id,
    run,
    submit,
)
from labs.week_41.config import LabConfig, Provider, load_config
from labs.week_41.doctor import diagnose
from labs.week_41.economics import (
    break_even_hit_rate,
    hedge,
    lane_table,
    requests_per_minute,
)
from labs.week_41.lifetime import break_even_requests, fan_out, gap_table
from labs.week_41.prompt import Request
from labs.week_41.usage import input_cost

REPORT_TEXTS = (
    "Dishwasher will not drain, filter clear.",
    "Pump hums but does not turn.",
    "Smoke from heater relay, unit isolated.",
    "Door latch broken, replaced.",
    "Routine service, no fault found.",
)


def agent_payload(config: LabConfig, provider: Provider) -> dict[str, object]:
    return {
        layout: loop.summary(provider, config.agent, layout) for layout in loop.LAYOUTS
    }


def calls_payload(config: LabConfig, provider: Provider, layout: str) -> list[object]:
    return [
        {
            "call": i,
            "fresh": u.fresh,
            "read": u.read,
            "written": sum(u.written.values()),
        }
        for i, u in enumerate(loop.run(provider, config.agent, layout), start=1)
    ]


def broken_pairs(
    config: LabConfig, provider: Provider
) -> dict[str, tuple[Request, Request]]:
    """Consecutive requests, each with one planted mistake."""

    def pair(layout: str, call: int = 2) -> tuple[Request, Request]:
        return (
            loop.build(provider, config.agent, layout, call),
            loop.build(provider, config.agent, layout, call + 1),
        )

    before, after = pair("static-and-tail")
    tools = after.blocks[0]
    return {
        "healthy": (before, after),
        "clock in the system prompt": pair("clock-first"),
        "tool list rebuilt": (
            before,
            replace(
                after,
                blocks=(
                    replace(tools, text="read_error_log, lookup_part, …"),
                    *after.blocks[1:],
                ),
            ),
        ),
        "old results dropped": pair("trimmed", config.agent.keep_last_results),
        "routed to another model": (before, replace(after, model="a-cheaper-model")),
        "forty new blocks in one turn": pair("tail-past-lookback"),
    }


def doctor_payload(config: LabConfig, provider: Provider) -> dict[str, object]:
    return {
        name: asdict(diagnose(a, b, provider))
        for name, (a, b) in broken_pairs(config, provider).items()
    }


def lifetime_payload(provider: Provider) -> dict[str, object]:
    return {
        "break_even_requests": {
            t: break_even_requests(provider, t) for t in provider.write
        },
        "twelve_requests_sharing_14k_tokens": gap_table(provider),
    }


def fanout_payload(config: LabConfig, provider: Provider) -> dict[str, object]:
    out: dict[str, object] = {}
    for name, warm in (("all at once", False), ("one first", True)):
        usage = fan_out(provider, config.fanout, warm_first=warm)
        out[name] = {
            "read": usage.read,
            "written": sum(usage.written.values()),
            "input_usd": round(input_cost(usage, provider), 4),
        }
    return out


def lanes_payload(config: LabConfig, provider: Provider) -> dict[str, object]:
    return {
        "usd": lane_table(provider, config.job),
        "break_even_hit_rate": {
            t: round(break_even_hit_rate(provider, t), 3) for t in provider.write
        },
        "requests_per_minute": {
            "uncached": requests_per_minute(provider, config.throughput, cached=False),
            "cached": requests_per_minute(provider, config.throughput, cached=True),
        },
    }


def sample_reports(count: int = 50) -> list[Item]:
    return [
        Item(custom_id(f"rep-{i:04d}", "v3", text), text)
        for i, text in ((i, REPORT_TEXTS[i % len(REPORT_TEXTS)]) for i in range(count))
    ]


def batch_payload(provider: Provider) -> dict[str, object]:
    items = sample_reports()
    faults = {
        items[3].custom_id: ["expired"],
        items[8].custom_id: ["api_error", "expired"],
        items[13].custom_id: ["api_error"] * 3,
        items[21].custom_id: ["invalid_request_error"],
        items[34].custom_id: ["truncated"],
        items[40].custom_id: ["bad_label"],
    }
    service = FakeBatches(faults=faults, lose_reply_on=1)
    ledger = Ledger()
    ledger.add(items)
    crashed = False
    try:
        submit(ledger, service, provider)
    except LostReply:
        crashed = True  # the process dies here; a new one starts below
    rounds = run(ledger, service, provider)
    return {
        "crashed_after_create": crashed,
        "rounds": rounds,
        "batches_created": len(service.list_batches()),
        "added_on_rerun": ledger.add(items),
        "states": ledger.counts(),
        "review": ledger.outcomes("review"),
        "billed_more_than_once": sum(n > 1 for n in service.billed.values()),
    }


def deadline_payload(config: LabConfig, provider: Provider) -> dict[str, object]:
    return {
        night: asdict(hedge(provider, config.job, config.deadline, night))
        for night in config.deadline.progress
    }


def smoke(config: LabConfig) -> dict[str, object]:
    def check(condition: bool, message: str) -> None:
        if not condition:
            raise SystemExit(f"smoke: {message}")

    for name, provider in config.providers.items():
        costs = {
            layout: loop.summary(provider, config.agent, layout)["input_usd"]
            for layout in loop.LAYOUTS
        }
        check(
            min(costs, key=lambda k: float(str(costs[k]))) == "static-and-tail",
            f"{name}: caching the static prefix and the tail should be cheapest",
        )
        check(
            float(str(costs["clock-first"])) > float(str(costs["no-cache"])),
            f"{name}: a clock at the top should cost more than no caching",
        )
        causes = {
            k: diagnose(a, b, provider).cause
            for k, (a, b) in broken_pairs(config, provider).items()
        }
        check(causes["healthy"] == "none", f"{name}: healthy pair misdiagnosed")
        check(
            causes["clock in the system prompt"] == "edited in place", f"{name}: clock"
        )
        cold = fan_out(provider, config.fanout, warm_first=False)
        warm = fan_out(provider, config.fanout, warm_first=True)
        check(cold.read == 0 < warm.read, f"{name}: only a warmed fan-out reads")
    batch = batch_payload(config.providers["claude"])
    check(batch["batches_created"] == batch["rounds"], "recovery must not resubmit")
    check(batch["states"] == {"done": 46, "review": 4}, f"ledger: {batch['states']}")
    check(batch["billed_more_than_once"] == 0, "an item was paid for twice")
    return {"checked_prices": config.checked, "batch": batch, "ok": True}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "command",
        choices=(
            "agent",
            "calls",
            "doctor",
            "lifetime",
            "fanout",
            "lanes",
            "batch",
            "deadline",
            "smoke",
        ),
    )
    parser.add_argument("--provider", choices=("claude", "openai"), default="claude")
    parser.add_argument("--layout", choices=loop.LAYOUTS, default="static-and-tail")
    args = parser.parse_args(argv)

    config = load_config()
    provider = config.providers[args.provider]
    payload: object
    if args.command == "agent":
        payload = agent_payload(config, provider)
    elif args.command == "calls":
        payload = calls_payload(config, provider, args.layout)
    elif args.command == "doctor":
        payload = doctor_payload(config, provider)
    elif args.command == "lifetime":
        payload = lifetime_payload(provider)
    elif args.command == "fanout":
        payload = fanout_payload(config, provider)
    elif args.command == "lanes":
        payload = lanes_payload(config, provider)
    elif args.command == "batch":
        payload = batch_payload(provider)
    elif args.command == "deadline":
        payload = deadline_payload(config, provider)
    else:
        payload = smoke(config)
    json.dump(payload, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
