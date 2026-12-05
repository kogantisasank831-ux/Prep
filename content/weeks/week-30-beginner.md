---
layout: week
week: 30
phase: 7
status: approved
version: 1.1.0
last_reviewed: 2026-12-04
estimated_hours: 8
permalink: /weeks/week-30/beginner/
title: "Estimate serving needs and finish the experiment report"
description: Learn quantisation, weight and KV memory with worked numbers, throughput, latency, package versions and the final report sections.
summary: A model is ready to discuss only when its files, measurements, failures and comparison are traceable.
kicker_primary: Beginner path
kicker_secondary: From model file to measured, documented experiment
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-30/
---

## From “it works on my laptop” to “we can run it”

Your fine-tuned extractor passed its tests. Before anyone relies on it, three
questions need answers:

1. How much GPU memory does it need, and how many users can it serve at once?
2. If a new version misbehaves, can we switch back quickly?
3. Could someone else repeat this experiment from your notes?

This week answers each one and finishes Phase 7 with a written report.

## Know the main serving terms

- **Quantisation:** storing weights with fewer bits, such as 8 or 4.
- **Weight memory:** parameter count multiplied by bytes per weight.
- **KV cache:** per-request memory for attention history; it grows with context
  and concurrency.
- **Throughput:** completed requests or generated tokens per second.
- **TTFT:** time until the first output token.
- **End-to-end latency:** time until the usable response finishes.
- **Batching:** processing compatible requests together.

The [production route]({{ '/weeks/week-30/' | relative_url }}) adds capacity
headroom, realistic load profiles and packaging controls. The [assessment]({{ '/assessments/week-30/' | relative_url }})
tests the complete handoff.

## Work out weight memory

Each parameter is a number. At 16 bits it takes 2 bytes; at 4 bits about half a
byte.

| Model size | 16-bit | 4-bit (roughly) |
| --- | --- | --- |
| 0.6 billion | about 1.1 GiB | about 0.3 GiB |
| 8 billion | about 15 GiB | about 4.2 GiB |

So quantisation can make a big model fit on a smaller GPU. But fewer bits can
also mean slightly worse answers, so always rerun your Week 29 tests on the
quantised model.

## Do not count weight memory alone

Model weights share the GPU with KV cache, activations, temporary runtime memory
and fragmentation. A 4-bit estimate is only a first calculation. Keep safety
headroom and test the actual runtime. More concurrent long requests need more KV
memory.

### What the KV cache is

When a model writes an answer, it keeps notes about every token it has already
read so it does not reprocess them for each new word. Those notes are the **KV
cache**. Every active request has its own, and it grows with the length of the
text.

For our 0.6 B model the notes take about 112 KiB per token. A request with
4,096 tokens of context needs about 448 MiB of notes. Ten such requests at once
need about 4.4 GiB—four times the model's own weights.

### A worked example

An 8 B model on a 24 GB card (about 22.4 GiB usable), allowing up to 8,192
tokens per request, where each full request needs about 1.1 GiB of KV cache:

| | 16-bit weights | 4-bit weights |
| --- | --- | --- |
| Weights | 14.9 GiB | 4.2 GiB |
| Runtime and safety room | 4.2 GiB | 4.2 GiB |
| Left for KV cache | 3.2 GiB | 13.9 GiB |
| Full-length requests at once | 2 | 12 |

Making the weights smaller left room for six times as many long requests. Most
real requests are much shorter than the maximum, so a good server fits many
more—but this worst case tells you what limits to set.

**Check yourself:** Someone asks to allow 32,000-token requests. What happens
in the 16-bit column? Each request would need about 4.5 GiB, more than the 3.2
GiB available, so not even one full-length request fits.

## Measure speed from the user's view

Record throughput, TTFT and full latency together. A large batch may generate
more tokens each second but make one user wait longer. Test several input and
output lengths and concurrency levels, then report p50 and slow-tail values.

A supermarket comparison: opening one giant checkout that serves ten customers
at once moves more people per hour, but each person might wait longer to start.
You need both numbers to know if shoppers are happy.

The usual pattern under rising load: throughput climbs, then levels off when
the GPU is full; after that, waiting times shoot up. The useful number is the
highest load at which waiting times are still acceptable.

## Serve the model

A popular open-source server called **vLLM** runs models efficiently on GPUs
and offers the same kind of web API as hosted providers. With a GPU:

~~~shell
python labs/real_training/merge_adapter.py --adapter runs/sft-lora/final --out runs/sft-merged
vllm serve runs/sft-merged --served-model-name sft --max-model-len 1024
~~~

Then run the Week 29 test through the server:

~~~shell
python labs/real_training/evaluate_extraction.py --endpoint http://localhost:8000/v1 --served-name sft --prompt trained --out runs/eval/served.jsonl
~~~

The served score should match your earlier score. If it does not, something
about the format or settings changed on the way to serving.

## Package exact versions

Save the model revision, tokenizer and chat template, adapter, quantisation,
runtime version, settings and checksums. Load them in a clean environment and
run known examples. Keep a rollback package.

A **checksum** is a fingerprint of a file. If even one byte changes, the
fingerprint changes. The merge script writes a `package.json` with a
fingerprint for every file, so anyone can confirm they have exactly the
version you tested.

## Complete the report

Include:

1. objective;
2. dataset and permission;
3. training configuration;
4. compute used;
5. loss curve;
6. evaluation;
7. failures;
8. cost;
9. comparison with RAG; and
10. lessons learned.

Add the package manifest and serving measurements. A failed experiment is still
valuable when the report explains why.

Tips for each section:

- **Failures:** list runs that crashed or got worse, and why. Leaving them out
  makes the final result look easier than it was.
- **Cost:** even if you spent no money, report GPU hours used.
- **Comparison with RAG:** say which approach won which kind of question.
- **Lessons learned:** include what the synthetic data could not show you.

## Run the example

~~~shell
python -m labs.week_30.demo capacity
python -m labs.week_30.demo smoke
python -m pytest tests/test_week30_serving.py -q
~~~

Check the estimated weight and KV memory, requested versus possible concurrency,
measured synthetic latency and the report warnings. No real model server or GPU
is used by this lab.

## Completion checklist

- Explain why 4-bit weights do not equal total GPU memory.
- Explain what the KV cache is and why it grows with context.
- Work out how many full-length requests fit on a GPU.
- Measure throughput and user latency together.
- Test realistic request lengths and concurrency.
- Pin every model/package/runtime version.
- Test clean loading and rollback.
- Complete all ten report sections and include failures.
- Compare the result with prompting and RAG before recommending deployment.
