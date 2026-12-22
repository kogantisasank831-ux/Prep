# Week 39 lab: Self-RAG, corrective RAG and adaptive RAG

AskLarkspur answers front-desk questions for the fictional Larkspur
Ferries from a 22-passage staff handbook. Five pipelines answer the same
42 questions so you can see what each correction buys and what it costs:

| Pipeline | What it adds |
| --- | --- |
| `closed-book` | Nothing: the model answers from memory. |
| `naive` | Retrieve the top 4 passages and answer from them. |
| `crag` | Grade the passages; Correct, Ambiguous or Incorrect; refine to relevant sentences; search the web (allowlisted sites only) when the handbook falls short. |
| `self-rag` | Decide whether to retrieve; grade each passage (IsRel); one candidate per passage; check support (IsSup) and usefulness (IsUse); retry with a rewrite; abstain. |
| `adaptive` | Route each question to no retrieval, one step or two hops, run CRAG with a handbook retry, and check support before answering. |

The graders are deterministic rules, not model calls, so the lab runs
offline and in CI. `prompts.py` has the prompts you would give a model
instead. [`LOGIC.md`](LOGIC.md) states every rule and threshold.

## Run it

```shell
python -m labs.week_39.demo compare                  # tuning set: correct, abstained, wrong, calls, latency, cost
python -m labs.week_39.demo compare --set heldout    # the set written after tuning
python -m labs.week_39.demo trace q22 --pipeline adaptive
python -m labs.week_39.demo trace q26 --pipeline crag
python -m labs.week_39.demo ask "Do students get a discount on Larkspur fares?"
python -m labs.week_39.demo router
python -m labs.week_39.demo calibrate
python -m labs.week_39.demo smoke
python -m pytest tests/test_week39_advanced_rag.py tests/test_week39_assessment.py -q
```

## What you should see

Tuning set (32 questions; the rules were written against it):

| Pipeline | Correct | Abstained | Wrong | Model calls | Mean ms | p95 ms | $ / 1,000 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| closed-book | 4 | 0 | 28 | 1.0 | 1,100 | 1,100 | 4.80 |
| naive | 20 | 0 | 12 | 1.0 | 1,140 | 1,140 | 4.80 |
| crag | 24 | 0 | 8 | 8.3 | 2,245 | 2,940 | 14.15 |
| self-rag | 24 | 5 | 3 | 7.2 | 1,430 | 1,655 | 12.77 |
| adaptive | 32 | 0 | 0 | 8.7 | 2,295 | 3,595 | 14.70 |

Held-out set (10 questions, run once, not tuned against):

| Pipeline | Correct | Abstained | Wrong |
| --- | ---: | ---: | ---: |
| naive | 6 | 0 | 4 |
| crag | 7 | 0 | 3 |
| self-rag | 5 | 2 | 3 |
| adaptive | 9 | 0 | 1 |

Read the two tables together. 32 out of 32 is what you get when you write
the rules while looking at the questions; the held-out set is the honest
number. Adaptive's one held-out miss (`h03`, the surfboard) is a router
error: "surfboard" is not in the domain lexicon, so the question went to
the closed-book path and the model guessed.

## Exercises

1. Run `trace q08` for `naive`, `crag` and `self-rag`. Why does only the
   pipeline with a rewrite-and-retry find the bike passage, and why does
   CRAG go to the web instead?
2. Run `trace q30 --pipeline crag`, then `--pipeline adaptive`. CRAG
   decided "Incorrect" correctly. Why does it still answer?
3. Set `allowed_sites` to include `islandchat.example` and run
   `trace q26 --pipeline adaptive`, then `ask "Do students get a discount
   on Larkspur fares?"`. The support check passes both wrong answers. Why
   can a support check never catch a bad source?
4. Move the CRAG band to `lower = 0.5, upper = 0.8`. Correct answers stay
   the same in-sample; what happens to web searches and latency?
5. Add "surfboard" to `domain_terms`, rerun the held-out set, and explain
   why the fix is not a fix until you have a third set of questions.
6. Write five new questions of your own, label them, and add them to a new
   held-out file. Report all five pipelines on them.
7. Swap one grader for a real model call using `prompts.py`. Label 40
   (question, passage) pairs, measure its precision and recall at 0.3 and
   0.6, and compare with `demo calibrate`.

## Limits

- The graders and generator are rules that understand only the synonyms
  in `rag.toml`; real model graders are noisier, slower and better at
  paraphrase.
- The "web" is seven fixed pages; real search adds freshness, rate limits,
  cost and far more untrusted content.
- The router is a keyword list, not a trained classifier.
- Latency and price figures are an illustrative model, not measurements.
- The prompted Self-RAG here makes separate grader calls. The original
  Self-RAG model emits its reflection tokens while generating, so those
  checks cost far less there.
