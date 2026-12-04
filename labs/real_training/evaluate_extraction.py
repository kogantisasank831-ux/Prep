"""Week 29: evaluate extraction candidates on the same frozen test set.

Scores a model on gold_test.jsonl (the "summary" phrasing family, never seen in
training) and writes one prediction row per example so candidates can be
compared pairwise.

Candidates:
    # 1. base model, minimal instruction
    python labs/real_training/evaluate_extraction.py --model Qwen/Qwen3-0.6B --prompt minimal --out runs/eval/base.jsonl
    # 2. prompted base: full instruction plus two worked examples
    python labs/real_training/evaluate_extraction.py --model Qwen/Qwen3-0.6B --prompt fewshot --out runs/eval/prompted.jsonl
    # 3. fine-tuned adapter
    python labs/real_training/evaluate_extraction.py --model runs/sft-lora/final --prompt trained --out runs/eval/sft.jsonl
    # 4. a served model behind an OpenAI-compatible endpoint (for example vLLM)
    python labs/real_training/evaluate_extraction.py --endpoint http://localhost:8000/v1 --served-name sft --prompt trained --out runs/eval/served.jsonl

Paired comparison with a bootstrap interval:
    python labs/real_training/evaluate_extraction.py --compare runs/eval/prompted.jsonl runs/eval/sft.jsonl
"""

from __future__ import annotations

import argparse
import json
import random
import re
import time
from collections import defaultdict
from pathlib import Path

FIELDS = ("supplier", "payment_days", "notice_days", "auto_renews")
SYSTEM = (
    "You extract contract terms. Reply with only a JSON object with keys "
    '"supplier" (string), "payment_days" (integer), "notice_days" (integer) '
    'and "auto_renews" (boolean). Do not add any other text.'
)
FEWSHOT = [
    (
        "Supplier: Cedar Logistics. Payment: net 30. Termination notice: 60 days. No auto-renewal.",
        '{"supplier": "Cedar Logistics", "payment_days": 30, "notice_days": 60, "auto_renews": false}',
    ),
    (
        "We will pay Quartz Software 45 days after we receive each invoice. To end the contract, "
        "either side must tell the other 90 days in advance. It renews by itself every year unless someone cancels.",
        '{"supplier": "Quartz Software", "payment_days": 45, "notice_days": 90, "auto_renews": true}',
    ),
]


def build_messages(clause: str, style: str) -> list[dict[str, str]]:
    if style == "minimal":
        return [
            {
                "role": "user",
                "content": f"Extract the contract terms as JSON:\n{clause}",
            }
        ]
    messages = [{"role": "system", "content": SYSTEM}]
    if style == "fewshot":
        for example, answer in FEWSHOT:
            messages += [
                {"role": "user", "content": example},
                {"role": "assistant", "content": answer},
            ]
    messages.append({"role": "user", "content": clause})
    return messages  # "trained" uses exactly the training-time format


def parse(text: str) -> dict[str, object] | None:
    """Accept only a JSON object; tolerate a <think> block from reasoning models."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def score(pred: dict[str, object] | None, gold: dict[str, object]) -> dict[str, int]:
    row = {"json_valid": int(pred is not None)}
    for field in FIELDS:
        row[field] = int(pred is not None and pred.get(field) == gold[field])
    row["all_fields"] = int(all(row[f] for f in FIELDS))
    return row


def generate_local(
    model_id: str, prompts: list[list[dict[str, str]]], batch: int, thinking: bool
) -> list[str]:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    adapter = Path(model_id, "adapter_config.json").exists()
    if adapter:
        from peft import AutoPeftModelForCausalLM

        model = AutoPeftModelForCausalLM.from_pretrained(model_id)
    else:
        model = AutoModelForCausalLM.from_pretrained(model_id)
    tokenizer = AutoTokenizer.from_pretrained(model_id, padding_side="left")
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device).eval()
    outputs: list[str] = []
    for start in range(0, len(prompts), batch):
        texts = [
            tokenizer.apply_chat_template(
                m,
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=thinking,  # Qwen3-style switch; other templates ignore it
            )
            for m in prompts[start : start + batch]
        ]
        enc = tokenizer(
            texts, return_tensors="pt", padding=True, add_special_tokens=False
        ).to(device)
        # Greedy decoding keeps fast-mode scores repeatable. Qwen3's model card
        # advises against greedy decoding in thinking mode, so sample there with
        # its recommended settings and a fixed seed; run several seeds to report
        # variance.
        sampling: dict[str, object] = (
            {"do_sample": True, "temperature": 0.6, "top_p": 0.95, "top_k": 20}
            if thinking
            else {"do_sample": False}
        )
        torch.manual_seed(29)
        with torch.no_grad():
            out = model.generate(
                **enc,
                max_new_tokens=2048 if thinking else 96,
                pad_token_id=tokenizer.pad_token_id,
                **sampling,
            )
        for row in out[:, enc["input_ids"].shape[1] :]:
            outputs.append(tokenizer.decode(row, skip_special_tokens=True))
    return outputs


def generate_endpoint(
    base_url: str, name: str, prompts: list[list[dict[str, str]]]
) -> list[str]:
    import urllib.request

    outputs = []
    for messages in prompts:
        body = json.dumps(
            {"model": name, "messages": messages, "temperature": 0, "max_tokens": 96}
        )
        request = urllib.request.Request(
            f"{base_url}/chat/completions",
            data=body.encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            outputs.append(json.load(response)["choices"][0]["message"]["content"])
    return outputs


def summarise(rows: list[dict[str, object]]) -> dict[str, object]:
    def mean(key: str, subset: list[dict[str, object]]) -> float:
        return round(sum(int(r[key]) for r in subset) / max(1, len(subset)), 4)

    summary: dict[str, object] = {"n": len(rows)}
    for key in ("json_valid", *FIELDS, "all_fields"):
        summary[key] = mean(key, rows)
    by_renewal: dict[str, list[dict[str, object]]] = defaultdict(list)
    for r in rows:
        by_renewal[f"auto_renews={r['gold']['auto_renews']}"].append(r)  # type: ignore[index]
    summary["all_fields_by_segment"] = {
        k: mean("all_fields", v) for k, v in sorted(by_renewal.items())
    }
    return summary


def compare(path_a: Path, path_b: Path, rounds: int = 2000, seed: int = 29) -> None:
    a = {r["id"]: r for r in map(json.loads, path_a.read_text().splitlines())}
    b = {r["id"]: r for r in map(json.loads, path_b.read_text().splitlines())}
    ids = sorted(set(a) & set(b))
    if len(ids) != len(a) or len(ids) != len(b):
        raise SystemExit("candidates must cover exactly the same example IDs")
    deltas = [int(b[i]["all_fields"]) - int(a[i]["all_fields"]) for i in ids]
    rng = random.Random(seed)
    boots = sorted(
        sum(rng.choice(deltas) for _ in deltas) / len(deltas) for _ in range(rounds)
    )
    low, high = boots[int(0.025 * rounds)], boots[int(0.975 * rounds) - 1]
    print(
        json.dumps(
            {
                "n": len(ids),
                "a": str(path_a),
                "b": str(path_b),
                "b_minus_a_all_fields": round(sum(deltas) / len(deltas), 4),
                "bootstrap_95": [round(low, 4), round(high, 4)],
                "b_wins": deltas.count(1),
                "a_wins": deltas.count(-1),
                "ties": deltas.count(0),
            },
            indent=2,
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--model")
    parser.add_argument("--endpoint")
    parser.add_argument("--served-name", default="model")
    parser.add_argument(
        "--prompt", choices=("minimal", "fewshot", "trained"), default="trained"
    )
    parser.add_argument(
        "--thinking", action="store_true", help="enable reasoning mode where supported"
    )
    parser.add_argument(
        "--gold", type=Path, default=Path("data/procurement/gold_test.jsonl")
    )
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--compare", nargs=2, type=Path)
    args = parser.parse_args()

    if args.compare:
        compare(*args.compare)
        return
    gold = [json.loads(line) for line in args.gold.read_text().splitlines()]
    if args.limit:
        gold = gold[: args.limit]
    prompts = [build_messages(g["clause"], args.prompt) for g in gold]
    started = time.time()
    if args.endpoint:
        texts = generate_endpoint(args.endpoint, args.served_name, prompts)
    elif args.model:
        texts = generate_local(args.model, prompts, args.batch, args.thinking)
    else:
        raise SystemExit("give --model, --endpoint or --compare")
    elapsed = time.time() - started

    rows = []
    for g, text in zip(gold, texts):
        rows.append(
            {
                "id": g["id"],
                "gold": g["answer"],
                "output": text,
                **score(parse(text), g["answer"]),
            }
        )
    summary = summarise(rows)
    summary["seconds"] = round(elapsed, 1)
    summary["candidate"] = args.model or f"{args.endpoint}:{args.served_name}"
    summary["prompt"] = args.prompt
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text("".join(json.dumps(r) + "\n" for r in rows))
        args.out.with_suffix(".summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
