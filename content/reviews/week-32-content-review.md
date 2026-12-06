# Week 32 content, assessment and lab review

## Scope and disposition

Roadmap source: `Path.md`, Phase 8, Week 32 — LLMOps: versioning, evaluation
gates, deployment and monitoring. The owner compared the site with an external
LLMOps course outline on 2026-12-06 and asked for a new week and lab covering
the tools the site did not yet teach. Content is original; the external outline
was used only to list topics.

Week 32 shares Phase 8 with Week 31 (security). It links to, rather than
repeats, prompt versioning context (Week 10), RAG metrics and judges (Week 9),
FastAPI and Docker (Week 12), agent evaluation (Week 18), tool guardrails
(Week 19) and threat modelling and guard models (Week 31).

The reviewed scope is two lessons, `labs/week_32/`, two test modules, a
100-item assessment and its page. All pages are `status: approved`.

## Coverage of the requested gaps

| Gap | Treatment | Executable evidence |
| --- | --- | --- |
| Langfuse prompt management and tracing | versions, labels, fingerprints, fallback; `start_as_current_observation` spans | registry and fallback tests; adapter exercised against langfuse 5.3 with a disabled client |
| DeepEval and golden datasets | synthesis, curation rules, review, fingerprint, `from_deepeval_goldens`, `LLMTestCase` builder | curation and conversion tests |
| MLflow experiment tracking (DagsHub optional) | local tracker and `MLflowTracker` with the same record | tracker tests; MLflow 3.18 run logged to sqlite |
| Thresholds, regression and promotion | noise estimate, noise-based floors, champion/challenger, paired wins | gate tests; lifecycle blocks one challenger and promotes another |
| GitHub Actions CI | repo workflow runs the Week 32 smoke; `llmops-eval.yml` template | CLI gate exit-code test |
| AWS ECR, EC2, CodeDeploy | `deploy-aws.yml` with OIDC, digest deploys, appspec and hook scripts | asset consistency test; `bash -n` on scripts; not run against AWS |
| Prometheus, Node Exporter, Grafana | `/metrics`, compose stack, alert rules, provisioned dashboard | metrics tests; stack brought up locally, both targets up, rules healthy, dashboard provisioned |
| Streamlit and Chroma | `streamlit_app.py`; `ChromaStore` with explicit embeddings and incremental sync | sync tests; Chroma 1.5.9 results match the in-memory store |
| Guardrails AI (light) | input, retrieval and output checks; `ExternalValidator` adapter | guard and adapter tests |

## Verification

- Ruff, formatting and strict mypy pass over the workflow's full file list.
- `tests/test_week32_llmops.py` (29) and `tests/test_week32_assessment.py`
  (65) pass; the full workflow pytest set passes (2,589 before review fixes).
- All configured CLI smoke commands pass, including
  `python -m labs.week_32.demo smoke`.
- `scripts/verify_assessment.mjs` passes for `assessments/week-32.json`.
- Every code reference passes 5/5 checks; every starter scores 0; every
  plausible wrong solution loses marks.
- Local Jekyll build renders both lessons and the assessment page with no
  console errors. Week 31 links resolve after merging with main (Week 31 is published).

## Independent review

Sonnet reviewed both lessons, the bank and the lab outputs on 2026-12-06. It
re-ran the demo commands and confirmed all worked numbers. Fixes applied from
that review: one multiple-select key relied on an untaught claim (lesson now
teaches it), two match items were ambiguous or untaught (reworded, and the
lesson now covers deployment concurrency and environment reviewers), the
retriever metric mapping was corrected, CodeDeploy hook notes were completed,
the human-case count was clarified, and beginner terms are glossed at first
use.

## Known limits

- `ScriptedModel` and the lexical metrics stand in for an LLM and a judge so
  the lab is deterministic. They are not quality evidence for a real system.
- The AWS templates and the Langfuse tracer were not run against live accounts.
