# Week 35 fine-tuning lab

Fine-tune a small open model with QLoRA to turn wind-farm technician notes into
JSON work orders, and decide with evidence whether it should ship. Fenmoor
Wind Cooperative and all notes are fictional.

## Offline core (runs in CI, no GPU)

```shell
python -m labs.week_35.demo data --out data/week35   # SFT, preference and test files
python -m labs.week_35.demo memory                   # full vs LoRA vs QLoRA memory
python -m labs.week_35.demo methods                  # trainable parameters per PEFT method
python -m labs.week_35.demo nf4                      # NF4 levels and quantisation error
python -m labs.week_35.demo preference               # DPO, IPO, SimPO, ORPO, KTO losses
python -m labs.week_35.demo rlhf                     # reward model, PPO and reward hacking
python -m labs.week_35.demo config                   # validate qlora.toml against the data
python -m labs.week_35.demo gate                     # ship gate on simulated predictions
python -m pytest tests/test_week35_finetuning.py -q
```

`gate` uses simulated predictions to show how the decision works. They are
not results; replace them with your own.

`rlhf` is a simulation: a toy policy, a four-weight reward model and people who
follow a formula. It shows how reward hacking happens and what each repair
does. Its percentages are not measurements of a language model. The code is in
`rlhf.py`.

## Real QLoRA run (GPU)

A free 16 GB Colab or Kaggle T4 is enough for the default `Qwen/Qwen3-1.7B`.
For Colab, follow [COLAB.md](COLAB.md) and its notebook
[colab_qlora.ipynb](colab_qlora.ipynb): it keeps Colab's PyTorch, installs
`gpu/requirements-colab.txt`, and passes `--config labs/week_35/qlora_t4.toml`
(the same settings with `compute_dtype = "float16"`, because T4 GPUs have no
bfloat16). On your own GPU machine:

```shell
python -m venv .venv-w35 && . .venv-w35/bin/activate
pip install -r requirements.txt -r labs/week_35/gpu/requirements.txt
python -m labs.week_35.demo data --out data/week35

python -m labs.week_35.gpu.qlora predict --prompt minimal --out runs/w35/base.jsonl
python -m labs.week_35.gpu.qlora predict --prompt policy  --out runs/w35/prompted.jsonl
python -m labs.week_35.gpu.qlora train   --out runs/w35/qlora
python -m labs.week_35.gpu.qlora predict --adapter runs/w35/qlora/final --out runs/w35/qlora.jsonl
python -m labs.week_35.gpu.qlora merge   --adapter runs/w35/qlora/final --out runs/w35/merged
python -m labs.week_35.gpu.qlora predict --model runs/w35/merged --no-4bit --out runs/w35/merged.jsonl
python -m labs.week_35.demo score --runs runs/w35    # exit code 0 only if the gate passes
```

`run.json` records the configuration, trainable parameters, loss history,
time and peak GPU memory. Compare peak memory with `demo memory`.

## What has and has not been verified

Verified on 2026-12-19 with the pinned versions in `gpu/requirements.txt`, on
CPU, against a tiny randomly initialised Qwen3-shaped model and a locally
trained tokenizer: `train` in both 4-bit NF4 (bitsandbytes CPU kernels) and
16-bit modes, `predict` with and without an adapter, `merge`, and `score`. The
completion-only mask was confirmed (only the JSON answer and end token carry
loss). The NF4 code matches bitsandbytes' `quantize_4bit`/`dequantize_4bit`
output to 1e-8, and the PEFT counts match PEFT's own trainable-parameter
counts.

Not verified here: downloading the default model, GPU timings and memory, and
the quality you will get. Record what you observe.
