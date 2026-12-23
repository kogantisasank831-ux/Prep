# Week 44 content, assessment and lab review

## Scope and disposition

Roadmap source: `Path.md`, Phase 8, Week 44, GraphRAG and fine-tuning embedding
models. On 2026-12-22 the owner was offered six missing topics, this one among
them, and asked for all the weeks to be built and merged. It is appended after
Week 43, so earlier URLs are unchanged, and can be taken any time after Week 39.

It links to, rather than repeats, embeddings (Week 5), hybrid search and
reranking (Weeks 7 and 8), evaluation (Week 9), untrusted content (Week 11),
language-model fine-tuning (Week 35), self-correcting RAG (Week 39) and
querying tables (Week 40). Marram Wind, its documents, slang and questions are
original and fictional. No course or vendor text was copied.

Both lessons use the Week 14 lesson style: objectives, eight original SVG
diagrams in `_includes/figures/week-44/`, quick checks (seven in the production
page, four in the beginner page) and a recap.

## Coverage

| Topic | Treatment | Executable evidence |
| --- | --- | --- |
| Extraction | types, evidence sentences, measuring recall | extraction tests |
| Names | splitting, over-merging, typed rule | `resolve`, three resolution tests |
| Ontology | rules against facts, checks, broader terms, OWL inference | `ontology`, five ontology tests |
| Graph search | linking, hop limits, paths as evidence | path tests, `ask q08` |
| Communities and reports | clustering, map-reduce, lost detail | coverage, order and site-slice tests |
| Tables | counts against summaries | fleet and site totals |
| Cost, updates, access | calls, stale reports, leaks through edges | `index`, `update`, `access` tests |
| Training | pairs, ranking loss, batches, hard negatives | loss, duplicate and false-negative tests |
| Evaluation | taught, untaught and plain groups | locked results table |
| Release | rebuild, version check, shorter vectors | version, mixed-index and size tests |
| Both together | linking slang to a graph entity | before and after tuning test |

## Verification

- Ruff, formatting and strict mypy pass over the workflow's file list.
- `tests/test_week44_graphrag.py` and `tests/test_week44_assessment.py` pass, as
  does `python -m labs.week_44.demo smoke`.
- Every code reference passes 5/5 checks, every starter scores 0 and every
  plausible wrong solution loses marks.
- `labs/week_44/real/finetune.py` was run on all-MiniLM-L6-v2 on a CPU with
  three seeds and once with nested sizes. Hugging Face was not reachable, so
  the weights came from the public ONNX copy that Chroma distributes, converted
  to PyTorch. Embeddings of two test sentences matched the ONNX model's. The
  download step from Hugging Face itself was not exercised.
- Claims about GraphRAG, its variants, both evaluations and Sentence
  Transformers were checked against papers, documentation or repositories on
  2026-12-22, some through stored copies. The HippoRAG 2, NV-Retriever and
  Matryoshka papers were not reread in full.

## Update, 2026-12-23

The owner asked what knowledge graph ontologies are and accepted an added
section. Both lessons, `Path.md` and the lab gained one, with an offline
example that no pipeline uses, so the locked results are unchanged. The OWL,
RDF Schema, Neo4j and da Cruz claims were checked against those sources, some
through stored copies. The assessment bank has no ontology questions, because
its size and mix are fixed.

## Independent review

Not yet run for this week. One can be run on request.

## Known limits

- Sentence patterns fit the documents exactly, so extraction errors are
  described but not simulated.
- "Complete" measures retrieved evidence, not written answers.
- The broad questions are counts. Open-ended themes are not scored.
- Two known misses are kept and explained: a router cue word (q05) and a
  search that keeps one path to each node (h05).
- The question sets are small and written by the author of the rules.
