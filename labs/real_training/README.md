# Real training stretch (Weeks 25–30)

The weekly labs in `labs/week_25` to `labs/week_30` are deterministic teaching
models that run in CI without a GPU. This folder is the optional next step: real
PyTorch, Transformers, PEFT and TRL code that trains, aligns, evaluates and
packages an actual small language model on one running task.

**Running task:** read one synthetic procurement-contract clause and return a
JSON object with `supplier`, `payment_days`, `notice_days` and `auto_renews`.
All suppliers and terms are invented.

| Week | Script | What it does |
| --- | --- | --- |
| 25 | `tiny_gpt.py` | Trains an ~0.84M-parameter decoder-only transformer from scratch; checks exact checkpoint resumption |
| 26 | `make_dataset.py` | Builds train/validation/test splits by phrasing family, SFT and preference files, and a manifest |
| 27 | `sft_lora.py` | LoRA, QLoRA (`--qlora`) or full (`--full`) fine-tuning of a small open-weight model |
| 28 | `sft_lora.py`, `dpo.py` | Completion-only SFT loss; then Direct Preference Optimization on chosen/rejected pairs |
| 29 | `evaluate_extraction.py` | Scores base, prompted, fine-tuned or served candidates; paired bootstrap comparison |
| 30 | `merge_adapter.py` | Merges an adapter for serving and writes a checksum manifest |

## Set up

Use a separate virtual environment. CI does not install these packages.

```shell
python -m venv .venv-train
. .venv-train/bin/activate
pip install -r labs/real_training/requirements.txt
python labs/real_training/make_dataset.py --out data/procurement
```

## Run order

```shell
# Week 25: CPU is fine (about 35 s for 300 steps on a laptop-class CPU)
python labs/real_training/tiny_gpt.py --data data/procurement --out runs/tiny --steps 300
python labs/real_training/tiny_gpt.py --data data/procurement --out runs/tiny-resume --steps 60 --verify-resume

# Week 29 baselines first, so the fine-tune has something to beat
python labs/real_training/evaluate_extraction.py --model Qwen/Qwen3-0.6B --prompt minimal --out runs/eval/base.jsonl
python labs/real_training/evaluate_extraction.py --model Qwen/Qwen3-0.6B --prompt fewshot --out runs/eval/prompted.jsonl

# Weeks 27-28: a GPU is strongly recommended
python labs/real_training/sft_lora.py --model Qwen/Qwen3-0.6B --data data/procurement --out runs/sft-lora
python labs/real_training/evaluate_extraction.py --model runs/sft-lora/final --prompt trained --out runs/eval/sft.jsonl
python labs/real_training/evaluate_extraction.py --compare runs/eval/prompted.jsonl runs/eval/sft.jsonl

# Week 28 stretch: preference tuning on top of the merged SFT model
python labs/real_training/merge_adapter.py --adapter runs/sft-lora/final --out runs/sft-merged
python labs/real_training/dpo.py --model runs/sft-merged --data data/procurement --out runs/dpo

# Week 30: serve the merged model with vLLM (separate environment) and evaluate through the API
vllm serve runs/sft-merged --served-model-name sft --max-model-len 1024
python labs/real_training/evaluate_extraction.py --endpoint http://localhost:8000/v1 --served-name sft --prompt trained --out runs/eval/served.jsonl
```

## Model choice

The default is `Qwen/Qwen3-0.6B` because it is small, Apache-2.0 licensed and
has a chat template with a thinking/non-thinking switch, which Week 29 uses to
compare reasoning and fast modes. Any small instruction model with a chat
template works, for example a Gemma or Llama small model; read its licence and
pin `--revision` to a commit hash before training.

## What has and has not been verified

Verified on 2026-12-04 with the pinned versions on CPU: dataset generation is
deterministic; `tiny_gpt.py` trains and resumes exactly; `sft_lora.py` (LoRA),
`merge_adapter.py`, `dpo.py` and `evaluate_extraction.py` run end to end against a
tiny randomly initialised local model. Not verified here: the `--qlora` path
(needs a CUDA GPU and bitsandbytes), downloads of the default model, and vLLM
serving. Treat those as instructions to test on your own hardware, and record
what you observe in the Week 30 report.
