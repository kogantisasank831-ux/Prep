# Week 36 content, assessment and lab review

## Scope and disposition

Roadmap source: `Path.md`, Phase 8, Week 36 — Multimodal and voice AI:
vision-language models, documents and voice agents. On 2026-12-20 the owner
approved adding this week (and a separate Week 37 on GenAI system design
interviews, built in parallel). The requested lab is a voice assistant that
answers questions about uploaded documents, with an offline path that runs in
CI.

Week 36 links to, rather than repeats, retrieval and citations (Weeks 7 and
8), evaluation (Week 9), document prompt injection (Weeks 11 and 31),
structured output (Week 4), latency and caching (Week 33) and confirmation of
actions (Week 34). Its running task (a fictional housing co-operative's
tenant helpline) and every document, name and number are new and original.

The reviewed scope is two lessons, `labs/week_36/` (offline core and the
optional `live/` scripts), two test modules, a 100-item assessment and its
page. All pages are `status: approved`.

## Coverage of the requested topics

| Topic | Treatment | Executable evidence |
| --- | --- | --- |
| Vision-language models | encoder, projector, LLM; cross-attention and native designs; image tokens; strengths, weaknesses, prompting | `image_tokens()` tiling and downscale tests |
| Document and image understanding | OCR/layout, VLM transcription, visual retrieval; reading order; tables; figures; routing; reconciliation; provenance; extraction metrics; injection and isolation | naive vs layout order, routing, reconciliation, isolation and table-row tests; four-variant evaluation |
| Speech-to-text | CTC, transducers, encoder-decoders; partials and finals; WER traps; confidence; vocabulary; hallucination on silence | WER alignment, normalisation, corpus WER, transcript validation and confirmation tests |
| Text-to-speech | front end, acoustic model, vocoder, codec models; writing for the ear; SSML; metrics; consent and licences | number, ordinal, money, date, identifier, phone and citation tests; TTS chunking tests |
| Real-time voice agents | cascaded vs speech-to-speech; telephony, WebRTC, WebSocket; echo cancellation; VAD; endpointing; semantic turn detection; barge-in; latency budget; voice actions | VAD and endpoint sweep on real WAV files; streaming vs blocking latency; barge-in truncation; release gate |

## Verification

- Ruff, formatting and strict mypy pass over the workflow's file list
  (`labs/week_36/live/` is excluded from mypy, like Week 35's `gpu/`).
- `tests/test_week36_voice.py` (52) and `tests/test_week36_assessment.py`
  (65) pass.
- `python -m labs.week_36.demo smoke` passes; `demo eval` exits 0.
- `scripts/verify_assessment.mjs` passes for `assessments/week-36.json`.
- Every code reference passes 5/5 checks; every starter scores 0; every
  plausible wrong solution loses marks. Single-choice answers are spread
  across all four positions.
- `live/transcribe.py` and `live/speak.py` import and parse arguments against
  faster-whisper 1.2.1 and piper-tts 1.9.2, and the library objects they read
  have the expected fields.

## Independent review

Not yet run for this week. One can be run on request.

## Known limits

- The VLM readings, word confidences and stage timings are simulated
  fixtures; the VAD runs on synthetic noise bursts, not speech.
- Model and voice downloads were not reachable from the build environment, so
  no real transcription, synthesis or timing has been measured. The lesson
  and lab README say so.
- The answerer is extractive so the lab stays deterministic; the lesson
  explains where an LLM fits.
- Image-token defaults are illustrative, not any provider's prices.
