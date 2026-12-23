# Week 44 logic

The lab is offline and deterministic. No model is called. Settings are in
`graphrag.toml`.

- **Documents.** `data/documents.jsonl` holds 56: 55 for staff and one
  restricted to `commercial`. `load_documents` filters by access group before
  anything is indexed.
- **Extraction.** `graph.extract` applies sentence patterns for *makes*,
  *maintains*, *contains*, *uses*, *starts at* and incident facts. Every
  relation keeps its document and sentence.
- **Names.** `Resolver` has three modes. `exact` never merges. `first-word`
  merges companies and sites by first word, to show over-merging. `typed`
  drops GmbH or Ltd and applies the reviewed `[aliases]`; it is the default.
- **Ontology.** `ontology.py` checks facts against `ontology.toml` and is used
  only by `demo ontology`, never by a pipeline. A proposed fact is given the
  agreed link name and direction, then checked for types, duplicates and
  `only_one`, in that order. An unknown link or wrong type is rejected; a
  second value for an `only_one` link needs review. A type already in the
  graph wins over a proposed type. A part's narrower type comes from the end
  of its name ("NR-6 seal").
- **Paths.** `Graph.paths` is a breadth-first search that keeps one shortest
  path to each node of the wanted type and never walks through an incident.
  Keeping only one path is a known flaw, and it causes held-out miss h05.
- **Entity linking.** Names and part codes are matched as whole words. If no
  symptom is named, the question is compared with every procedure by
  embedding and the best is accepted at `link_threshold` or above.
- **Local search.** The question's wording sets the wanted type. Paths up to
  `extra_hops` longer than the nearest target are kept. The closest
  `text_units` documents linked to the starting entities are added.
- **Communities.** Louvain with sorted node order, coarsest level first.
  Reports keep the top `lines_per_field` causes and components, by count and
  by hours, and no split by site.
- **Broad questions.** `read_broad` detects them by cue words. It wrongly
  matches "main shaft" in q05, which is left in as an exercise.
- **Embedding model.** A text is the weighted sum of its word vectors, scaled
  to length 1. Starting vectors come from a hash. Words in
  `KNOWN_SYNONYMS` share most of a vector, standing in for what a pretrained
  model knows. Weights are inverse document frequency.
- **Training.** Multiple-negatives ranking loss with scale 20 and plain
  gradient descent. No batch repeats a positive. Hard negatives are the base
  model's closest documents with a different topic. `nested` applies the loss
  at 8, 16 and 48 values.
- **Versions.** `VectorIndex.search` raises `ValueError` when the query
  model's version differs from the index's version.
- **Scoring.** A question is complete when every evidence sentence is in the
  context, or the top totals match exactly. Results for `heldout.json` are
  reported, never tuned against.
- **Real model.** `real/finetune.py` uses the same pairs, negative rule and
  tests with Sentence Transformers. It is excluded from mypy and CI.

Headline numbers are locked in `tests/test_week44_graphrag.py`. Changing the
data, rules or settings changes them and the lesson tables.
