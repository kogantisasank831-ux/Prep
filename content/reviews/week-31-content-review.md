# Week 31 content, assessment and lab review

## Scope and disposition

Roadmap source: `Path.md`, Phase 8, Week 31 — Threat modelling, guardrails and
red teaming. The owner asked for a new security week with both theory and a
practical lab on 2026-12-06. Week 31 is appended after the optional training
phase so Weeks 23–30 keep their numbers and URLs; take it after Week 22.

The reviewed scope is two lessons, `labs/week_31/`, two test modules, a
100-item assessment and its page. All pages are `status: approved`.

## Coverage

| Requirement | Treatment | Executable evidence |
| --- | --- | --- |
| Threat modelling framework | six passes; DFD, zones, entry/exit points, taint, capability table, trifecta | `threat_model.py`, baseline vs secured model tests |
| PII masking before the vector DB | regex + Luhn + known names; redaction and keyed tokens | masking and index-content tests |
| Auth + pre-retrieval filtering | filter from principal, applied before ranking | pre- vs post-filter recall test, scope tests |
| Input jailbreak guardrails | heuristics, Llama Guard style parser, fail-closed pipeline | guard tests, R1/R2 |
| Retrieved docs as data | nonce delimiters, marker neutralisation | delimiter test; ablation shows they are not load-bearing |
| Output guardrails / NeMo Guardrails | canary, PII, citation, link, commitment checks; Colang 1.0 rails | output-guard tests; `nemo/run_offline.py` |
| Agent jailbreak gate | same pipeline on the task | A1 |
| Guard on every tool / MCP result | per-item mask + scan, withhold, taint | A2–A4 |
| MCP manifest | SHA-256 pins, description scan | A5, re-pin test |
| Memory write protection | length, PII, injection, authority, provenance | A3, A7, memory tests |
| Policy output guardrails | shared output policy on final reply | A4 |
| Red teaming with Promptfoo | 14 deterministic attacks with ablation; offline Promptfoo suite; generated red-team config | scorecard test; `promptfooconfig.yaml` |

## Verification

- Ruff, formatting and strict mypy pass (the optional `nemo/` and `promptfoo/`
  folders are excluded from mypy because their packages are not declared
  dependencies).
- `tests/test_week31_security_lab.py` (46) and `tests/test_week31_assessment.py`
  (67) pass; `python -m labs.week_31.demo smoke` passes.
- Promptfoo 0.127.0: offline suite passes 8/8 with controls on and fails 7 with
  controls off; `promptfoo validate` accepts `redteam.yaml`. Plugin and
  strategy ids were checked with `promptfoo redteam plugins`.
- NeMo Guardrails 0.25.0: `run_offline.py` refuses the jailbreak with zero
  model calls and refuses unsupported-citation and payment-promise replies.
- The OWASP LLM Top 10 2026 ordering used (prompt injection first, sensitive
  information disclosure second, excessive agency third, hidden context
  exposure replacing system prompt leakage) was checked against two
  independent reports of the August 2026 release.

## Judge review

Claude Sonnet reviewed both lessons, the lab documentation and all 100
questions against the running lab. Accepted fixes: disjoint options in two
matching items, balanced single-choice option lengths (correct answer was the
longest in 26 of 30), Llama Guard S1–S14 list added to the lesson, Promptfoo
agent plugins marked as additions for an agent target, glossary lines for
Mermaid, base64, MCP and Promptfoo plugins on the beginner page, accepted
spelling variants for short answers and wording fixes on taint and the
trifecta columns.

## Limits

The scripted models are deliberately gullible and the heuristic guard is easy
to evade. The lab does not provide hostile-code isolation, a production DLP
engine or a hosted guard model. The generated Promptfoo red team needs a
provider key and a staging target and is not run in CI.
