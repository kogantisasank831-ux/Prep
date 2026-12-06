# Week 32 logic

The lab runs one LLMOps loop offline: version prompts, build a golden set,
evaluate retriever and generator separately, log every run, measure noise,
then gate a challenger against the champion.

- Prompt versions are immutable. Labels (`production`, `staging`) are pointers
  that move. `latest` is reserved and always means the newest version.
  Compiling a prompt fails on missing or unexpected variables.
- Golden candidates are synthetic until reviewed. Curation rejects unknown
  sources, evidence not in the source, short questions, normalised duplicates
  and answers that appear in another document when the question names nothing
  distinctive about its source. `evaluate` refuses unreviewed cases.
- Retriever metrics: hit rate, MRR by source document, context recall of the
  reference answer's tokens. Generator metrics: correctness (reference tokens
  in the answer) and faithfulness (answer tokens in the retrieved context).
  These are lexical proxies for judge metrics. Each case is classified by the
  first stage that lost the answer: guarded, retrieval miss, unfaithful,
  incomplete, or passed.
- `ScriptedModel` is a deterministic stand-in for an LLM. It follows two
  prompt instructions (cite the source id; say "I do not know") and, when
  temperature is above zero, sometimes picks the runner-up sentence. The
  same seed, prompt and temperature always give the same answer.
- Noise is the sample standard deviation of a metric over repeated runs with
  the same dataset and prompt fingerprints. The regression gate allows a drop
  of `max(k * stdev, 0.01)` below the champion mean, then applies hard floors.
  The promotion gate requires the challenger's primary mean to exceed the
  champion's by `max(min_gain, k * pooled stdev)`, guard metrics not to
  regress, and at most `max_losses` previously passing cases to fail.
- Only a challenger that passes both gates moves the `production` label.
- Every adapter to an external service (Langfuse, DeepEval, MLflow, Chroma,
  Guardrails AI) is optional and imported lazily. Credentials come only from
  environment variables. Tests and CI use local implementations.
- The AWS files are templates. Nothing in CI calls AWS.
