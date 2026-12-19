"""CLI for the Week 33 serving lab.

python -m labs.week_33.demo compare                 # before/after table
python -m labs.week_33.demo bench --config gateway  # repeated-seed report
python -m labs.week_33.demo gate --candidate gateway-loose-cache   # exits 1
python -m labs.week_33.demo gate --candidate gateway               # exits 0
python -m labs.week_33.demo calibrate               # choose the router cut-off
python -m labs.week_33.demo capacity                # replicas, break-even, quantisation
python -m labs.week_33.demo update-baseline         # rewrite baseline.json on purpose
python -m labs.week_33.demo smoke                   # everything, as CI runs it
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from labs.week_33.bench import benchmark
from labs.week_33.capacity import (
    HOURS_PER_MONTH,
    QUANT_CANDIDATES,
    blended_usd_per_mtok,
    break_even_mtok_per_month,
    choose_quantisation,
    replicas_needed,
    self_host_usd_per_mtok,
)
from labs.week_33.config import load_configs
from labs.week_33.gate import BASELINE_PATH, load_report, run_gate, save_report
from labs.week_33.models import BenchmarkReport, GateResult
from labs.week_33.router import calibrate_threshold, complexity_score
from labs.week_33.simulate import answer_correct
from labs.week_33.tiers import CHEAP, STRONG
from labs.week_33.workload import build_trace

COMPARE_METRICS = (
    "p50_ms",
    "p95_ms",
    "miss_p95_ms",
    "ttft_p95_ms",
    "cost_per_request_usd",
    "quality",
    "exact_hit_rate",
    "semantic_hit_rate",
    "false_hit_rate",
    "strong_share",
    "escalation_rate",
    "prefix_cached_share",
)


def bench_report(name: str) -> BenchmarkReport:
    return benchmark(load_configs()[name])[0]


def compare_payload(
    names: tuple[str, ...] = ("direct", "prefix-first", "gateway"),
) -> dict[str, object]:
    table: dict[str, dict[str, float]] = {}
    for name in names:
        report = bench_report(name)
        table[name] = {
            metric: report.metrics[metric].mean for metric in COMPARE_METRICS
        }
    before, after = table[names[0]], table[names[-1]]
    change = {
        metric: round((after[metric] - before[metric]) / before[metric], 4)
        for metric in ("p95_ms", "ttft_p95_ms", "cost_per_request_usd")
    }
    return {"configs": table, "relative_change_first_to_last": change}


def gate_payload(candidate: str, baseline_path: Path = BASELINE_PATH) -> GateResult:
    return run_gate(load_report(baseline_path), bench_report(candidate))


def calibrate_payload(quality_floor: float = 0.95) -> dict[str, object]:
    """Label a development trace with both tiers' correctness, then pick the cut-off."""
    trace = build_trace(seed=101, requests=400)
    scores = [complexity_score(request.text) for request in trace]
    cheap = [answer_correct(101, request, CHEAP) for request in trace]
    strong = [answer_correct(101, request, STRONG) for request in trace]
    choice = calibrate_threshold(scores, cheap, strong, quality_floor)
    return {
        "quality_floor": quality_floor,
        "threshold": choice.threshold,
        "strong_share": round(choice.strong_share, 4),
        "expected_quality": choice.expected_quality,
        "all_strong_quality": round(sum(strong) / len(strong), 4),
        "all_cheap_quality": round(sum(cheap) / len(cheap), 4),
    }


def capacity_payload() -> dict[str, object]:
    blended = blended_usd_per_mtok(
        2_600, 300, STRONG.input_usd_per_mtok, STRONG.output_usd_per_mtok
    )
    cheap_blended = blended_usd_per_mtok(
        2_600, 300, CHEAP.input_usd_per_mtok, CHEAP.output_usd_per_mtok
    )
    self_host = self_host_usd_per_mtok(
        gpu_usd_per_hour=2.5, gpus=1, tokens_per_second=3_500, utilisation=0.4
    )
    quant = choose_quantisation(
        QUANT_CANDIDATES,
        reference_quality=0.912,
        max_quality_drop=0.02,
        memory_budget_gib=10.0,
    )
    edge = choose_quantisation(
        QUANT_CANDIDATES,
        reference_quality=0.912,
        max_quality_drop=0.02,
        memory_budget_gib=6.0,
        runtime="llama.cpp",
    )
    return {
        "replicas_for_6rps_at_8s_with_32_slots": replicas_needed(6, 8.0, 32, 0.7),
        "replicas_for_40rps_at_8s_with_32_slots": replicas_needed(40, 8.0, 32, 0.7),
        "strong_api_blended_usd_per_mtok": round(blended, 4),
        "cheap_api_blended_usd_per_mtok": round(cheap_blended, 4),
        "self_host_usd_per_mtok_at_40pct": round(self_host, 4),
        "one_gpu_capacity_mtok_per_month_at_40pct": round(
            3_500 * 3_600 * HOURS_PER_MONTH * 0.4 / 1e6, 1
        ),
        "break_even_vs_strong_mtok_per_month": round(
            break_even_mtok_per_month(2.5, 1, blended), 1
        ),
        "break_even_vs_strong_with_ops_time": round(
            break_even_mtok_per_month(2.5, 1, blended, fixed_ops_usd_per_month=3_000.0),
            1,
        ),
        "break_even_vs_cheap_mtok_per_month": round(
            break_even_mtok_per_month(2.5, 1, cheap_blended), 1
        ),
        "gpu_quantisation": quant.chosen.name,
        "gpu_rejected": [list(item) for item in quant.rejected],
        "edge_quantisation": edge.chosen.name,
    }


def smoke() -> dict[str, object]:
    configs = load_configs()
    compare = compare_payload()
    change = compare["relative_change_first_to_last"]
    assert isinstance(change, dict)
    if not (change["cost_per_request_usd"] < -0.5 and change["p95_ms"] < -0.3):
        raise SystemExit("smoke: gateway should cut cost and p95 against direct")
    baseline = load_report()
    if baseline.config != "gateway":
        raise SystemExit("smoke: committed baseline must be the gateway config")
    fresh = benchmark(configs["gateway"])[0]
    if fresh.metrics != baseline.metrics:
        raise SystemExit(
            "smoke: baseline.json is stale; run update-baseline and review"
        )
    verdicts = {
        name: run_gate(baseline, bench_report(name)).passed
        for name in (
            "gateway",
            "gateway-loose-cache",
            "gateway-no-cascade",
            "prefix-first",
        )
    }
    if verdicts != {
        "gateway": True,
        "gateway-loose-cache": False,
        "gateway-no-cascade": False,
        "prefix-first": False,
    }:
        raise SystemExit(f"smoke: unexpected gate verdicts {verdicts}")
    calibration = calibrate_payload()
    capacity = capacity_payload()
    return {
        "compare": change,
        "gate_verdicts": verdicts,
        "router_threshold": calibration["threshold"],
        "gpu_quantisation": capacity["gpu_quantisation"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=(
            "compare",
            "bench",
            "gate",
            "calibrate",
            "capacity",
            "update-baseline",
            "smoke",
        ),
        nargs="?",
        default="smoke",
    )
    parser.add_argument("--config", default="gateway")
    parser.add_argument("--candidate", default="gateway")
    parser.add_argument("--baseline", type=Path, default=BASELINE_PATH)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    status = 0
    payload: object
    if args.command == "compare":
        payload = compare_payload()
    elif args.command == "bench":
        report = bench_report(args.config)
        if args.out is not None:
            save_report(report, args.out)
        payload = report.model_dump(mode="json")
    elif args.command == "gate":
        result = gate_payload(args.candidate, args.baseline)
        payload = result.model_dump(mode="json")
        status = 0 if result.passed else 1
    elif args.command == "calibrate":
        payload = calibrate_payload()
    elif args.command == "capacity":
        payload = capacity_payload()
    elif args.command == "update-baseline":
        report = bench_report("gateway")
        save_report(report, args.baseline)
        payload = {"wrote": str(args.baseline), "config": report.config}
    else:
        payload = smoke()
    sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
