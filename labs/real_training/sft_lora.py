"""Weeks 27-28: supervised fine-tuning of a small open-weight model with LoRA or QLoRA.

Trains the procurement-clause extractor produced by make_dataset.py with
Hugging Face TRL's SFTTrainer and PEFT. The data is in conversational
prompt-completion format, so loss is computed on the assistant completion only
(the prompt-masking contract from Week 28).

Default model: Qwen/Qwen3-0.6B (Apache-2.0). Any small chat model with a chat
template works; check its licence on the model card before training.

Examples (a GPU is strongly recommended; CPU works for --max-steps smoke runs):
    # LoRA, bf16 base
    python labs/real_training/sft_lora.py --data data/procurement --out runs/sft-lora

    # QLoRA: 4-bit NF4 frozen base + bf16 adapters (needs CUDA and bitsandbytes)
    python labs/real_training/sft_lora.py --data data/procurement --out runs/sft-qlora --qlora

    # Full fine-tuning for comparison (only if memory allows a fair run)
    python labs/real_training/sft_lora.py --data data/procurement --out runs/sft-full --full
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch
from datasets import load_dataset
from peft import LoraConfig
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import SFTConfig, SFTTrainer


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--model", default="Qwen/Qwen3-0.6B")
    parser.add_argument(
        "--revision", default=None, help="pin a commit hash for reproducibility"
    )
    parser.add_argument("--data", type=Path, default=Path("data/procurement"))
    parser.add_argument("--out", type=Path, default=Path("runs/sft-lora"))
    parser.add_argument("--rank", type=int, default=16)
    parser.add_argument("--alpha", type=int, default=32)
    parser.add_argument("--dropout", type=float, default=0.05)
    parser.add_argument(
        "--targets",
        default="all-linear",
        help='"all-linear" or a comma list such as q_proj,k_proj,v_proj,o_proj',
    )
    parser.add_argument("--lr", type=float, default=2e-4)
    parser.add_argument("--epochs", type=float, default=2.0)
    parser.add_argument("--max-steps", type=int, default=-1)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--accumulate", type=int, default=2)
    parser.add_argument("--max-length", type=int, default=512)
    parser.add_argument("--seed", type=int, default=27)
    parser.add_argument("--qlora", action="store_true")
    parser.add_argument(
        "--full", action="store_true", help="full fine-tuning, no adapters"
    )
    args = parser.parse_args()

    cuda = torch.cuda.is_available()
    bf16 = cuda and torch.cuda.is_bf16_supported()
    tokenizer = AutoTokenizer.from_pretrained(args.model, revision=args.revision)

    model_kwargs: dict[str, object] = {
        "revision": args.revision,
        "dtype": torch.bfloat16 if bf16 else torch.float32,
    }
    if args.qlora:
        if not cuda:
            raise SystemExit("QLoRA needs a CUDA GPU with bitsandbytes installed.")
        from transformers import BitsAndBytesConfig

        model_kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",  # 4-bit NormalFloat, from the QLoRA paper
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.bfloat16,
        )
    model = AutoModelForCausalLM.from_pretrained(args.model, **model_kwargs)

    peft_config = None
    if not args.full:
        targets: str | list[str] = (
            args.targets if args.targets == "all-linear" else args.targets.split(",")
        )
        peft_config = LoraConfig(
            r=args.rank,
            lora_alpha=args.alpha,
            lora_dropout=args.dropout,
            target_modules=targets,
            task_type="CAUSAL_LM",
        )

    files = {
        "train": str(args.data / "sft_train.jsonl"),
        "validation": str(args.data / "sft_validation.jsonl"),
    }
    data = load_dataset("json", data_files=files)

    config = SFTConfig(
        output_dir=str(args.out),
        num_train_epochs=args.epochs,
        max_steps=args.max_steps,
        per_device_train_batch_size=args.batch,
        per_device_eval_batch_size=args.batch,
        gradient_accumulation_steps=args.accumulate,
        learning_rate=args.lr if not args.full else args.lr / 10,
        lr_scheduler_type="cosine",
        warmup_steps=0.05,  # a value below 1 is a fraction of total steps
        max_grad_norm=1.0,
        max_length=args.max_length,
        completion_only_loss=True,  # mask system and user tokens out of the loss
        packing=False,
        bf16=bf16,
        gradient_checkpointing=cuda,
        logging_steps=10,
        eval_strategy="steps",
        eval_steps=50,
        save_strategy="steps",
        save_steps=50,
        save_total_limit=2,
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        seed=args.seed,
        report_to="none",
    )
    trainer = SFTTrainer(
        model=model,
        args=config,
        train_dataset=data["train"],
        eval_dataset=data["validation"],
        processing_class=tokenizer,
        peft_config=peft_config,
    )
    trainable = sum(p.numel() for p in trainer.model.parameters() if p.requires_grad)
    total = sum(p.numel() for p in trainer.model.parameters())
    print(
        f"trainable parameters: {trainable:,} of {total:,} ({100 * trainable / total:.3f}%)"
    )

    # Week 28 habit: inspect one tokenised example and its loss mask before training.
    # Labels of -100 are ignored by the loss; everything else is a training target.
    batch = trainer.data_collator([trainer.train_dataset[0]])
    ids, labels = batch["input_ids"][0], batch["labels"][0]
    print(f"example 0: {len(ids)} tokens, {int((labels != -100).sum())} carry loss")
    print("loss-bearing text:", repr(tokenizer.decode(ids[labels != -100])))

    result = trainer.train()
    trainer.save_model(str(args.out / "final"))
    tokenizer.save_pretrained(str(args.out / "final"))
    if cuda:
        peak = torch.cuda.max_memory_allocated() / 2**30
    else:
        peak = None
    run = {
        "model": args.model,
        "revision": args.revision,
        "method": "full" if args.full else ("qlora" if args.qlora else "lora"),
        "rank": None if args.full else args.rank,
        "alpha": None if args.full else args.alpha,
        "targets": None if args.full else args.targets,
        "trainable_parameters": trainable,
        "total_parameters": total,
        "train_loss": result.training_loss,
        "global_steps": result.global_step,
        "peak_gpu_gib": peak,
        "log_history": trainer.state.log_history,
    }
    (args.out / "run.json").write_text(json.dumps(run, indent=2, default=str))
    print(
        json.dumps(
            {k: v for k, v in run.items() if k != "log_history"}, indent=2, default=str
        )
    )


if __name__ == "__main__":
    main()
