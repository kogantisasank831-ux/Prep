#!/usr/bin/env bash
# Week 33: convert, quantise and serve a GGUF build with llama.cpp (CPU, Apple
# silicon or a small GPU). A template: tool names follow the llama.cpp
# repository at review time; check its README for your checkout.
set -euo pipefail

HF_DIR="${HF_DIR:-./models/my-8b}"     # a local Hugging Face checkpoint
OUT_DIR="${OUT_DIR:-./models/gguf}"
mkdir -p "$OUT_DIR"

# 1. Convert to a 16-bit GGUF file.
python convert_hf_to_gguf.py "$HF_DIR" --outfile "$OUT_DIR/model-f16.gguf" --outtype f16

# 2. Quantise. Q4_K_M is a common size/quality balance; Q8_0 is near-lossless;
#    Q2_K is small but usually loses noticeable quality. Evaluate each one.
llama-quantize "$OUT_DIR/model-f16.gguf" "$OUT_DIR/model-q4_k_m.gguf" Q4_K_M

# 3. Serve an OpenAI-compatible endpoint. -c is context length, -np parallel slots.
llama-server -m "$OUT_DIR/model-q4_k_m.gguf" --port 8080 -c 8192 -np 4

# Then: python -m labs.week_33.loadtest --base-url http://localhost:8080/v1 --model local --rate 1
