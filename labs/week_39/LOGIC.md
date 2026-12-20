# Week 39 logic

The lab answers front-desk questions for AskLarkspur, a staff assistant at
the fictional Larkspur Ferries. Everything is offline and deterministic;
`rag.toml` drives every pipeline, grader and the cost model.

- **Data.** `data/handbook.json` holds 22 handbook passages (the internal
  index). `data/notices.json` holds 7 pages that stand in for web search:
  official notices, a council page, two forum posts (one carries a prompt
  injection) and a heritage page. `data/questions.json` is the tuning set
  (32 questions); `data/heldout.json` (10) was written after tuning and run
  once. Each question has a labelled route (`none`, `single`, `multi`),
  terms a correct answer must contain, terms it must not contain, gold
  passages and the answer a model gives with no retrieval (`closed_book`).
  A question with no answer terms and no gold passage is unanswerable: the
  only correct response is to abstain.
- **Retriever.** BM25 (k1 1.2, b 0.75) over title plus text, stopwords
  removed, a tiny suffix stemmer. It knows no synonyms, so "bicycle" misses
  the "Bikes" passage.
- **Graders** stand in for model calls (prompts in `prompts.py`). Terms are
  stemmed, stopwords dropped and `rag.toml` synonyms applied.
  `coverage(q, text)` is the IDF-weighted share of the question's terms the
  text contains; a term the corpus never uses gets the mean weight.
  `relevance` is coverage, halved when the passage misses the question's
  *focus*: its rarest term that is not a number or a generic verb, where a
  term no page uses is rarest of all. `support(claim, evidence)` is `full`
  when at least 90% of the claim's terms and every number appear in the
  evidence, `partial` at 50%, else `none`. `usefulness` is
  `1 + round(4 * coverage(question, answer))`.
- **Generator.** Extractive: it quotes the sentence with the highest
  coverage, with its source. Below `min_sentence_score` it has nothing to
  quote; with `fallback` it then answers from memory (the question's
  `closed_book` text) and still cites the top passage, which is how plain
  RAG produces cited but unsupported answers. Without `fallback` it
  returns nothing.
- **Naive.** Top 4 from the handbook, generate with fallback.
- **CRAG.** Top 4, grade each. Correct if any score >= upper (0.6),
  Incorrect if all < lower (0.3), else Ambiguous. Correct and Ambiguous
  keep passages >= lower. Incorrect and Ambiguous rewrite the question to
  its 3 rarest non-generic terms, search the web pages (top 3), drop sites
  not in `allowed_sites`, grade and keep those >= lower. Refinement splits
  kept passages into sentences and keeps those with coverage >= 0.3.
  Generate with fallback. Every strip and passage graded is a model call.
- **Self-RAG (prompted).** Retrieve only if a question term is in the
  domain lexicon. Top 4, IsRel each, keep >= 0.4. One candidate per kept
  passage, then IsSup and IsUse per candidate. Score = relevance + support
  value (1, 0.5, 0) + usefulness / 5. Accept only full support and
  usefulness >= 3; take the best. If none, rewrite the question in the
  corpus's words (synonyms applied) and retry once, then abstain. No web.
- **Adaptive.** A keyword classifier: no domain term means `none` (answer
  from memory, one call); the `multi_hop_pattern` ("ferry to Hallow Bay")
  means `multi`; otherwise `single`. `single` runs CRAG with two Self-RAG
  ideas added: if every passage scores below lower, retry the handbook with
  the synonym rewrite before going to the web; and after generating, check
  support and abstain unless it is `full`, with no fallback to memory.
  `multi` first asks which route serves the place, takes the route named in
  a sentence that also names the place, rewrites the question with that
  route and runs the `single` path on it. If no route is found it falls back
  to `single`.
- **Scoring.** Correct: not abstained, every answer term present, no wrong
  term present (case-insensitive). For an unanswerable question, correct
  means abstained. An abstention on an answerable question is a safe miss;
  everything else is wrong.
- **Cost model.** Each step adds its latency from `[costs]`; model calls in
  one step run in parallel, so a step of 6 grader calls adds one
  `grade_ms` but six `grade_tokens`. Retrieval and the classifier are not
  model calls. p95 is nearest rank.
- **Calibration.** Every (question, retrieved passage) pair for answerable
  handbook and multi-hop questions, labelled relevant when the passage is
  gold: 80 pairs, 24 relevant. The sweep reports precision and recall of
  `relevance >= t`. The band sweep reruns the adaptive pipeline with other
  (lower, upper) pairs.
