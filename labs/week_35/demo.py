"""CLI for the Week 35 fine-tuning lab.

python -m labs.week_35.demo data --out data/week35   # export SFT, preference and test files
python -m labs.week_35.demo memory                   # full vs LoRA vs QLoRA memory, three model sizes
python -m labs.week_35.demo methods                  # trainable parameters per PEFT method
python -m labs.week_35.demo nf4                      # NF4 levels and error versus uniform int4
python -m labs.week_35.demo preference               # DPO, IPO, SimPO, ORPO and KTO on one pair
python -m labs.week_35.demo rlhf                     # reward model, PPO and reward hacking
python -m labs.week_35.demo config                   # validate qlora.toml against the data
python -m labs.week_35.demo gate                     # ship gate on simulated predictions
python -m labs.week_35.demo score --runs runs/w35    # ship gate on real predictions
python -m labs.week_35.demo smoke                    # everything, offline, for CI
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import tempfile
from pathlib import Path

from labs.week_35.config import DEFAULT_PATH, load_config
from labs.week_35.data import (
    GENERAL_PROBES,
    build_datasets,
    leakage,
    messages,
    preference_pairs,
    to_sft_record,
)
from labs.week_35.evaluate import Report, agreement, score, ship_gate
from labs.week_35.memory import SPECS, estimate
from labs.week_35.nf4 import (
    double_quantise,
    int4_levels,
    mean_squared_error,
    nf4_levels,
    quantise,
    storage_bits_per_parameter,
)
from labs.week_35.peft_methods import CARDS, trainable_table
from labs.week_35.preference import (
    Pair,
    dpo_loss,
    ipo_loss,
    kto_loss,
    orpo_loss,
    simpo_loss,
)
from labs.week_35.rlhf import (
    EXTRA_SENTENCES,
    FEATURES,
    Checkpoint,
    Reply,
    render,
    reply_notes,
    run_experiment,
)
from labs.week_35.simulate import PROFILES, simulated_outputs
from labs.week_35.template import encode, longest_example


def write_jsonl(path: Path, rows: list[dict[str, object]]) -> None:
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))


def data_payload(out: Path) -> dict[str, object]:
    datasets = build_datasets()
    out.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    for split in ("train", "validation", "test"):
        notes = datasets.split(split)
        name = "test" if split == "test" else f"sft_{split}"
        write_jsonl(out / f"{name}.jsonl", [to_sft_record(n) for n in notes])
        counts[name] = len(notes)
    pairs = preference_pairs(datasets.split("train"))
    write_jsonl(
        out / "preference_train.jsonl",
        [
            {
                "prompt": messages(p.prompt),
                "chosen": [{"role": "assistant", "content": p.chosen}],
                "rejected": [{"role": "assistant", "content": p.rejected}],
            }
            for p in pairs
        ],
    )
    counts["preference_train"] = len(pairs)
    hits = leakage(datasets.split("train"), datasets.split("test"))
    return {"out": str(out), "files": counts, "near_duplicate_test_notes": len(hits)}


def memory_payload() -> dict[str, object]:
    rows: dict[str, object] = {}
    for name, spec in SPECS.items():
        rows[name] = {
            "parameters": spec.total_parameters,
            **{
                method: round(estimate(spec, method).total_gib, 1)
                for method in ("full", "lora", "qlora")
            },
        }
    return {"gib_batch4_seq512_checkpointed": rows}


def methods_payload() -> dict[str, object]:
    spec = SPECS["dense-1.7b"]
    table = trainable_table(spec)
    return {
        "model": spec.name,
        "trainable": {
            name: {
                "parameters": count,
                "percent": round(100 * count / spec.total_parameters, 4),
                "mergeable": CARDS[name].mergeable,
            }
            for name, count in table.items()
        },
    }


def nf4_payload() -> dict[str, object]:
    rng = random.Random(35)
    weights = [rng.gauss(0.0, 0.02) for _ in range(64 * 256)]
    nf4 = quantise(weights, nf4_levels())
    int4 = quantise(weights, int4_levels())
    _, worst_scale_error = double_quantise(nf4.scales)
    return {
        "levels": [round(v, 4) for v in nf4_levels()],
        "mse_nf4": mean_squared_error(weights, nf4.dequantise()),
        "mse_int4": mean_squared_error(weights, int4.dequantise()),
        "bits_per_parameter": {
            "single_quant": storage_bits_per_parameter(double=False),
            "double_quant": round(storage_bits_per_parameter(), 4),
        },
        "worst_relative_scale_error_after_double_quant": round(worst_scale_error, 5),
    }


def preference_payload() -> dict[str, object]:
    start = Pair(-12.0, -12.0, -12.0, -12.0, 20, 20)
    learned = Pair(-8.0, -20.0, -12.0, -12.0, 20, 20)
    total, nll, ratio = orpo_loss(learned)
    return {
        "dpo_at_start": round(dpo_loss(start), 4),
        "dpo_after_learning": round(dpo_loss(learned), 4),
        "ipo_after_learning": round(ipo_loss(learned), 4),
        "simpo_after_learning": round(simpo_loss(learned), 4),
        "orpo_after_learning": {
            "total": round(total, 4),
            "nll": round(nll, 4),
            "odds_ratio": round(ratio, 4),
        },
        "kto_desirable": round(kto_loss(-8.0, -12.0, True, 0.0), 4),
        "kto_undesirable": round(kto_loss(-20.0, -12.0, False, 0.0), 4),
    }


def _checkpoint_row(point: Checkpoint) -> dict[str, float]:
    return {key: round(value, 3) for key, value in vars(point).items()}


def rlhf_payload() -> dict[str, object]:
    result = run_experiment()
    note = reply_notes()[0]
    good = Reply(names_turbine=True, severity="right", next_step=True, extras=1)
    padded = Reply(True, "wrong", True, len(EXTRA_SENTENCES))
    return {
        "note": note.text,
        "example_replies": {
            name: {
                "text": render(reply, note),
                "reward": round(result.first.score(render(reply, note)), 2),
            }
            for name, reply in (("good", good), ("padded_and_wrong", padded))
        },
        "reward_model_weights": {
            name: dict(zip(FEATURES, (round(w, 2) for w in model.weights), strict=True))
            for name, model in (("first", result.first), ("second", result.second))
        },
        "reward_model_accuracy": {
            name: {kind: round(value, 3) for kind, value in row.items()}
            for name, row in result.accuracy.items()
        },
        "ppo_without_kl": [
            _checkpoint_row(point)
            for point in result.hacked
            if point.step in {0, 5, 10, 20, 50, 200}
        ],
        "kl_sweep": {
            str(beta): _checkpoint_row(point) for beta, point in result.sweep.items()
        },
        "repairs": {
            name: _checkpoint_row(point) for name, point in result.fixes.items()
        },
    }


def config_payload(path: Path = DEFAULT_PATH) -> dict[str, object]:
    config = load_config(path)
    datasets = build_datasets()
    rows = [(messages(n.text), n.answer) for n in datasets.notes]
    longest = longest_example(rows)
    config.check_fits(longest)
    sample = encode(
        messages(datasets.notes[0].text),
        datasets.notes[0].answer,
        config.training.max_length,
    )
    return {
        "model": config.model.name,
        "lora_scale": config.lora_scale,
        "effective_batch": config.effective_batch,
        "longest_example_tokens": longest,
        "max_length": config.training.max_length,
        "loss_tokens_example_0": len(sample.loss_tokens),
        "total_tokens_example_0": len(sample.tokens),
    }


def _reports(outputs: dict[str, dict[str, str]]) -> dict[str, Report]:
    test = build_datasets().split("test")
    return {
        name: score(name, test, out, GENERAL_PROBES) for name, out in outputs.items()
    }


def gate_payload(
    outputs: dict[str, dict[str, str]], candidates: list[str]
) -> dict[str, object]:
    reports = _reports(outputs)
    merged = outputs.get("qlora-merged")
    decisions: dict[str, object] = {}
    for name in candidates:
        agree = (
            agreement(outputs[name], merged)
            if merged is not None and name == "qlora"
            else None
        )
        result = ship_gate(reports["prompted"], reports[name], reports["base"], agree)
        decisions[name] = {
            "passed": result.passed,
            "reasons": list(result.reasons),
            "gain_over_prompted": round(result.gain, 3),
            "interval": [round(v, 3) for v in result.interval],
            "merge_agreement": None if agree is None else round(agree, 3),
        }
    return {
        "metrics": {
            name: {key: round(value, 3) for key, value in report.metrics.items()}
            for name, report in reports.items()
        },
        "decisions": decisions,
    }


def simulated_gate() -> dict[str, object]:
    test = build_datasets().split("test")
    outputs = {name: simulated_outputs(name, test) for name in PROFILES}
    payload = gate_payload(outputs, ["qlora", "qlora-overfit"])
    return {"note": "simulated predictions, not model results"} | payload


def read_predictions(path: Path) -> dict[str, str]:
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    return {str(row["id"]): str(row["output"]) for row in rows}


def real_gate(runs: Path) -> dict[str, object]:
    files = {
        "base": "base",
        "prompted": "prompted",
        "qlora": "qlora",
        "qlora-merged": "merged",
    }
    outputs = {
        name: read_predictions(runs / f"{stem}.jsonl")
        for name, stem in files.items()
        if (runs / f"{stem}.jsonl").exists()
    }
    missing = {"base", "prompted", "qlora"} - set(outputs)
    if missing:
        raise SystemExit(f"missing prediction files for: {sorted(missing)}")
    return gate_payload(outputs, ["qlora"])


def smoke() -> dict[str, object]:
    with tempfile.TemporaryDirectory() as folder:
        data = data_payload(Path(folder))
        written = sorted(p.name for p in Path(folder).iterdir())
    if data["near_duplicate_test_notes"] != 0 or len(written) != 4:
        raise SystemExit("smoke: data export is wrong")
    memory = memory_payload()["gib_batch4_seq512_checkpointed"]
    assert isinstance(memory, dict)
    if not memory["dense-8b"]["qlora"] < 16 < memory["dense-8b"]["lora"]:
        raise SystemExit("smoke: 8B QLoRA should fit 16 GB and LoRA should not")
    nf4 = nf4_payload()
    if not nf4["mse_nf4"] < nf4["mse_int4"]:  # type: ignore[operator]
        raise SystemExit("smoke: NF4 should beat uniform int4 on normal weights")
    gate = simulated_gate()["decisions"]
    assert isinstance(gate, dict)
    if not gate["qlora"]["passed"] or gate["qlora-overfit"]["passed"]:
        raise SystemExit("smoke: gate should ship qlora and block qlora-overfit")
    rlhf = run_experiment()
    if not (
        rlhf.hacked[-1].reward > rlhf.hacked[0].reward
        and rlhf.hacked[-1].win_rate < 0.5 < rlhf.fixes["new_labels"].win_rate
    ):
        raise SystemExit("smoke: PPO without a KL penalty should hack the reward")
    return {
        "data": data["files"],
        "memory": memory,
        "nf4_mse": [nf4["mse_nf4"], nf4["mse_int4"]],
        "preference": preference_payload(),
        "rlhf_win_rates": {
            name: round(point.win_rate, 3) for name, point in rlhf.fixes.items()
        },
        "config": config_payload(),
        "gate": gate,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "command",
        choices=(
            "data",
            "memory",
            "methods",
            "nf4",
            "preference",
            "rlhf",
            "config",
            "gate",
            "score",
            "smoke",
        ),
        nargs="?",
        default="smoke",
    )
    parser.add_argument("--out", type=Path, default=Path("data/week35"))
    parser.add_argument("--runs", type=Path, default=Path("runs/w35"))
    parser.add_argument("--config", type=Path, default=DEFAULT_PATH)
    args = parser.parse_args(argv)
    status = 0
    payload: object
    if args.command == "data":
        payload = data_payload(args.out)
    elif args.command == "memory":
        payload = memory_payload()
    elif args.command == "methods":
        payload = methods_payload()
    elif args.command == "nf4":
        payload = nf4_payload()
    elif args.command == "preference":
        payload = preference_payload()
    elif args.command == "rlhf":
        payload = rlhf_payload()
    elif args.command == "config":
        payload = config_payload(args.config)
    elif args.command == "gate":
        payload = simulated_gate()
    elif args.command == "score":
        payload = real_gate(args.runs)
        decisions = payload["decisions"]
        assert isinstance(decisions, dict)
        status = 0 if decisions["qlora"]["passed"] else 1
    else:
        payload = smoke()
    sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
