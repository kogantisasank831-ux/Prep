# Week 35 logic

The lab teaches when and how to fine-tune with one running task: turn a
fictional wind-farm technician note into a JSON work order using a house
severity policy. The offline core runs in CI; `gpu/qlora.py` trains, predicts
and merges a real model.

- Data is synthetic and deterministic (seed 35): 600 train, 100 validation and
  200 test notes. Training uses three phrasing families; the test split adds a
  fourth (`handover`) that never appears in training. No note text appears in
  two splits and no test note is a near-copy (word 3-gram Jaccard >= 0.9) of a
  training note. About one note in twelve names no turbine and must return
  `{"error": "missing_turbine"}`.
- Policy: the finding sets severity (monitor, schedule, urgent, stop); `crane`
  is true only for blade, gearbox or generator findings that are urgent or
  stop. The schema checks shape only; policy mistakes are scored as accuracy.
- Loss masks are completion-only: system and user tokens are masked; the
  answer and its end-of-turn token carry loss. A `max_length` that would cut
  the answer is an error, not silent truncation.
- NF4 levels are computed from normal quantiles with QLoRA's offset and match
  bitsandbytes' table to 1e-6. Quantisation is blockwise absmax (block 64);
  double quantisation stores scales as int8 per group of 256 after removing
  their mean. Storage: 4.5 bits per weight with single and ~4.127 with double
  quantisation.
- Parameter counts come from architecture shapes (no biases). LoRA adds
  `r * (in + out)` per adapted linear; DoRA adds one magnitude per output
  feature; prefix tuning stores `virtual_tokens * layers * 2 * kv_dim`; IA3
  scales keys, values and the MLP inner activation. Counts were checked
  against PEFT 0.22 on a small Qwen3-shaped model.
- Memory estimates: 16 bytes per trainable parameter for mixed-precision
  AdamW; frozen bases at 2 bytes (LoRA) or NF4 storage for linear layers plus
  16-bit embeddings and norms (QLoRA); activations from a 34 * hidden bytes per
  token per layer approximation, with checkpointing keeping only layer inputs;
  plus 1 GiB fixed overhead. They are planning numbers, not measurements.
- Preference losses take summed sequence log-probabilities: DPO, IPO, SimPO,
  ORPO and KTO follow the formulas TRL implements; SimPO and ORPO are
  reference-free and length-normalised.
- `qlora.toml` is validated before any GPU work and mapped to the exact
  argument names of `BitsAndBytesConfig`, `LoraConfig` and `SFTConfig`.
- The ship gate requires all of: exact-match gain over the prompted baseline
  with a paired-bootstrap 95% interval above zero, JSON validity >= 0.98,
  held-out family no more than 0.10 below seen families, general-probe drop
  <= 0.10 against the base model, and >= 0.98 agreement between the merged
  artefact and the adapter.
- `simulate.py` produces labelled stand-in predictions so the gate can run
  offline. They are not model results.
- `rlhf.py` simulates RLHF in plain Python (seed 35). A reply is four kinds of
  decision (turbine, severity, next step, and "stop or add a sentence" up to
  eight times), so there are 108 replies and all averages, KL values and win
  rates are exact. `quality` is the simulated people's formula; only
  `collect_comparisons` and `evaluate` may read it, never the reward model or
  PPO. Labels are drawn with probability sigmoid(quality gap), without bias.
- The reward model is linear on four text features, trained with the
  Bradley-Terry loss. Two flaws are deliberate and must stay: SFT replies
  rarely exceed two extra sentences, so length is extrapolated, and no feature
  shows whether a stated severity is right.
- PPO uses the clipped objective, a per-reply KL penalty in the reward, and the
  batch mean as baseline instead of a value model, because there is only one
  kind of prompt. Fewer wrong severities in runs without a KL penalty and
  without the check are drift, not learning.
- Round two adds 200 comparisons of over-optimised replies against SFT
  replies. The severity check adds +1 or -1 from the house policy.
