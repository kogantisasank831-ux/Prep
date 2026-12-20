# Run the Week 35 QLoRA lab on a free Colab T4

This guide runs the GPU half of the Week 35 lab end to end on a free Google
Colab T4: two baselines, a QLoRA fine-tune of `Qwen/Qwen3-1.7B`, an
evaluation of the adapter and of the merged model, and the ship gate. You need
a Google account and nothing installed locally.

[Open the notebook in Colab](https://colab.research.google.com/github/kogantisasank831-ux/Prep/blob/main/labs/week_35/colab_qlora.ipynb)
(`labs/week_35/colab_qlora.ipynb`). The notebook is the same steps as below;
use this page when something goes wrong or you want to know why a step is
there.

## Before you start

- **Pick a GPU runtime.** Runtime → Change runtime type → T4 GPU → Save. The
  free tier does not always have a GPU free; if Colab refuses, try later or
  use Kaggle (below).
- **Budget about an hour.** Most of it is generating predictions one note at a
  time, not training.
- **Colab is temporary.** Files under `/content` vanish when the runtime
  disconnects (about 90 minutes idle, or when you close the tab for long). To
  keep results, mount Google Drive and point `RUNS` there (cell 3), or
  download the zip at the end.
- **No Hugging Face token is needed.** Qwen3-1.7B is not gated. Colab may
  print a warning that `HF_TOKEN` is not set; it is harmless.

## Steps

### 1. Check the GPU

```shell
!nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
```

Expect `Tesla T4` with about 15 GB (15360 MiB). The free T4 advertises 16 GB;
about 15 GB is usable.

### 2. Clone and install

```shell
!git clone --depth 1 https://github.com/kogantisasank831-ux/Prep.git /content/Prep
%cd /content/Prep
!pip install -q -r labs/week_35/gpu/requirements-colab.txt
```

`requirements-colab.txt` has the same pins as `gpu/requirements.txt` except
PyTorch. **Do not install `torch==2.16.0` on Colab.** The PyPI build of that
version is compiled for CUDA 13, which needs NVIDIA driver 580 or newer;
Colab's own PyTorch is built for the driver Colab has, so the notebook keeps
it. The libraries only need `torch>=2.6`. Pip may print dependency warnings
about packages Colab ships that the lab does not use. They are safe to ignore
as long as the version check in the next cell passes.

The version check prints the PyTorch, CUDA and library versions, asserts that
a GPU is visible, and shows `bf16 False` on a T4. Write these versions down
with your results.

### 3. Use the T4 config

`labs/week_35/qlora_t4.toml` is `qlora.toml` with one change:
`compute_dtype = "float16"`. A T4 (compute capability 7.5) has no bfloat16,
and with the default file the trainer stops with an error that bf16 is not
supported on this GPU. Every command in the notebook passes
`--config labs/week_35/qlora_t4.toml`. On an L4 or A100 (Colab Pro), use the
default `qlora.toml`, since bfloat16 is more stable.

### 4. Export data and validate

```shell
!python -m labs.week_35.demo data --out data/week35
!python -m labs.week_35.demo config --config labs/week_35/qlora_t4.toml
```

Expect 600 training, 100 validation and 200 test notes, and a config report
with `effective_batch: 16` and `longest_example_tokens: 117`.

### 5. Baselines, 6. Train, 7. Evaluate and merge, 8. Gate

These are the commands from the lab README with `--config` added. The
notebook runs them in this order:

```shell
!python -m labs.week_35.gpu.qlora predict --config labs/week_35/qlora_t4.toml --prompt minimal --out runs/w35/base.jsonl
!python -m labs.week_35.gpu.qlora predict --config labs/week_35/qlora_t4.toml --prompt policy  --out runs/w35/prompted.jsonl
!python -m labs.week_35.gpu.qlora train   --config labs/week_35/qlora_t4.toml --out runs/w35/qlora
!python -m labs.week_35.gpu.qlora predict --config labs/week_35/qlora_t4.toml --adapter runs/w35/qlora/final --out runs/w35/qlora.jsonl
!python -m labs.week_35.gpu.qlora merge   --config labs/week_35/qlora_t4.toml --adapter runs/w35/qlora/final --out runs/w35/merged
!python -m labs.week_35.gpu.qlora predict --config labs/week_35/qlora_t4.toml --model runs/w35/merged --no-4bit --out runs/w35/merged.jsonl
!python -m labs.week_35.demo score --runs runs/w35
```

Each command is its own Python process, so GPU memory is released between
steps and you can rerun any step on its own.

Before training gets going, check two printed lines:

- `trainable parameters`: about 17.4 million for rank 16 on all seven
  projections (`demo methods` gives 17,432,576). The "stored" count looks too
  small because 4-bit weights are packed two per byte.
- `loss-bearing text`: only the JSON work order and the end-of-turn token. If
  you see the system prompt or the note, the completion-only mask is off.

`score` exits with code 0 only if the gate passes; the notebook prints the
exit code. A failed gate is a result, not a bug: read its `reasons`.

## What to expect

These are estimates from the lab's memory model and the T4's throughput, not
measurements. Nobody has run this lab on a T4 yet, so record yours.

| Step | Rough time on a T4 | What to check |
| --- | --- | --- |
| Install | 1 to 3 min | version cell passes |
| First model download | 1 to 3 min | about 3.4 GB, cached for later steps |
| Each `predict` (212 rows) | 5 to 15 min | base and prompted runs are slowest; merged is fastest |
| `train` (76 optimiser steps, 3 evaluations) | 5 to 15 min | `seconds` in `run.json` |
| `merge` | 1 to 3 min, on CPU | uses about 4 GB of the runtime's ~12 GB RAM |

**GPU memory.** `peak_gpu_gib` in `run.json` should land around 3 to 5 GiB.
The lab's estimate (`demo memory`) is 2.9 GiB for the 1.7 B model at batch 4
and 512 tokens; the real run uses batch 8 with examples of at most 117
tokens, plus dequantisation buffers. `nvidia-smi` reads higher than
`peak_gpu_gib` because it also counts PyTorch's cache and the CUDA context
(about 0.5 to 1 GB). A peak above 10 GiB means something is off, such as the
model loading in 16 bits.

**Loss.** With completion-only loss, training loss should fall quickly in the
first 25 steps and validation loss should follow. Validation loss rising in
the second epoch while training loss keeps falling is memorising; the script
keeps the best checkpoint, so that is handled.

Record for each run: GPU, driver, PyTorch and library versions, `seconds`,
`peak_gpu_gib`, final train and best validation loss, and the gate output.

## Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `AssertionError: no CUDA GPU`, or the warning `no CUDA GPU; 4-bit on CPU` | CPU runtime | Change runtime type to T4 GPU; rerun from step 1 |
| "Cannot connect to GPU backend" / usage limits | free GPU quota used up | wait a few hours, or use Kaggle |
| Error that bf16 is not supported / requires Ampere | default `qlora.toml` on a T4 | pass `--config labs/week_35/qlora_t4.toml` |
| `CUDA driver version is insufficient`, or `torch.cuda.is_available()` is False after install | a newer PyTorch replaced Colab's | Runtime → Disconnect and delete runtime, then install only `requirements-colab.txt` |
| bitsandbytes says it was compiled without GPU support | bitsandbytes cannot see CUDA | check the version cell shows a CUDA version; reinstall `bitsandbytes==0.51.0` and restart the runtime |
| `CUDA out of memory` in training | unexpected on a T4 for this model | copy `qlora_t4.toml`, set `batch_size = 4` and `gradient_accumulation = 4` (same effective batch), pass the copy with `--config` |
| Loss becomes `nan` | float16 overflow | lower `learning_rate` to `1e-4` in a copy of the config; keep `max_grad_norm = 0.3` |
| Loss flat from the start | adapters not attached or labels all masked | check the trainable count and the loss-bearing text |
| "Your session crashed after using all available RAM" during `merge` | RAM held by an earlier step | Runtime → Restart session, `%cd /content/Prep`, rerun only the merge and later cells |
| Download is slow or fails with HTTP 429 | anonymous Hugging Face rate limit | add a free read token as the Colab secret `HF_TOKEN` (key icon in the sidebar) and allow notebook access |
| Runtime disconnected and `runs/` is gone | Colab storage is temporary | set `RUNS` to a Drive folder, then rerun; predictions already on Drive need not be redone |
| `missing prediction files for: [...]` from `score` | a predict step did not finish | rerun that predict command |
| Gate fails with `merged_artefact_disagrees_with_adapter` | merged 16-bit model differs from the 4-bit base plus adapter | expected to agree on most notes; inspect the disagreements before shipping either |
| Tuned model never stops, or outputs ramble | end token missing from the loss | the loss-bearing text must end with the end-of-turn token |

## Kaggle instead of Colab

Kaggle gives about 30 free GPU hours a week. Create a notebook, set
Accelerator to "GPU T4 x2" and turn Internet on in the settings panel. Use the
same cells, replacing `/content` with `/kaggle/working` and skipping the Drive
and `files.download` cells (Kaggle keeps `/kaggle/working` as notebook output).
The script uses one GPU; the second T4 sits idle.

## What has and has not been verified

Checked on 2026-12-20 in a cloud container with no GPU and no access to
huggingface.co:

- The notebook's library set (`requirements-colab.txt`) installs together with
  `torch==2.11.0`, the version in Colab's 2026.10 runtime.
- The full pipeline (both baselines, `train` in 4-bit NF4 with
  `qlora_t4.toml`, `predict` with the adapter, `merge`, `predict` on the
  merged model, and `score`) runs on CPU against a tiny randomly initialised
  Qwen3-shaped model with that torch version and the float16 config.
- `qlora_t4.toml` passes the config validator and differs from `qlora.toml`
  only in `compute_dtype`; tests check this and that the notebook uses it.

Not verified: running on a real T4, downloading Qwen3-1.7B, the times and
memory above, Colab's current CUDA driver, and the quality the fine-tune
reaches. Treat the table as estimates until a run replaces them.

One change was made to `gpu/qlora.py` for this guide: when loading a model
without 4-bit (`--no-4bit`, used for the merged model) on a CUDA machine, it
now places the model on the GPU. Before, the merged model loaded on the CPU
and its predictions would have taken far longer on Colab.
