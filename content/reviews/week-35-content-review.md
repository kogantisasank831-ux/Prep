# Week 35 content, assessment and lab review

## Scope and disposition

Roadmap source: `Path.md`, Phase 8, Week 35 — Fine-tuning methods: full,
LoRA, QLoRA, PEFT and preference tuning. On 2026-12-19 the owner approved
Weeks 33 (serving, cost and latency), 34 (agent reliability) and 35, and asked
that fine-tuning teach several methods (not only LoRA and QLoRA) with one lab.
The lab uses QLoRA. Weeks 33 and 34 are built in parallel on the same shared
files.

Week 35 links to, rather than repeats, the training loop (Week 25), the
LoRA introduction and `labs/real_training` (Week 27), SFT data and DPO
(Week 28), serving (Week 30) and versioning discipline (Week 32). Its running
task (fictional wind-farm work orders) and dataset are new.

The reviewed scope is two lessons, `labs/week_35/` (offline core and
`gpu/qlora.py`), two test modules, a 100-item assessment and its page. All
pages are `status: approved`. Content is original.

## Coverage of the requested methods

| Topic | Treatment | Executable evidence |
| --- | --- | --- |
| When to fine-tune | symptom-to-lever table, written decision, prompted baseline | gate compares against the prompted baseline |
| Full fine-tuning | 16 bytes per parameter, sharding, forgetting | memory estimates; 8 B and 0.5 B counts match published sizes |
| LoRA, rsLoRA, LoRA+ | update, init, hand-derived count, rank/alpha, targets | counts match PEFT 0.22; merge and rsLoRA scale tests |
| DoRA, PiSSA | magnitude/direction, cost, when to try | DoRA count matches PEFT |
| QLoRA | NF4 construction, blockwise absmax, double quantisation, paged optimisers, compute dtype, merging | NF4 levels match bitsandbytes' table; quantise/dequantise matches bitsandbytes 0.51 to 1e-8 |
| Adapters, prefix, prompt tuning, IA3, BitFit | what trains, mergeability, counts on one model | prefix, prompt and IA3 counts match PEFT |
| RLHF, DPO, IPO, KTO, ORPO, SimPO, GRPO | formulas, data needs, reference models, TRL 1.20 locations | loss tests (log 2 start, IPO overshoot, length normalisation, reference-free) |
| Data | split by family, leakage check, refusals, template, completion-only loss, truncation | data and mask tests |
| QLoRA lab | validated TOML, train/predict/merge script, ship gate | CPU end-to-end run (below); gate tests and CLI exit code |

## Verification

- Ruff, formatting and strict mypy pass over the workflow's file list
  (`labs/week_35/gpu/` is excluded from mypy like Week 31's optional folders).
- `tests/test_week35_finetuning.py` (34) and `tests/test_week35_assessment.py`
  (65) pass.
- `python -m labs.week_35.demo smoke` passes.
- `scripts/verify_assessment.mjs` passes for `assessments/week-35.json`.
- Every code reference passes 5/5 checks; every starter scores 0; every
  plausible wrong solution loses marks.
- `gpu/qlora.py` ran end to end on CPU with torch 2.16, transformers 5.27.1,
  peft 0.22, trl 1.20 and bitsandbytes 0.51 against a tiny randomly
  initialised Qwen3-shaped model and a locally trained tokenizer: 4-bit NF4
  training (bitsandbytes CPU kernels), 16-bit training, prediction with and
  without an adapter, merging and `demo score`. The loss mask printout showed
  only the JSON answer and end token.

## Independent review

Not yet run for this week. Earlier Phase 8 weeks had a Sonnet review of
lessons, bank and lab outputs; one can be run on request.

## Known limits

- The gate's example numbers come from `simulate.py`, not from a model.
- The default model download, GPU memory, speed and real scores were not
  measured; the lesson says so.
- The stand-in tokenizer in `template.py` counts tokens differently from a
  real tokenizer; real lengths come from the GPU script's printout.
- Memory figures are planning estimates with a fixed 1 GiB overhead.

## Revision 1.0.1 (2026-12-20): Colab T4 guide

- Added `labs/week_35/COLAB.md`, the notebook `labs/week_35/colab_qlora.ipynb`,
  `labs/week_35/qlora_t4.toml` (float16) and `gpu/requirements-colab.txt`
  (the GPU pins without torch, so Colab keeps its own CUDA build of PyTorch;
  PyPI's torch 2.16.0 is built for CUDA 13). Both lesson pages link the guide.
- `gpu/qlora.py` now places a `--no-4bit` model on the GPU when CUDA is
  available; before, the merged model was evaluated on the CPU.
- Verified on CPU with torch 2.11.0 (Colab runtime 2026.10) and the float16
  config: the whole pipeline against the tiny local model. Not verified: a
  real T4 run, the model download, and the guide's time and memory
  estimates.

## Revision 1.2.0 (2026-12-23): RLHF and reward hacking

- The owner asked for a fuller RLHF section with a small lab. Production page
  1.2.0 expands "RLHF with PPO" and adds "Watch a model cheat its reward" with
  two diagrams and two quick checks. Beginner page 1.1.0 adds a matching
  section. Estimated time goes from 10 to 11 hours on both.
- `labs/week_35/rlhf.py` and `demo rlhf` are new and run in `demo smoke`. The
  numbers quoted in the lessons are locked in `tests/test_week35_finetuning.py`,
  which also checks the rise-then-fall shape with another seed.
- The lab is a simulation with a toy policy. No reward model or RLHF run on a
  language model was made, and both lessons say so or call it a simulation.
- TRL 1.20 was inspected from its PyPI wheel: it contains `RewardTrainer`,
  `RLOOTrainer` and `GRPOTrainer`, and no PPO trainer.
- The 100-question assessment bank is unchanged, so it has no reward-hacking
  questions.
- No independent model review was run.
