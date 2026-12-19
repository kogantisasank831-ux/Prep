#!/usr/bin/env bash
# Week 33: serve a quantised model with vLLM behind the lab gateway.
# A template: check `vllm serve --help` for the flags in your pinned version.
# Requires an NVIDIA GPU and a vLLM environment separate from the lab venv.
set -euo pipefail

MODEL="${MODEL:?set MODEL to an AWQ, GPTQ or FP8 build you have evaluated}"
PORT="${PORT:-8000}"

# --max-model-len        caps context, and so worst-case KV cache per sequence (Week 30)
# --max-num-seqs         concurrent sequences in the continuous batch ("slots" in the lab)
# --gpu-memory-utilization  share of GPU memory vLLM may use for weights + KV cache
# --enable-prefix-caching   reuse KV blocks for identical prompt prefixes
# --max-num-batched-tokens  per-step token budget; with chunked prefill, long prompts
#                           are split so they do not stall other sequences' decoding
vllm serve "$MODEL" \
  --port "$PORT" \
  --served-model-name strong \
  --max-model-len 8192 \
  --max-num-seqs 32 \
  --gpu-memory-utilization 0.90 \
  --enable-prefix-caching \
  --max-num-batched-tokens 8192

# Optional speculative decoding with a small draft model (lossless with the
# standard rejection sampler; measure it, gains depend on the acceptance rate):
#   --speculative-config '{"method": "draft_model", "model": "<draft>", "num_speculative_tokens": 4}'

# Benchmark at three request rates with vLLM's own client, then with the lab's
# open-loop tester through the gateway:
#   vllm bench serve --model strong --dataset-name random \
#     --random-input-len 2600 --random-output-len 300 --num-prompts 300 --request-rate 4
#   python -m labs.week_33.loadtest --base-url http://localhost:$PORT/v1 --model strong --rate 4
