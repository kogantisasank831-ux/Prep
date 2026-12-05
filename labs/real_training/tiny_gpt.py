"""Week 25 stretch: train a genuinely tiny decoder-only transformer on CPU or GPU.

This is a real causal language model (embeddings, masked self-attention, MLP,
next-token cross-entropy) trained with AdamW, warm-up plus cosine decay,
gradient accumulation, gradient clipping, optional bf16 autocast and fully
resumable checkpoints. It is small enough to train in minutes on a laptop CPU.

It uses a byte-level tokenizer (every UTF-8 byte is a token, plus padding).
Bytes need no vocabulary fitting and never produce unknown tokens, which keeps
the experiment about the training loop. Real LLMs use learned subword
tokenizers instead (see the Week 25 lesson).

Typical run:
    python labs/real_training/make_dataset.py --out data/procurement
    python labs/real_training/tiny_gpt.py --data data/procurement --out runs/tiny --steps 600

Check exact resumption (the Week 25 checkpoint exercise):
    python labs/real_training/tiny_gpt.py --data data/procurement --out runs/tiny --steps 60 --verify-resume
"""

from __future__ import annotations

import argparse
import json
import math
import random
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

PAD = 256  # bytes use ids 0-255
VOCAB = 257


@dataclass
class Config:
    context: int = 128
    layers: int = 4
    heads: int = 4
    width: int = 128
    dropout: float = 0.0
    batch: int = 16  # sequences per micro-batch
    accumulate: int = 2  # micro-batches per optimiser step
    lr: float = 3e-3
    weight_decay: float = 0.1
    warmup: int = 50  # optimiser steps
    steps: int = 600  # optimiser steps
    clip: float = 1.0
    eval_every: int = 100
    seed: int = 25


class Block(nn.Module):
    def __init__(self, cfg: Config) -> None:
        super().__init__()
        self.heads = cfg.heads
        self.ln1 = nn.LayerNorm(cfg.width)
        self.qkv = nn.Linear(cfg.width, 3 * cfg.width)
        self.proj = nn.Linear(cfg.width, cfg.width)
        self.ln2 = nn.LayerNorm(cfg.width)
        self.mlp = nn.Sequential(
            nn.Linear(cfg.width, 4 * cfg.width),
            nn.GELU(),
            nn.Linear(4 * cfg.width, cfg.width),
        )
        self.drop = nn.Dropout(cfg.dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        b, t, c = x.shape
        q, k, v = self.qkv(self.ln1(x)).split(c, dim=2)
        q, k, v = (
            z.view(b, t, self.heads, c // self.heads).transpose(1, 2) for z in (q, k, v)
        )
        # is_causal=True applies the mask that stops position t seeing t+1, t+2, ...
        y = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        x = x + self.drop(self.proj(y.transpose(1, 2).reshape(b, t, c)))
        return x + self.drop(self.mlp(self.ln2(x)))


class TinyGPT(nn.Module):
    def __init__(self, cfg: Config) -> None:
        super().__init__()
        self.tok = nn.Embedding(VOCAB, cfg.width)
        self.pos = nn.Embedding(cfg.context, cfg.width)
        self.blocks = nn.ModuleList(Block(cfg) for _ in range(cfg.layers))
        self.ln = nn.LayerNorm(cfg.width)
        self.head = nn.Linear(cfg.width, VOCAB, bias=False)
        self.head.weight = self.tok.weight  # weight tying, as in many LLMs

    def forward(self, ids: torch.Tensor) -> torch.Tensor:
        pos = torch.arange(ids.shape[1], device=ids.device)
        x = self.tok(ids) + self.pos(pos)
        for block in self.blocks:
            x = block(x)
        return self.head(self.ln(x))


def encode(text: str) -> list[int]:
    return list(text.encode("utf-8"))


def decode(ids: list[int]) -> str:
    return bytes(i for i in ids if i < 256).decode("utf-8", errors="replace")


def load_lines(path: Path) -> list[list[int]]:
    return [
        encode(line.rstrip("\n") + "\n")
        for line in path.read_text("utf-8").splitlines()
    ]


def make_batch(
    docs: list[list[int]], cfg: Config, gen: torch.Generator
) -> tuple[torch.Tensor, torch.Tensor]:
    """Sample documents, then shift by one: labels[t] is the token after inputs[t]."""
    picks = torch.randint(len(docs), (cfg.batch,), generator=gen).tolist()
    inputs = torch.full((cfg.batch, cfg.context), PAD)
    labels = torch.full((cfg.batch, cfg.context), -100)  # -100 = ignored by the loss
    for row, idx in enumerate(picks):
        seq = docs[idx][: cfg.context + 1]
        inputs[row, : len(seq) - 1] = torch.tensor(seq[:-1])
        labels[row, : len(seq) - 1] = torch.tensor(seq[1:])
    return inputs, labels


def lr_at(step: int, cfg: Config) -> float:
    """Linear warm-up, then cosine decay to 10% of the peak. Indexed by optimiser step."""
    if step < cfg.warmup:
        return cfg.lr * (step + 1) / cfg.warmup
    progress = (step - cfg.warmup) / max(1, cfg.steps - cfg.warmup)
    return cfg.lr * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * progress)))


@torch.no_grad()
def evaluate(model: TinyGPT, docs: list[list[int]], cfg: Config, device: str) -> float:
    model.eval()
    gen = torch.Generator().manual_seed(999)  # same validation batches every time
    total, count = 0.0, 0
    for _ in range(8):
        x, y = make_batch(docs, cfg, gen)
        logits = model(x.to(device))
        loss = F.cross_entropy(
            logits.view(-1, VOCAB),
            y.to(device).view(-1),
            ignore_index=-100,
            reduction="sum",
        )
        total += loss.item()
        count += int((y != -100).sum())
    model.train()
    return total / count


def save_checkpoint(path: Path, step: int, model, opt, gen, cfg: Config) -> None:
    torch.save(
        {
            "step": step,
            "config": asdict(cfg),
            "model": model.state_dict(),
            "optimizer": opt.state_dict(),  # AdamW moments: needed for exact resumption
            "data_generator": gen.get_state(),
            "torch_rng": torch.get_rng_state(),
            "python_rng": random.getstate(),
        },
        path,
    )


def train(
    args: argparse.Namespace,
    cfg: Config,
    stop_at: int | None = None,
    resume: Path | None = None,
) -> list[float]:
    device = "cuda" if torch.cuda.is_available() and not args.cpu else "cpu"
    random.seed(cfg.seed)
    torch.manual_seed(cfg.seed)
    train_docs = load_lines(args.data / "corpus_train.txt")
    val_docs = load_lines(args.data / "corpus_validation.txt")
    unseen_docs = load_lines(args.data / "corpus_unseen_style.txt")
    model = TinyGPT(cfg).to(device)
    decay = [p for n, p in model.named_parameters() if p.dim() >= 2]
    no_decay = [p for n, p in model.named_parameters() if p.dim() < 2]
    opt = torch.optim.AdamW(
        [
            {"params": decay, "weight_decay": cfg.weight_decay},
            {"params": no_decay, "weight_decay": 0.0},
        ],
        lr=cfg.lr,
        betas=(0.9, 0.95),
    )
    gen = torch.Generator().manual_seed(cfg.seed)
    start = 0
    if resume is not None:
        state = torch.load(resume, weights_only=False)
        model.load_state_dict(state["model"])
        opt.load_state_dict(state["optimizer"])
        gen.set_state(state["data_generator"])
        torch.set_rng_state(state["torch_rng"])
        random.setstate(state["python_rng"])
        start = state["step"]

    params = sum(p.numel() for p in model.parameters())
    tokens_per_step = cfg.batch * cfg.context * cfg.accumulate
    if resume is None:
        print(
            f"device={device} parameters={params:,} tokens/optimiser-step<={tokens_per_step:,}"
        )
    use_bf16 = args.bf16 and device == "cuda" and torch.cuda.is_bf16_supported()
    losses: list[float] = []
    t0 = time.time()
    end = stop_at if stop_at is not None else cfg.steps
    for step in range(start, end):
        for group in opt.param_groups:
            group["lr"] = lr_at(step, cfg)
        opt.zero_grad(set_to_none=True)
        step_loss = 0.0
        for _ in range(cfg.accumulate):
            x, y = make_batch(train_docs, cfg, gen)
            with torch.autocast(
                device_type=device, dtype=torch.bfloat16, enabled=use_bf16
            ):
                logits = model(x.to(device))
                loss = F.cross_entropy(
                    logits.view(-1, VOCAB), y.to(device).view(-1), ignore_index=-100
                )
            # Divide so the accumulated gradient is an average, not a sum.
            (loss / cfg.accumulate).backward()
            step_loss += loss.item() / cfg.accumulate
        grad_norm = torch.nn.utils.clip_grad_norm_(model.parameters(), cfg.clip)
        if not math.isfinite(step_loss):
            raise RuntimeError(f"non-finite loss at step {step}")
        opt.step()
        losses.append(step_loss)
        if (step + 1) % cfg.eval_every == 0 or step + 1 == end:
            val = evaluate(model, val_docs, cfg, device)
            unseen = evaluate(model, unseen_docs, cfg, device)
            print(
                f"step {step + 1:>5} lr {lr_at(step, cfg):.2e} train {step_loss:.3f} "
                f"val {val:.3f} (ppl {math.exp(val):.2f}) unseen_style {unseen:.3f} "
                f"grad_norm {float(grad_norm):.2f} elapsed {time.time() - t0:.0f}s"
            )
    args.out.mkdir(parents=True, exist_ok=True)
    save_checkpoint(args.out / f"step_{end}.pt", end, model, opt, gen, cfg)
    if stop_at is None:
        sample(model, device)
    return losses


@torch.no_grad()
def sample(
    model: TinyGPT, device: str, prompt: str = "Supplier: ", n: int = 120
) -> None:
    model.eval()
    ids = encode(prompt)
    for _ in range(n):
        logits = model(torch.tensor([ids[-128:]], device=device))[0, -1, :256]
        ids.append(int(torch.argmax(logits)))
        if ids[-1] == ord("\n"):
            break
    print("greedy sample:", decode(ids).strip())


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--data", type=Path, default=Path("data/procurement"))
    parser.add_argument("--out", type=Path, default=Path("runs/tiny_gpt"))
    parser.add_argument("--steps", type=int, default=600)
    parser.add_argument("--accumulate", type=int, default=2)
    parser.add_argument(
        "--bf16", action="store_true", help="bf16 autocast on supported GPUs"
    )
    parser.add_argument("--cpu", action="store_true")
    parser.add_argument("--verify-resume", action="store_true")
    args = parser.parse_args()
    cfg = Config(
        steps=args.steps,
        accumulate=args.accumulate,
        warmup=min(50, max(1, args.steps // 10)),
        eval_every=max(1, min(100, args.steps // 6)),
    )
    (args.out).mkdir(parents=True, exist_ok=True)
    (args.out / "config.json").write_text(json.dumps(asdict(cfg), indent=2))

    if not args.verify_resume:
        train(args, cfg)
        return
    # Run A: uninterrupted. Run B: stop halfway, save, restore, continue.
    half = cfg.steps // 2
    full = train(args, cfg)
    train(args, cfg, stop_at=half)
    resumed = train(args, cfg, resume=args.out / f"step_{half}.pt")
    diff = max(abs(a - b) for a, b in zip(full[half:], resumed))
    print(f"max loss difference after resume: {diff:.2e}")
    print(
        "RESUME OK"
        if diff < 1e-4
        else "RESUME MISMATCH: check what the checkpoint omits"
    )


if __name__ == "__main__":
    main()
