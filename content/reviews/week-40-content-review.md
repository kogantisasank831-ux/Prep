# Week 40 content, assessment and lab review

## Scope and disposition

Roadmap source: `Path.md`, Phase 8, Week 40 — Text-to-SQL agents: ERDs, join
paths and the semantic layer. On 2026-12-22 the owner picked text-to-SQL
from a list of course gaps and asked that it also cover the "data ERD" that
helps an agent map tables together to write a query. It is appended after
Week 39 so earlier URLs are unchanged; the roadmap says it can be taken any
time after Week 13.

Week 40 links to, rather than repeats, SQL, grain and transactions (Week 2),
fixed parameterised query tools (Week 13) and the correct, abstained and
wrong outcomes (Week 39). Fernhill Bikes, its schema, data and questions are
original and fictional. No course or tutorial text was copied.

Both lessons use the Week 14 lesson style: objectives, seven original SVG
diagrams in `_includes/figures/week-40/`, quick checks (nine in the production
page, four in the beginner page) and a recap.

## Coverage

| Topic | Treatment | Executable evidence |
| --- | --- | --- |
| ERD | reading one, crow's foot notation, bridge tables, roles, text forms | extraction, Mermaid output and role tests |
| Undeclared links | value overlap, its false positives, review, query logs | nine candidates, one kept |
| Join paths | graph search, schema linking with bridge tables, ambiguous and misleading shortest paths | path, linking and wrong-join tests |
| Grain | fan-out from cardinality, split totals, questions with no safe breakdown | doubled-total, split and refusal tests |
| Meaning | column notes, stored values, semantic layer, how it relates to an ERD | category table, uncovered-metric tests |
| Agent flow | semantic layer first, checked SQL, unread words, bounded repair | route, repair and unread-word tests |
| Safety | least privilege, row scope, limits, a bypass of view-name checks | ten hostile queries, bypass reproduction, scope tests |
| Evaluation | execution accuracy with duplicates kept, held-out set, public benchmarks | comparison and headline-number tests |

## Verification

- Ruff, formatting and strict mypy pass over the workflow's file list.
- `tests/test_week40_text_to_sql.py` and `tests/test_week40_assessment.py`
  pass, as does `python -m labs.week_40.demo smoke`.
- Every code reference passes 5/5 checks, every starter scores 0 and every
  plausible wrong solution loses marks.
- Benchmark figures, the dbt Labs comparison, MetricFlow join rules, Snowflake
  semantic views, PostgreSQL row security and SQLite's security advice were
  checked against their sources on 2026-12-22.

## Independent review

Not yet run for this week. One can be run on request.

## Known limits

- The reader and writer are rules, and the writer's mistakes were chosen by
  hand. The counts show which context fixes which mistake; they do not
  measure a real model. No real model was run.
- The tuning set (29) and held-out set (10) are small and share an author with
  the rules. The held-out set was written before the first run and not tuned
  against.
