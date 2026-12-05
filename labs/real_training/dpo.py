"""Week 28 stretch: preference tuning with Direct Preference Optimization (DPO).

DPO starts from a supervised (SFT) model and learns from pairs: for the same
prompt, a "chosen" answer and a "rejected" answer. It raises the probability of
chosen answers relative to a frozen reference copy of the starting model, with
beta controlling how far the policy may move away from that reference.

make_dataset.py writes prefs_train.jsonl, where each rejected answer has one
realistic flaw: prose instead of JSON, swapped numbers, a wrong boolean, or
chatty text around the JSON.

Run after sft_lora.py, on top of the SFT adapter (LoRA on LoRA is avoided by
merging first):
    python labs/real_training/merge_adapter.py --adapter runs/sft-lora/final --out runs/sft-merged
    python labs/real_training/dpo.py --model runs/sft-merged --data data/procurement --out runs/dpo
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch
from datasets import load_dataset
from peft import LoraConfig
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import DPOConfig, DPOTrainer


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--model", required=True, help="the merged SFT model directory")
    parser.add_argument("--data", type=Path, default=Path("data/procurement"))
    parser.add_argument("--out", type=Path, default=Path("runs/dpo"))
    parser.add_argument("--beta", type=float, default=0.1)
    parser.add_argument("--lr", type=float, default=5e-6)
    parser.add_argument("--max-steps", type=int, default=-1)
    parser.add_argument("--epochs", type=float, default=1.0)
    parser.add_argument("--batch", type=int, default=4)
    parser.add_argument("--accumulate", type=int, default=4)
    parser.add_argument("--seed", type=int, default=28)
    args = parser.parse_args()

    cuda = torch.cuda.is_available()
    bf16 = cuda and torch.cuda.is_bf16_supported()
    tokenizer = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForCausalLM.from_pretrained(
        args.model, dtype=torch.bfloat16 if bf16 else torch.float32
    )
    data = load_dataset("json", data_files=str(args.data / "prefs_train.jsonl"))[
        "train"
    ]
    split = data.train_test_split(test_size=0.1, seed=args.seed)

    config = DPOConfig(
        output_dir=str(args.out),
        beta=args.beta,
        learning_rate=args.lr,  # DPO usually needs a much smaller rate than SFT
        num_train_epochs=args.epochs,
        max_steps=args.max_steps,
        per_device_train_batch_size=args.batch,
        per_device_eval_batch_size=args.batch,
        gradient_accumulation_steps=args.accumulate,
        lr_scheduler_type="cosine",
        warmup_steps=0.1,  # a value below 1 is a fraction of total steps
        max_length=512,
        bf16=bf16,
        logging_steps=10,
        eval_strategy="steps",
        eval_steps=50,
        save_strategy="no",
        seed=args.seed,
        report_to="none",
    )
    # With a PEFT config and no explicit ref_model, the trainer uses the model with
    # adapters disabled as the frozen reference, so no second copy is loaded.
    trainer = DPOTrainer(
        model=model,
        args=config,
        train_dataset=split["train"],
        eval_dataset=split["test"],
        processing_class=tokenizer,
        peft_config=LoraConfig(
            r=16, lora_alpha=32, target_modules="all-linear", task_type="CAUSAL_LM"
        ),
    )
    trainer.train()
    metrics = trainer.evaluate()
    trainer.save_model(str(args.out / "final"))
    tokenizer.save_pretrained(str(args.out / "final"))
    (args.out / "metrics.json").write_text(json.dumps(metrics, indent=2))
    # rewards/accuracies: share of held-out pairs where chosen beats rejected.
    # rewards/margins: average gap. Both say nothing about unseen task accuracy;
    # run evaluate_extraction.py for that.
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
