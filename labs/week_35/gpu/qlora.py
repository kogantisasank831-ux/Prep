"""Week 35 QLoRA lab: train, predict and merge on a real small model.

Run from the repository root after exporting the data:

    python -m labs.week_35.demo data --out data/week35

    # Baselines first, so the fine-tune has something to beat
    python -m labs.week_35.gpu.qlora predict --prompt minimal  --out runs/w35/base.jsonl
    python -m labs.week_35.gpu.qlora predict --prompt policy   --out runs/w35/prompted.jsonl

    # QLoRA: 4-bit NF4 frozen base, 16-bit LoRA adapters (CUDA GPU)
    python -m labs.week_35.gpu.qlora train --out runs/w35/qlora
    python -m labs.week_35.gpu.qlora predict --adapter runs/w35/qlora/final --out runs/w35/qlora.jsonl

    # Merge into a 16-bit base for serving, then evaluate what you will serve
    python -m labs.week_35.gpu.qlora merge --adapter runs/w35/qlora/final --out runs/w35/merged
    python -m labs.week_35.gpu.qlora predict --model runs/w35/merged --no-4bit --out runs/w35/merged.jsonl

    python -m labs.week_35.demo score --runs runs/w35

Every training setting comes from ``labs/week_35/qlora.toml`` and is validated
by ``labs.week_35.config`` before the model is loaded. ``--no-4bit`` loads the
base in 16/32-bit instead (plain LoRA). Both paths run on CPU with a tiny
model and ``--max-steps`` to check the script before paying for a GPU.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import torch
from datasets import load_dataset
from peft import LoraConfig, PeftModel, prepare_model_for_kbit_training
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from trl import SFTConfig, SFTTrainer

from labs.week_35.config import DEFAULT_PATH, RunConfig, load_config
from labs.week_35.data import (
    GENERAL_PROBES,
    build_datasets,
    messages,
    prompted_messages,
)

NO_THINKING = {"enable_thinking": False}  # Qwen3 templates; ignored by others


def compute_dtype(config: RunConfig) -> torch.dtype:
    return getattr(torch, config.quantisation.compute_dtype)


def load_base(
    config: RunConfig, model_name: str, four_bit: bool
) -> AutoModelForCausalLM:
    cuda = torch.cuda.is_available()
    kwargs: dict[str, object] = {}
    if config.model.revision:
        kwargs["revision"] = config.model.revision
    if four_bit:
        if not cuda:
            # bitsandbytes 0.51 has CPU 4-bit kernels: correct but far too slow for a real run.
            print(
                "warning: no CUDA GPU; 4-bit on CPU is only for --max-steps smoke runs"
            )
        bnb = dict(config.library_kwargs()["bnb"])
        bnb["bnb_4bit_compute_dtype"] = compute_dtype(config)
        kwargs["quantization_config"] = BitsAndBytesConfig(**bnb)
        kwargs["device_map"] = {"": 0 if cuda else "cpu"}
    else:
        kwargs["dtype"] = compute_dtype(config) if cuda else torch.float32
        if cuda:
            kwargs["device_map"] = {"": 0}  # otherwise the 16-bit model stays on CPU
    return AutoModelForCausalLM.from_pretrained(model_name, **kwargs)


def train(args: argparse.Namespace) -> None:
    config = load_config(args.config)
    model_name = args.model or config.model.name
    four_bit = not args.no_4bit
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = load_base(config, model_name, four_bit)
    if four_bit:
        # Casts norms to fp32, enables input gradients and checkpointing for k-bit training.
        model = prepare_model_for_kbit_training(
            model, use_gradient_checkpointing=config.training.gradient_checkpointing
        )

    data = load_dataset(
        "json",
        data_files={
            "train": str(args.data / "sft_train.jsonl"),
            "validation": str(args.data / "sft_validation.jsonl"),
        },
    ).map(lambda _: {"chat_template_kwargs": NO_THINKING})

    sft = dict(config.library_kwargs()["sft"])
    cuda = torch.cuda.is_available()
    if not cuda:
        sft.update(
            bf16=False, fp16=False, gradient_checkpointing=False, optim="adamw_torch"
        )
    trainer = SFTTrainer(
        model=model,
        args=SFTConfig(
            output_dir=str(args.out),
            max_steps=args.max_steps,
            per_device_eval_batch_size=config.training.batch_size,
            logging_steps=10,
            eval_strategy="steps",
            eval_steps=25,
            save_strategy="steps",
            save_steps=25,
            save_total_limit=2,
            load_best_model_at_end=True,
            metric_for_best_model="eval_loss",
            report_to="none",
            **sft,
        ),
        train_dataset=data["train"],
        eval_dataset=data["validation"],
        processing_class=tokenizer,
        peft_config=LoraConfig(**config.library_kwargs()["lora"]),
    )
    trainable = sum(p.numel() for p in trainer.model.parameters() if p.requires_grad)
    stored = sum(p.numel() for p in trainer.model.parameters())
    print(f"trainable parameters: {trainable:,} of {stored:,} stored tensors' elements")
    if four_bit:
        print(
            "note: 4-bit weights are packed two per byte, so the stored count is about half the real size"
        )

    batch = trainer.data_collator([trainer.train_dataset[0]])
    ids, labels = batch["input_ids"][0], batch["labels"][0]
    print(f"example 0: {len(ids)} tokens, {int((labels != -100).sum())} carry loss")
    print("loss-bearing text:", repr(tokenizer.decode(ids[labels != -100])))

    if cuda:
        torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    result = trainer.train()
    trainer.save_model(str(args.out / "final"))
    tokenizer.save_pretrained(str(args.out / "final"))
    run = {
        "model": model_name,
        "revision": config.model.revision or None,
        "method": "qlora" if four_bit else "lora",
        "config": config.model_dump(mode="json"),
        "lora_scale": config.lora_scale,
        "effective_batch": config.effective_batch,
        "trainable_parameters": trainable,
        "train_loss": result.training_loss,
        "global_steps": result.global_step,
        "seconds": round(time.perf_counter() - started, 1),
        "peak_gpu_gib": torch.cuda.max_memory_allocated() / 2**30 if cuda else None,
        "gpu": torch.cuda.get_device_name(0) if cuda else None,
        "log_history": trainer.state.log_history,
    }
    (args.out / "run.json").write_text(json.dumps(run, indent=2, default=str))
    print(
        json.dumps(
            {k: v for k, v in run.items() if k not in {"log_history", "config"}},
            indent=2,
            default=str,
        )
    )


def predict(args: argparse.Namespace) -> None:
    config = load_config(args.config)
    model_name = args.model or config.model.name
    tokenizer = AutoTokenizer.from_pretrained(args.adapter or model_name)
    model = load_base(config, model_name, four_bit=not args.no_4bit)
    if args.adapter:
        model = PeftModel.from_pretrained(model, str(args.adapter))
    model.eval()
    datasets = build_datasets()
    examples = datasets.split("train")[:3]
    rows: list[tuple[str, list[dict[str, str]]]] = []
    for note in datasets.split("test")[: args.limit or None]:
        turns = (
            prompted_messages(note.text, examples)
            if args.prompt == "policy"
            else messages(note.text)
        )
        rows.append((note.note_id, turns))
    for question, _ in GENERAL_PROBES:
        rows.append((f"probe:{question}", [{"role": "user", "content": question}]))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    device = next(model.parameters()).device
    with args.out.open("w") as handle:
        for row_id, turns in rows:
            text = tokenizer.apply_chat_template(
                turns, tokenize=False, add_generation_prompt=True, **NO_THINKING
            )
            inputs = tokenizer(text, return_tensors="pt").to(device)
            with torch.no_grad():
                output = model.generate(**inputs, max_new_tokens=64, do_sample=False)
            reply = tokenizer.decode(
                output[0, inputs["input_ids"].shape[1] :], skip_special_tokens=True
            )
            handle.write(json.dumps({"id": row_id, "output": reply.strip()}) + "\n")
    print(f"wrote {len(rows)} predictions to {args.out}")


def merge(args: argparse.Namespace) -> None:
    """Fold the adapter into a 16-bit copy of the base (never into the 4-bit one)."""
    config = load_config(args.config)
    model_name = args.model or config.model.name
    base = AutoModelForCausalLM.from_pretrained(model_name, dtype=compute_dtype(config))
    merged = PeftModel.from_pretrained(base, str(args.adapter)).merge_and_unload()
    merged.save_pretrained(str(args.out))
    AutoTokenizer.from_pretrained(str(args.adapter)).save_pretrained(str(args.out))
    print(f"merged model written to {args.out}; evaluate it before serving")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("command", choices=("train", "predict", "merge"))
    parser.add_argument("--config", type=Path, default=DEFAULT_PATH)
    parser.add_argument("--model", default=None, help="override [model].name")
    parser.add_argument("--data", type=Path, default=Path("data/week35"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--adapter", type=Path, default=None)
    parser.add_argument("--prompt", choices=("minimal", "policy"), default="minimal")
    parser.add_argument("--no-4bit", action="store_true")
    parser.add_argument("--max-steps", type=int, default=-1)
    parser.add_argument(
        "--limit", type=int, default=0, help="predict on the first N test notes only"
    )
    args = parser.parse_args()
    {"train": train, "predict": predict, "merge": merge}[args.command](args)


if __name__ == "__main__":
    main()
