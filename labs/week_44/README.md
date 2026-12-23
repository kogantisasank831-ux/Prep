# Week 44 lab: GraphRAG and embedding tuning

AskMarram answers engineers' questions about the fictional Marram Wind from 55
short documents. Some answers are spread over several documents. Others are
asked in technicians' slang that no document uses. The lab builds a knowledge
graph for the first problem, tunes an embedding model for the second, and
compares six pipelines on the same questions:

| Pipeline | What it does |
| --- | --- |
| `vector` | The four closest documents. |
| `graph` | Links the question to entities, walks to the kind of thing asked for, returns source sentences. |
| `both` | Graph and vector evidence together. |
| `reports` | Adds up community reports, for questions about the whole collection. |
| `table` | Counts rows extracted from the incident reports. |
| `routed` | Counts to the table, relationships to `both`, the rest to `vector`. |

Sentence patterns stand in for the language model that extracts a graph, and a
48-value word-vector model stands in for the embedding model, so the lab runs
offline and in CI. [`LOGIC.md`](LOGIC.md) states every rule.

## Run it

```shell
python -m labs.week_44.demo index                    # sizes, and model calls a real index needs
python -m labs.week_44.demo resolve                  # three rules for merging names
python -m labs.week_44.demo ontology                 # check new facts against a rulebook
python -m labs.week_44.demo ask q08 --pipeline graph # four-site path from one supplier
python -m labs.week_44.demo ask q13 --pipeline graph --model base   # slang not linked
python -m labs.week_44.demo ask q13 --pipeline graph                # linked after tuning
python -m labs.week_44.demo compare
python -m labs.week_44.demo compare --set heldout
python -m labs.week_44.demo tune                     # about 10 seconds
python -m labs.week_44.demo sweep                    # learning rate, on dev pairs
python -m labs.week_44.demo dimensions               # shorter vectors
python -m labs.week_44.demo mixed                    # new query model, old index
python -m labs.week_44.demo update                   # reports made stale by one document
python -m labs.week_44.demo access                   # a restricted fact inside an edge
python -m labs.week_44.demo smoke
python -m pytest tests/test_week44_graphrag.py tests/test_week44_assessment.py -q
```

Nothing needs installing beyond the repository's requirements.

## What you should see

Questions with **all** the evidence they need in the context. For broad
questions, the exact totals:

| Pipeline | Tuning set, base model | Tuning set, tuned model | Held-out set, tuned model |
| --- | ---: | ---: | ---: |
| vector | 5 of 19 | 8 of 19 | 5 of 11 |
| graph | 9 | 13 | 6 |
| both | 11 | 15 | 8 |
| reports | 3 | 3 | 2 |
| table | 4 | 4 | 2 |
| routed | 14 | 18 | 10 |

MRR on 40 test queries. Trained rows are the mean of five seeds:

| Retriever | Taught slang | Untaught slang | Plain |
| --- | ---: | ---: | ---: |
| BM25 | 0.18 | 0.35 | 0.91 |
| Base | 0.06 | 0.08 | 0.76 |
| Base + glossary | 0.72 | 0.08 | 0.76 |
| Tuned | 0.92 | 0.11 | 0.80 |
| Tuned + hard negatives | 0.95 | 0.13 | 0.81 |

## The ontology example

`ontology.toml` lists the allowed types and links. `demo ontology` checks that
the lab's 120 relationships follow it, then checks the six facts in
`data/proposed_facts.json`: two are added, one is already known, two are
rejected and one needs review. It also asks who makes each *wear part*, a
phrase that no document uses. The six facts are written by hand to look like
model output. The pipelines above do not use the ontology.

## Tune a real embedding model

This is optional and runs on a CPU. It downloads all-MiniLM-L6-v2 (about 90 MB)
from Hugging Face. Use a separate environment:

```shell
python -m venv .venv-w44
. .venv-w44/bin/activate            # Windows: .venv-w44\Scripts\activate
python -m pip install -r labs/week_44/real/requirements.txt
python -m labs.week_44.real.finetune --out runs/w44
python -m labs.week_44.real.finetune --out runs/w44-short --nested 384 128 64
```

Result on 2026-12-22, about 25 seconds of training on a four-core CPU:

| all-MiniLM-L6-v2, MRR | Taught slang | Untaught slang | Plain |
| --- | ---: | ---: | ---: |
| As downloaded | 0.19 | 0.12 | 1.00 |
| Tuned | 0.97 | 0.11 | 1.00 |

Your numbers may differ slightly with other library versions.

## Exercises

1. Run `ask q05`. Which word sent it to the wrong pipeline? Fix the router.
2. Run `ask q19 --pipeline reports`. Why is seal wear 4 and not 2?
3. Make `Graph.paths` keep every shortest path to a node. Which held-out
   question becomes complete?
4. Add three training queries for each untaught slang word and rerun `tune`.
5. Set `extra_hops = 3` in `graphrag.toml`. What happens to the word count?
6. Remove the alias for *Northline*. Which answers change?
7. Add a type, a link and a proposed fact of your own to the ontology.

## Limits

- The patterns fit these documents exactly. A model reading messy text will
  miss and invent relationships.
- "Complete" means the evidence was retrieved, not that an answer was right.
- The broad questions are all counts, which favours the table.
- The question sets are small and written by the lab's author. The held-out
  set was written before the pipelines first ran and is not tuned against.
