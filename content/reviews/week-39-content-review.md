# Week 39 content, assessment and lab review

## Scope and disposition

Roadmap source: `Path.md`, Phase 8, Week 39 — Advanced RAG: Self-RAG,
corrective RAG and adaptive retrieval. On 2026-12-20 the owner asked
whether the site covers Self-RAG and CRAG and chose a new Week 39 on
advanced RAG from the options offered. It is appended after Week 38 so
earlier URLs are unchanged; the roadmap says it can be taken any time
after Week 15.

Week 39 links to, rather than repeats, BM25 and hybrid search (Week 7),
reranking, query rewriting and compression (Week 8), RAG evaluation
(Week 9), tracing (Week 10), untrusted retrieved content (Week 11),
bounded graphs (Weeks 14 and 15) and latency and cost budgets (Week 33).
Its running example (a fictional ferry operator's staff assistant), every
document, question and number is new and original. No course or tutorial
text was copied; the papers are cited and described in our own words.

Both lessons use the Week 14 lesson style: a learning-objectives box,
original inline SVG diagrams in `_includes/figures/week-39/` (seven,
shared between the two pages), in-lesson quick checks (seven in the
production page, three in the beginner page) and a key-takeaways recap.

The reviewed scope is two lessons, `labs/week_39/`, two test modules, a
100-item assessment and its page. All pages are `status: approved`.

## Coverage of the requested topics

| Topic | Treatment | Executable evidence |
| --- | --- | --- |
| Why naive RAG fails | four failure kinds placed by pipeline stage | closed-book and naive baselines by category |
| Corrective RAG | evaluator choices, three actions and the asymmetry between them, two thresholds, decompose-then-recompose refinement, keyword rewrite, web fallback, its limits | action tests for Correct, Ambiguous and Incorrect; refinement test; allowlist drop test; CRAG-still-hallucinates test |
| Self-RAG | the four reflection tokens, critic and generator training, adaptive retrieval threshold, segment-level beam search with weighted critiques, hard constraints, prompted version and its cost, abstention | skip-retrieval, rewrite-and-retry, abstention and configurable-constraint tests |
| Adaptive RAG | three-way complexity classifier and its automatic labels, IRCoT, FLARE, routing between sources, bridge questions, silent router errors | router confusion matrices (tuning and held-out), two-hop test, cheapest-route test |
| Production practice | bounded graph with code-owned loops, logging, grader failure handling, calibration on labelled pairs, support versus truth, cost levers, held-out evaluation | threshold sweep, CRAG band sweep, forum-allowlisted test, headline-numbers test |

## Verification

- Ruff, formatting and strict mypy pass over the workflow's file list.
- `tests/test_week39_advanced_rag.py` (26) and
  `tests/test_week39_assessment.py` (65) pass.
- `python -m labs.week_39.demo smoke` passes.
- `scripts/verify_assessment.mjs` passes for `assessments/week-39.json`.
- Every code reference passes 5/5 checks; every starter scores 0; every
  plausible wrong solution loses marks. Single-choice answers are spread
  across all four positions.
- Paper claims were checked against the arXiv versions on 2026-12-20:
  CRAG's T5-large evaluator (about 0.77B), its action rules, strip
  refinement, keyword rewriting (at most three) and Self-CRAG; Self-RAG's
  four token types, GPT-4-labelled critic, critic-annotated generator
  training and 7B/13B models; Adaptive-RAG's T5-large classifier, A/B/C
  labels built from the simplest successful strategy with dataset fallback,
  and IRCoT for multi-step.

## Independent review

Not yet run for this week. One can be run on request.

## Known limits

- Graders and the generator are deterministic term-overlap rules that
  understand only the synonyms in `rag.toml`; they stand in for model
  calls and do not measure a real model.
- The tuning set (32) and held-out set (10) are small and were written by
  the same author as the rules; the held-out set was run once after
  tuning and not tuned against.
- The "web" is seven fixed pages; the router is a keyword list.
- Latency and price figures come from an illustrative cost model.
