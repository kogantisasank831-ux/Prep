---
layout: week
week: 32
phase: 8
status: approved
version: 1.1.0
last_reviewed: 2026-12-20
estimated_hours: 10
permalink: /weeks/week-32/
title: "Operate an LLM application: versions, evals, gates and monitoring"
description: Version prompts, curate a golden dataset, track experiments, gate changes in CI with noise-aware thresholds, deploy a container to AWS and monitor the service and its host.
summary: An LLM application is production-ready when every change is versioned, measured against a reviewed dataset, gated on evidence that beats run-to-run noise, deployed reproducibly and watched after release.
kicker_primary: LLMOps
kicker_secondary: Langfuse, DeepEval, MLflow, GitHub Actions, AWS, Prometheus and Grafana
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-32/beginner/
---

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>list what can change an LLM application’s behaviour, including changes outside the repository;</li>
<li>keep one validated configuration and treat prompts as immutable versions with movable labels;</li>
<li>build a defensible golden dataset and score retriever and generator separately;</li>
<li>track runs as experiments and set regression thresholds from measured noise;</li>
<li>separate regression from promotion gates and run both in CI; and</li>
<li>package once, deploy by digest, and close the loop with monitoring and online evaluation.</li>
</ul>
</div>

## Before you start

This route assumes you have built and evaluated a RAG service: chunking and
retrieval (Weeks 5 to 8), retriever and answer metrics with an LLM judge
([Week 9]({{ '/weeks/week-09/' | relative_url }})), tracing
([Week 10]({{ '/weeks/week-10/' | relative_url }})) and a FastAPI service in
Docker ([Week 12]({{ '/weeks/week-12/' | relative_url }})). If prompts as
artefacts, golden datasets or experiment tracking are new, start with the
[beginner version]({{ '/weeks/week-32/beginner/' | relative_url }}).

This week does not reteach those topics. It joins them into one operating
loop and adds the tools that were missing from earlier weeks: Langfuse for
prompt management and tracing, DeepEval for synthetic golden data and judge
metrics, MLflow for experiment tracking, GitHub Actions for evaluation gates,
Amazon ECR, EC2 and CodeDeploy for delivery, Chroma as a vector store,
Streamlit as a front end, and Prometheus, Node Exporter and Grafana for
infrastructure monitoring. Guardrails get a short section only, because
[Week 31]({{ '/weeks/week-31/' | relative_url }}) covers threat modelling and
guard models in depth.

The [Week 32 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_32)
runs the whole loop offline with the repository's normal dependencies. Every
external service sits behind an optional adapter. The
[Week 32 assessment]({{ '/assessments/week-32/' | relative_url }}) draws ten
balanced questions from a bank of 100.

| Time | Focus | Evidence to keep |
| --- | --- | --- |
| Hour 1 | Map the lifecycle and the change types | a list of what can change a result |
| Hour 2 | Version prompts with labels | a prompt fingerprint on every run |
| Hour 3 | Build and curate a golden set | a reviewed, fingerprinted dataset |
| Hour 4 | Evaluate retriever and generator separately | per-case failure stages |
| Hour 5 | Track experiments | params, metrics, tags and artefacts per run |
| Hour 6 | Measure noise and set thresholds | mean and spread from repeated runs |
| Hour 7 | Gate changes in CI | a failing gate that blocks a pull request |
| Hour 8 | Serve, containerise and deploy | an immutable image digest and a health-checked rollout |
| Hour 9 | Monitor the service and the host | a dashboard and three alert rules |
| Hour 10 | Close the loop from production | one production failure turned into a golden case |

## What LLMOps adds to MLOps

MLOps grew up around models you train: data versioning, training pipelines,
model registries and drift on numeric features. Most LLM applications do not
train anything. They change in other ways, and those changes need the same
discipline.

| Change | Example | Why it is risky |
| --- | --- | --- |
| Prompt | add a citation rule | a one-line edit can change every answer |
| Model | switch provider or version | behaviour shifts with no code diff |
| Retrieval | new chunk size, top k, embedding model | answers lose evidence silently |
| Knowledge base | policy document updated | yesterday's correct answer is now wrong |
| Decoding | temperature, max tokens | changes both quality and its variance |
| Guard rules | new blocked pattern | false refusals rise |
| Code and infrastructure | dependency upgrade, new instance type | latency and cost move |

Three properties make this harder than classic ML:

1. **Outputs are open text.** There is rarely one correct string, so
   evaluation needs references, rubrics and often a judge model.
2. **Outputs vary between identical runs.** Sampling, provider-side batching
   and judge variance mean the same configuration scores differently each
   time. A gate that ignores this is either flaky or blind.
3. **Many behaviour changes happen outside the repository.** A prompt edited
   in a web console or a provider model update never shows up in `git diff`.

The operating loop is therefore: version every input that can change a result,
evaluate each candidate on a reviewed dataset, record the run, compare it to
the current production version with thresholds based on measured noise,
release only what passes, and watch production to find the next failures.

<figure class="lesson-figure">
{% include figures/week-32/ops-loop.svg %}
<figcaption><strong>Figure 1.</strong> Version, evaluate, record, gate, release, watch, and feed what you find back in.</figcaption>
</figure>

## Keep one configuration, validated once

Before tooling, decide where the knobs live. The lab keeps every experiment in
one file, `labs/week_32/experiments.toml`, and validates it with a strict
Pydantic model before any work starts:

```toml
[experiments.champion]
prompt_name = "rag-answer"
prompt_label = "production"
top_k = 1
temperature = 0.7

[experiments.challenger-greedy]
prompt_name = "rag-answer"
prompt_label = "staging"
top_k = 2
temperature = 0.0
```

`ExperimentConfig` forbids unknown keys, so a typo such as `topk = 3` fails
loudly instead of silently running with the default. YAML works the same way
(`yaml.safe_load` then `model_validate`); TOML is used here because Python
reads it natively. Secrets never go in this file. They come from environment
variables or a secret manager at run time.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Someone writes <code>topk = 3</code> instead of <code>top_k = 3</code> in the experiment file. What should happen?</legend>
<label class="lesson-check-option"><input type="radio" name="w32-q1" value="0"><span>The default top k is used.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w32-q1" value="1"><span>Validation fails loudly because unknown keys are forbidden.</span></label>
<label class="lesson-check-option"><input type="radio" name="w32-q1" value="2"><span>A warning is logged.</span></label>
<label class="lesson-check-option"><input type="radio" name="w32-q1" value="3"><span>Both keys are accepted.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Strict config models stop typos from silently running a different experiment.</p>
</details>
</div>

## Treat prompts as versioned artefacts

A prompt is code that a model executes. It needs history, review and a way to
roll back. Two designs are common:

- **Prompts in the repository.** Every change goes through a pull request and
  CI. Simple and auditable, but a prompt fix needs a deploy.
- **Prompts in a prompt-management service.** Each save creates an immutable
  version; labels such as `production` and `staging` point at versions and can
  move without a deploy. The application fetches by label at run time.

Langfuse is a widely used open-source option for the second design. Its Python
SDK creates a version and fetches by label:

```python
from langfuse import get_client

langfuse = get_client()  # reads LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_BASE_URL

langfuse.create_prompt(
    name="rag-answer",
    type="text",
    prompt="Use only the numbered context. Cite the source id.\n{{context}}\nQuestion: {{question}}",
    labels=["staging"],
    commit_message="add citation rule",
)

prompt = langfuse.get_prompt("rag-answer", label="production", cache_ttl_seconds=60)
text = prompt.compile(context=context, question=question)
```

Four rules make either design safe:

1. **Versions are immutable.** Editing creates version n + 1. Never change a
   version in place, or past runs stop being reproducible.
2. **Labels move, versions do not.** Promotion is "point `production` at
   version 2". Rollback is "point it back at version 1".
3. **Every run records the prompt fingerprint**, not just the name. The lab
   hashes name and template with SHA-256 so two runs with the same label but
   different text are never confused.
4. **The application survives the prompt service being down.** The SDK keeps
   a client-side cache, and the lab's `LangfusePromptSource` falls back to a
   bundled copy and logs that it did. Decide in advance whether a stale prompt
   is acceptable for your product.

<figure class="lesson-figure">
{% include figures/week-32/prompt-labels.svg %}
<figcaption><strong>Figure 2.</strong> Never edit a version in place, or past runs stop being reproducible.</figcaption>
</figure>

The lab's `compile_prompt` refuses missing or unexpected variables. A template
that silently renders `{{context}}` as an empty string is one of the most
common causes of a sudden quality drop.

**Linking prompts to traces.** Langfuse can attach the prompt object to a
generation span, so you can filter production traces by prompt version and
compare their scores. [Week 10]({{ '/weeks/week-10/' | relative_url }}) used
LangSmith for the same job. The concepts carry over: one trace per request,
nested spans per step, and version metadata on every span.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A template silently renders <code>{{context}}</code> as an empty string. Why is that dangerous?</legend>
<label class="lesson-check-option"><input type="radio" name="w32-q2" value="0"><span>It isn’t; the model still answers.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w32-q2" value="1"><span>It is a common cause of a sudden quality drop with no error; compilation should refuse missing variables.</span></label>
<label class="lesson-check-option"><input type="radio" name="w32-q2" value="2"><span>It increases cost.</span></label>
<label class="lesson-check-option"><input type="radio" name="w32-q2" value="3"><span>It breaks tracing.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The lab’s compile_prompt refuses missing or unexpected variables for this reason.</p>
</details>
</div>

## Build a golden dataset you can defend

A golden dataset is a fixed, reviewed set of inputs with reference answers and
the evidence that supports them. Every offline score depends on it, so its
quality caps the quality of every decision you make with it.

### What each case needs

| Field | Why |
| --- | --- |
| question | the input exactly as the system receives it |
| reference answer | what a correct answer must contain |
| source and evidence | lets you score retrieval and check the reference is grounded |
| origin | synthetic, human-written or sampled from production |
| review status | only `approved` cases count |
| tags | slices such as paraphrase, multi-hop, out-of-scope |

The lab's `GoldenCase` refuses a reference answer that does not appear in its
evidence. That one rule catches a large share of bad synthetic cases.

### Generating candidates

Writing hundreds of cases by hand is slow. Synthetic generation asks a model
to read your documents and propose question, answer and context triples.
DeepEval's synthesizer does this from files:

```python
from deepeval.synthesizer import Synthesizer

synthesizer = Synthesizer()  # uses a judge/generator model you configure
goldens = synthesizer.generate_goldens_from_docs(
    document_paths=["policies/payment-terms.md", "policies/returns.md"],
    include_expected_output=True,
)
synthesizer.save_as(file_type="json", directory="./candidates")
```

The lab cannot call a model in CI, so `synthesize_candidates` uses a rule:
each sentence that states a quantity becomes a "how many" question. That
produces ten candidates from six documents. `from_deepeval_goldens` converts
real DeepEval output into the same `GoldenCase` shape, skipping any golden
whose expected output is not found in its context.

### Curating before review

Synthetic candidates are drafts. Run mechanical checks first so reviewers only
read plausible cases. `curate` rejects, with a reason:

- an unknown source document;
- evidence that is not actually in the source (the model paraphrased or invented it);
- questions too short to be meaningful;
- normalised duplicates;
- **ambiguous answers**: the reference appears in another document and the
  question names nothing distinctive about its source. "Within how many days
  is it done?" with the answer "30 days" matches both the returns policy and
  the travel-expense policy, so a correct system could legitimately answer
  either.

On the lab's own 18 candidates nothing is rejected; the unit tests feed
deliberately bad candidates to show each rule firing. Then a person reviews
what is left. `review` records approve or reject per
case, and `evaluate` refuses to run on anything still pending. Keep the
reviewer's decision with the case, so you can tell later which cases nobody
checked.

### Covering what synthesis misses

Generated questions echo the document's wording, which makes retrieval look
easier than it is. The lab adds eight human-written cases. They paraphrase
("How long does it take to set up a new vendor?" for an onboarding policy that
never says "vendor"), and one of them uses a synonym the corpus never uses
("framework agreement" for "framework contract"). Those two are the cases the
champion's retriever misses. A useful golden set mixes:

- synthetic cases for breadth;
- human paraphrases and synonyms for realism;
- known-hard and adversarial cases;
- cases sampled from production failures, added after review.

### Versioning and splits

The dataset fingerprint is a hash over the sorted, serialised cases, so the
same content always gives the same identity and any edit changes it. Record it
on every run. If two runs have different dataset fingerprints, their scores
are not comparable.

If you tune prompts or retrieval against the golden set, you will overfit to
it. Keep a held-out slice that you only score at promotion time, and refresh
the set as the product changes.

## Evaluate the retriever and the generator separately

[Week 9]({{ '/weeks/week-09/' | relative_url }}) covered the metrics and the
judge rubric in depth. The operational point is that a single end-to-end score
cannot tell you what to fix. The lab scores each case twice:

| Stage | Metric in the lab | Judge-based equivalent (DeepEval names) |
| --- | --- | --- |
| Retriever | MRR by source document (rank-aware) | close to ContextualPrecisionMetric |
| Retriever | hit rate | no direct judge equivalent; a simple coverage check |
| Retriever | context recall: share of reference tokens in retrieved text | ContextualRecallMetric |
| Generator | correctness: share of reference tokens in the answer | GEval with a correctness rubric |
| Generator | faithfulness: share of answer tokens found in the context | FaithfulnessMetric |
| Generator | answer relevance | AnswerRelevancyMetric |

The lab's metrics are lexical proxies so they run deterministically in CI.
They are cheaper and easier to fool than judge metrics. For a real system,
`deepeval_test_cases` builds `LLMTestCase` objects from the same pipeline
output, which you score with the judge-based metrics.

Each case is then classified by the **first stage that lost the answer**:

1. `guarded`: a guard blocked it;
2. `retrieval_miss`: the source document was not retrieved;
3. `unfaithful_answer`: the answer contains material not in the context;
4. `incomplete_answer`: the answer is grounded but misses the reference;
5. `passed`.

The champion run reads like this:

```text
hit_rate 0.889   mrr 0.889   context_recall 0.907
correctness 0.778   faithfulness 1.000   citation_rate 0.000
retrieval_miss:    hum-7, hum-8
incomplete_answer: syn-returns-0, hum-3
```

<figure class="lesson-figure">
{% include figures/week-32/first-loss.svg %}
<figcaption><strong>Figure 3.</strong> Champion run from the lab: the classification says what to fix.</figcaption>
</figure>

That is actionable. `hum-7` and `hum-8` need retrieval work (more candidates,
hybrid search from [Week 7]({{ '/weeks/week-07/' | relative_url }}), or
synonyms). `hum-3` retrieved the right chunk but the model picked the wrong
sentence, which is a prompt or model problem. A single "77.8 percent correct"
would have hidden both.

### Custom criteria

Generic metrics rarely capture what your users care about. Write one or two
criteria for your use case and track them like any other metric. The lab adds
`citation_rate` (does the answer name its source in brackets?) and shows how
to pass more:

```python
evaluate(pipeline, cases, criteria={
    "short_answer": lambda case, answer: len(answer.text.split()) < 15,
})
```

With a judge model, a rubric-based metric such as DeepEval's `GEval` does the
same for criteria that code cannot check, such as tone or whether a refusal
explains what the user can do next. Test any judge against a small
human-labelled set before trusting it.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend><code>hum-3</code> retrieved the right chunk but the answer picked the wrong sentence. What kind of fix does it need?</legend>
<label class="lesson-check-option"><input type="radio" name="w32-q3" value="0"><span>Retrieval work.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w32-q3" value="1"><span>Prompt or model work.</span></label>
<label class="lesson-check-option"><input type="radio" name="w32-q3" value="2"><span>More data in the index.</span></label>
<label class="lesson-check-option"><input type="radio" name="w32-q3" value="3"><span>A new guard.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> It is an incomplete_answer, not a retrieval_miss.</p>
</details>
</div>

## Track every run as an experiment

Every change is an experiment: a hypothesis ("citations and more context will
raise correctness"), a configuration and a measured result. Without a record,
teams re-run the same ideas and cannot explain why production changed.

Record four things per run:

| Kind | Examples |
| --- | --- |
| Parameters | prompt label, top k, chunk size, temperature, model id |
| Metrics | every aggregate score |
| Tags | dataset fingerprint, prompt fingerprint, git commit, seed |
| Artefacts | per-case results, the config file, failing examples |

The lab's `LocalTracker` writes one folder per run. `MLflowTracker` logs the
same record to MLflow:

```python
import mlflow

mlflow.set_tracking_uri("sqlite:///mlflow.db")   # or a server URL
mlflow.set_experiment("challenger-greedy")
with mlflow.start_run():
    mlflow.log_params({"top_k": 2, "temperature": 0.0, "prompt_label": "staging"})
    mlflow.log_metrics({"correctness": 0.889, "hit_rate": 0.944})
    mlflow.set_tags({"dataset_fingerprint": dataset_fp, "git_commit": sha})
    mlflow.log_dict({"cases": cases}, "cases.json")
```

Two practical notes from building the lab:

- Recent MLflow releases put the plain-file `./mlruns` store into maintenance
  mode. The version used to build this lab (3.18) raised an error for a
  `file:` tracking URI unless `MLFLOW_ALLOW_FILE_STORE=true` was set. Use a database URI such as
  `sqlite:///mlflow.db` locally, or a tracking server.
- To share runs across a team without running a server, point
  `MLFLOW_TRACKING_URI` at a hosted MLflow such as DagsHub and supply its
  credentials through `MLFLOW_TRACKING_USERNAME` and
  `MLFLOW_TRACKING_PASSWORD` environment variables. Never commit them.

MLflow 3 also has GenAI tracing and evaluation features that overlap with
Langfuse. Pick one system as the source of truth for traces and one for
experiment records, and link them with shared ids, rather than splitting the
same data across both.

`tracking.compare` turns runs into a sorted table. The decision itself should
not be "pick the top row". That is the next section.

## Measure noise before you set a threshold

Run the champion five times with the same dataset, prompt and configuration,
changing only the sampling seed:

```text
correctness by run: 0.722  0.722  0.833  0.694  0.778
mean 0.750   sample standard deviation 0.056
```

With 18 cases, one answer flipping moves correctness by about 0.056. A fixed
rule such as "fail if correctness drops below 0.75" would fail three of the
champion's own five runs. A rule such as "fail if correctness drops by more than
0.2" would let most real regressions through.

<figure class="lesson-figure">
{% include figures/week-32/noise-threshold.svg %}
<figcaption><strong>Figure 4.</strong> Five runs of the same champion, changing only the seed.</figcaption>
</figure>

Measure the spread, then set the tolerance from it. In the lab:

```text
allowed drop      = max(k * stdev, 0.01)          with k = 2
regression floor  = champion mean - allowed drop
```

So the regression threshold for correctness is 0.750 - 2 × 0.056 = 0.639. A
challenger scoring below that has almost certainly regressed. The 0.01 minimum
stops a metric with zero measured noise (faithfulness here is always 1.0) from
failing on rounding.

How many repeats? Enough that the standard deviation itself is stable. Five is
a minimum for a teaching set. Larger datasets reduce the noise per run, which
is often cheaper than more repeats. If the judge is a model, its variance is
part of the noise, so repeat the judging too.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>With 18 cases, why does one answer flipping matter so much?</legend>
<label class="lesson-check-option"><input type="radio" name="w32-q4" value="0"><span>It doesn’t.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w32-q4" value="1"><span>It moves correctness by about 0.056, the same size as the measured noise.</span></label>
<label class="lesson-check-option"><input type="radio" name="w32-q4" value="2"><span>It changes the prompt.</span></label>
<label class="lesson-check-option"><input type="radio" name="w32-q4" value="3"><span>It resets the seed.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Larger datasets reduce per-run noise, often more cheaply than more repeats.</p>
</details>
</div>

## Regression and promotion are different gates

| Gate | Question | Fails when |
| --- | --- | --- |
| Regression | Did this change make anything worse? | any tracked metric drops below its noise-based floor, or a hard floor |
| Promotion | Is the challenger clearly better than the champion? | the primary gain does not beat noise, a guard metric drops, or too many passing cases now fail |

Every change must pass regression. Only a change meant to replace production
must pass promotion. Refactors and dependency bumps need "no worse", not
"better".

The lab's promotion rule:

```text
pooled stdev = sqrt((champion stdev² + challenger stdev²) / 2)
required     = champion mean + max(min_gain, k * pooled stdev)
```

plus guard metrics (faithfulness and hit rate must not regress) and a
**paired comparison**: on the same cases, count cases the challenger newly
passes (wins) and newly fails (losses). A challenger that fixes three cases
but breaks two others may raise the mean while hurting real users.

<figure class="lesson-figure">
{% include figures/week-32/two-gates.svg %}
<figcaption><strong>Figure 5.</strong> Refactors need “no worse”; replacements need “clearly better”.</figcaption>
</figure>

The lab runs two challengers against the same champion.

**`challenger-wide`** adds the citation prompt and raises top k to 3 at the
same temperature:

```text
correctness mean 0.763 vs required 0.871   -> promotion FAILS
regression gate passes (nothing got worse)
```

More context fixed one retrieval miss, but the extra sentences gave the
sampled model more chances to pick the wrong one. The mean moved by less than
the noise. Merging this would be a coin flip presented as an improvement.

**`challenger-greedy`** uses the citation prompt, top k 2 and greedy decoding:

```text
correctness mean 0.889 vs required 0.829   -> promotion PASSES
hit_rate 0.944, faithfulness 1.000, losses 0  -> guards hold
production label moves from version 1 to version 2
```

Greedy decoding in the lab is perfectly repeatable. Real providers are not
fully deterministic even at temperature 0, so always measure the challenger's
noise rather than assuming zero.

These are written as functions, so they run in pytest and in CI. That is the
champion and challenger pattern as code: the decision rule is reviewed once
and applied the same way every time.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A challenger fixes three cases and breaks two others, raising the mean. What does the paired comparison add?</legend>
<label class="lesson-check-option"><input type="radio" name="w32-q5" value="0"><span>Nothing beyond the mean.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w32-q5" value="1"><span>It shows the two new failures, which may hurt real users even as the mean rises.</span></label>
<label class="lesson-check-option"><input type="radio" name="w32-q5" value="2"><span>It raises the threshold.</span></label>
<label class="lesson-check-option"><input type="radio" name="w32-q5" value="3"><span>It removes noise.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Wins and losses on the same cases reveal trade-offs the mean hides.</p>
</details>
</div>

## Run the gates in CI

Continuous integration runs your checks on every pull request, so nothing
reaches the main branch without evidence. For an LLM application, CI has two
layers:

1. **Fast deterministic tests** on every change: unit tests, prompt variable
   checks, schema validation, guard rules, configuration loading.
2. **Evaluation gates** when anything that can change a result changes:
   prompts, retrieval code, configuration, model ids, dependencies.

The lab's CLI exits with code 1 when either gate fails, which is all a CI
system needs:

```shell
python -m labs.week_32.demo gate --challenger challenger-wide    # exit 1
python -m labs.week_32.demo gate --challenger challenger-greedy  # exit 0
```

This repository's own workflow already runs the Week 32 smoke command on every
pull request. A standalone template for your projects is in
`labs/week_32/deploy/github/llmops-eval.yml`. Its important parts:

```yaml
on:
  pull_request:
    paths: ["labs/week_32/**", "requirements*.txt"]
permissions:
  contents: read
jobs:
  test-and-gate:
    steps:
      - run: python -m pytest tests/test_week32_llmops.py -q
      - run: python -m labs.week_32.demo gate --challenger "$CHALLENGER" --tracking-dir eval-runs
      - uses: actions/upload-artifact@v4
        if: always()
        with: {name: eval-runs, path: eval-runs/}
```

Design choices worth defending in an interview:

- **Path filters** keep expensive evaluation off documentation-only changes.
- **Least-privilege permissions**: `contents: read` unless a step needs more.
- **Secrets** such as a judge-model API key live in encrypted repository
  secrets and are exposed only to the step that needs them. Pull requests from
  forks do not receive secrets, so plan for evaluation to be skipped or run by
  a maintainer there.
- **Upload the evidence** even on failure, so a reviewer can read the failing
  cases without re-running anything.
- **Budget**: a judge-based evaluation on every push can cost real money.
  Common patterns are a small smoke set on every push, the full set on pull
  requests to main, and a nightly run on the held-out slice.
- **Concurrency groups** cancel superseded runs on the same branch.

## Serve the application

[Week 12]({{ '/weeks/week-12/' | relative_url }}) built a hardened FastAPI
service, so this week's `service.py` is deliberately thin: validate the
request, call the pipeline, record metrics, return a typed response.

```text
POST /v1/ask    {"question": "..."}  -> answer, sources, guarded, prompt_version
GET  /health                         -> process is up and which prompt is loaded
GET  /metrics                        -> Prometheus text format
```

Returning `prompt_version` in each response makes it easy to correlate a user
complaint with the version that produced it.

**Streamlit front end.** `streamlit_app.py` is a 50-line chat page that only
calls the API. Keeping the UI as a client means prompts, keys and retrieval
logic stay server-side, and you can swap the UI without touching the
evaluated pipeline.

**Keeping the knowledge base current.** Rebuilding every embedding when one
policy changes is slow and expensive. The lab's stores sync incrementally:
each chunk carries a content hash, and `sync` upserts only new or changed
chunks and deletes chunks whose document disappeared.

```text
initial load:  added 12
after editing one document, deleting one and adding one:
               added 1, updated 1, removed 2, unchanged 9
```

`ChromaStore` implements the same contract with Chroma. It passes embeddings
explicitly, so Chroma never downloads its default embedding model, which
matters in locked-down build environments. Because both stores use the same
embedder, they return comparable rankings, so you can swap one for the other
and compare results directly. A knowledge-base change is a change
like any other: rerun the evaluation, because yesterday's reference answers
may now be wrong.

**Latency.** Most request time is in the model call. Stream tokens when users
are waiting, cache repeated retrieval for identical queries, keep top k small
enough for the context you actually need, and measure p95 rather than the
average. [Week 21]({{ '/weeks/week-21/' | relative_url }}) covers cost and
latency optimisation in depth.

## Guardrails at three points

Guardrails are checks that run on the request path and can block or replace
an output. In an operations context the questions are where they run, what
happens when they fire, and how you count them.

| Point | Lab check | Typical production additions |
| --- | --- | --- |
| Input | empty, too long, personal data | topic restrictions, jailbreak classifiers |
| Retrieval | drop chunks with instruction-like text | source allow-lists, freshness checks |
| Output | personal data, required citation | toxicity, competitor mentions, schema validation |

When a check fails, the service returns a fixed fallback answer instead of an
error, records the reason, and increments a counter labelled by outcome. A
rising block rate is an operational signal: either abuse or a bad release.

Guardrails AI packages checks as reusable validators attached to a `Guard`:

```python
from guardrails import Guard, OnFailAction
# Validator import path depends on how the validator was installed; older
# releases used `from guardrails.hub import RegexMatch`.
from guardrails_ai.regex_match import RegexMatch

guard = Guard().use(RegexMatch, regex=r"\[[a-z-]+\]", on_fail=OnFailAction.EXCEPTION)
guard.validate(answer)   # raises if no bracketed citation
```

The lab's `ExternalValidator` wraps any object with a `validate` method, so a
library validator can replace a local rule without changing the pipeline.
Guardrails AI has been moving its hub validators to standard pip packages, so
check the current install instructions. Treat every guard as a component you
evaluate: measure false refusals on normal questions as well as catches on
bad ones. For prompt injection, guard models and red-teaming, see
[Week 31]({{ '/weeks/week-31/' | relative_url }}); for tool-call guardrails
in agents, see [Week 19]({{ '/weeks/week-19/' | relative_url }}).

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The output guard’s block rate doubles after a release. What does that signal?</legend>
<label class="lesson-check-option"><input type="radio" name="w32-q6" value="0"><span>Nothing; guards are working.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w32-q6" value="1"><span>Either abuse or a bad release; it is an operational signal to investigate.</span></label>
<label class="lesson-check-option"><input type="radio" name="w32-q6" value="2"><span>Users like the new version.</span></label>
<label class="lesson-check-option"><input type="radio" name="w32-q6" value="3"><span>The cache is cold.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Count guard outcomes and also measure false refusals on normal questions.</p>
</details>
</div>

## Package once, deploy the same artefact everywhere

The Dockerfile in `labs/week_32/deploy/` follows the rules from Week 12:
slim base, dependencies installed before code for layer caching, only the
service package copied in, a non-root user and a health check. Build from the
repository root:

```shell
docker build -f labs/week_32/deploy/Dockerfile -t prep-week32-api:local .
```

**Continuous delivery** extends CI: once a change has passed its gates on the
main branch, it is built, pushed and deployed without manual steps. The
template `deploy/github/deploy-aws.yml` does this for AWS:

1. Trigger only when the evaluation workflow succeeded on `main`.
2. Authenticate with **GitHub OIDC** (`id-token: write` plus
   `aws-actions/configure-aws-credentials` with `role-to-assume`). No
   long-lived AWS keys are stored in GitHub.
3. Log in to **Amazon ECR**, build the image, tag it with the commit SHA and
   push it.
4. Resolve the pushed **digest** (`repository@sha256:...`). Deploy by digest,
   not by a tag such as `latest`, so the instance runs exactly the image that
   passed the gates.
5. Zip the CodeDeploy bundle (`appspec.yml`, hook scripts and an `image.env`
   file containing the digest), upload it to S3 and start a **CodeDeploy**
   deployment to the EC2 deployment group.
6. Wait for the deployment to succeed or roll back.

<figure class="lesson-figure">
{% include figures/week-32/deploy-by-digest.svg %}
<figcaption><strong>Figure 6.</strong> The template workflow in the lab follows these steps.</figcaption>
</figure>

Two more workflow settings protect releases. The deployment job's concurrency
group sets `cancel-in-progress: false`, because cancelling a deployment half
way can leave instances in a mixed state; this differs from CI, where
superseded runs are safely cancelled. And the job targets a GitHub
`production` environment, where you can require a named reviewer to approve
before any release reaches users.

CodeDeploy runs the hooks in `appspec.yml` on each instance:

| Hook | Script | Job |
| --- | --- | --- |
| ApplicationStop | `stop.sh` | remove the old container, tolerating a first install |
| AfterInstall | `pull.sh` | log in to ECR with the instance role and pull the digest |
| ApplicationStart | `start.sh` | run the container with a restart policy |
| ValidateService | `validate.sh` | poll `/health`; exit non-zero if it never answers |

CodeDeploy's own `BeforeInstall` and `Install` steps run between
`ApplicationStop` and `AfterInstall`; the lab needs no script for them. Note
that `ApplicationStop` runs the script from the previously deployed revision,
so a broken `stop.sh` can block the next deployment until it is fixed.

If `ValidateService` fails and the deployment group has automatic rollback
enabled, CodeDeploy redeploys the last good revision. That is why the health
check must test something meaningful: a process that is up but cannot answer
should fail validation.

**Before automating, deploy once by hand**: launch an EC2 instance with Docker
and an instance role that can pull from ECR, pull the image and run it.
Knowing each manual step makes the automated failures readable.

**Scaling beyond one instance.** Put instances in an Auto Scaling group
behind an Application Load Balancer whose target-group health check calls
`/health`. CodeDeploy then deploys in batches (for example one instance at a
time) and the load balancer stops sending traffic to an instance while it is
replaced. Blue/green deployments, where a new group is brought up and traffic
is switched, make rollback near-instant at the cost of running two fleets
briefly. Managed alternatives such as ECS or App Runner remove most of the
instance work; EC2 with CodeDeploy is taught here because every moving part is
visible.

Nothing in this repository's CI calls AWS. The templates are there to read,
adapt and run in your own account.

## Monitor the application and the host

Application monitoring and infrastructure monitoring answer different
questions:

| Layer | Question | Source |
| --- | --- | --- |
| Quality | Are answers still good? | traces, online evaluation, user feedback (Langfuse or LangSmith) |
| Application | Is the service answering, how fast, how often is it guarded? | `/metrics` from the app |
| Infrastructure | Is the machine healthy: CPU, memory, disk, network? | Node Exporter |

Prometheus scrapes both metric endpoints on a schedule and stores time series.
Grafana queries Prometheus and draws dashboards. `deploy/compose.yml` starts
all four services locally:

```shell
docker compose -f labs/week_32/deploy/compose.yml up --build
```

The lab's `/metrics` exposes two series:

```text
rag_requests_total{outcome="answered"} 1
rag_requests_total{outcome="personal_data"} 5
rag_request_latency_ms_bucket{le="5"} 6
...
rag_request_latency_ms_count 6
```

A counter only goes up; Prometheus computes rates from it. A histogram stores
cumulative bucket counts, a sum and a count, which lets Prometheus estimate
percentiles across many instances. Production code would use
`prometheus_client`; the lab writes the format by hand so you can see exactly
what is scraped.

The provisioned Grafana dashboard has six panels: requests per second by
outcome, p50 and p95 latency, host CPU busy, memory available, root disk free,
and scrape health. Useful PromQL from it:

```text
sum by (outcome) (rate(rag_requests_total[5m]))
histogram_quantile(0.95, sum by (le) (rate(rag_request_latency_ms_bucket[5m])))
1 - avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[5m]))
node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes
```

`prometheus/alerts.yml` defines five alerts: API down for two minutes, p95
above one second for ten minutes, more than 20 percent of requests guarded,
host memory below 10 percent and root disk below 15 percent free. The `for`
clause stops a single bad scrape from paging anyone. Each alert should have a
named owner and a first step in a runbook.

On EC2, Node Exporter runs on each instance and Prometheus discovers instances
through EC2 service discovery or a static list. Amazon CloudWatch covers the
same host metrics if you prefer a managed service; Prometheus and Grafana are
taught here because they run anywhere, including your laptop.

## Close the loop with tracing and online evaluation

Offline evaluation only covers what you thought to test. Real users ask other
questions. Online evaluation scores a sample of production traffic:

1. **Trace every request** with prompt version, model, retrieved chunk ids,
   latency and token counts. The lab's `LangfuseTracer` uses Langfuse's
   `start_as_current_observation` so spans nest automatically; `LocalTracer`
   records the same tree for tests.
2. **Score a sample**: reference-free judge metrics (faithfulness to the
   retrieved context, answer relevance), cheap heuristics (empty answer,
   refusal, missing citation) and explicit user feedback. Langfuse attaches
   scores to traces with `create_score`.
3. **Watch the trend** by prompt version and by slice, not just the global
   average.
4. **Feed failures back**: review low-scoring traces, write the correct
   answer, and add them to the golden set as `origin="production"` cases after
   review. Strip or replace personal data first.

That last step is what makes this a loop. The next pull request is gated
against a dataset that now includes last week's real failures.

## Apply the same loop to an agent

The capstone of most LLMOps courses is to repeat everything for an agent. The
pieces change shape but not purpose:

| Step | RAG version | Agent version |
| --- | --- | --- |
| Version | prompt template | system prompt, tool descriptions, graph definition |
| Golden data | question, answer, evidence | task, expected end state, expected tool route |
| Evaluate | retriever and generator | outcome, trajectory, tool arguments, safety ([Week 18]({{ '/weeks/week-18/' | relative_url }})) |
| Gate | correctness gain beats noise | task success gain beats noise, zero unsafe actions |
| Guard | input, retrieval, output | plus tool authorisation and step budgets ([Week 19]({{ '/weeks/week-19/' | relative_url }})) |
| Monitor | latency, block rate | plus steps per task, tool error rate, cost per task |

Agents are noisier than RAG pipelines because one early choice changes every
later step, so expect to need more repeats or larger datasets before a
promotion decision is trustworthy.

## Run the lab

```shell
python -m labs.week_32.demo golden      # 10 synthetic + 8 human candidates; all 18 pass curation
python -m labs.week_32.demo evaluate    # champion metrics and failure stages
python -m labs.week_32.demo gate --challenger challenger-wide    # blocked, exit 1
python -m labs.week_32.demo gate --challenger challenger-greedy  # promoted, exit 0
python -m labs.week_32.demo sync        # incremental knowledge-base update
python -m labs.week_32.demo smoke       # all of the above, as CI runs it
python -m pytest tests/test_week32_llmops.py -q
```

Optional, with Docker:

```shell
docker compose -f labs/week_32/deploy/compose.yml up --build
curl -s -X POST localhost:8032/v1/ask -H 'content-type: application/json' \
  -d '{"question": "How fast are small-business suppliers paid?"}'
# then open Grafana at http://localhost:3032
```

Optional, with real services: install from `labs/week_32/requirements-optional.txt`,
set the `LANGFUSE_*` or `MLFLOW_TRACKING_URI` variables, and pass a
`LangfusePromptSource`, `LangfuseTracer`, `MLflowTracker` or `ChromaStore`
into the same functions. The unit tests use fakes for these adapters; the
Chroma and MLflow adapters were also checked against the real libraries.

## Know what this lab proves

It proves the mechanics: versions and labels behave, curation rejects the bad
cases it claims to, failure stages are classified correctly, gates block a
change that is within noise and promote one that is not, the service exposes
scrapeable metrics, and the Compose stack wires Prometheus, Node Exporter and
Grafana together.

It does not prove answer quality for a real system. The scripted model and
lexical metrics are stand-ins. An 18-case dataset is far too small for a real
promotion decision; with that few cases, one flipped answer is a 5.6 point
swing. The AWS templates were not run against an account.

## Interview answer

> "I treat every prompt, model, retrieval and config change as an experiment.
> Prompts are versioned with movable labels, and every run records the prompt
> and dataset fingerprints. The golden set is synthetic plus human paraphrases
> plus reviewed production failures, curated before anyone reads it. I score
> the retriever and generator separately so a failure points at a stage. Before
> setting thresholds I run the champion several times to measure noise; the
> regression gate allows a drop of about two standard deviations and the
> promotion gate needs a gain bigger than that, plus no guard metric
> regressing and no new failures on cases that used to pass. Both gates run in
> GitHub Actions. Passing builds push an image to ECR and CodeDeploy rolls it
> out by digest with a health-checked validate hook. Prometheus and Grafana
> watch the service and hosts, and sampled production traces are scored and
> fed back into the golden set."

## Independent exercises

1. Add a fourth experiment that changes only `chunk_sentences` to 1. Predict
   which failure stage it will affect, then run the gate and check.
2. Raise the number of seeds from 5 to 15. Does the champion's standard
   deviation change much? Does the promotion decision change?
3. Write a curation rule that rejects questions copying more than 80 percent
   of the evidence's tokens, and decide whether the ten synthetic cases should
   survive it.
4. Add a `refusal_correct` custom criterion and two out-of-scope golden cases
   whose correct answer is "I do not know". Which prompt version passes them?
5. Replace the in-memory store with `ChromaStore` using a
   `chromadb.PersistentClient`, restart the process, and confirm `sync`
   reports everything unchanged.
6. Add a Prometheus counter for answers with no citation and an alert when it
   exceeds 5 percent of answered requests over 30 minutes.
7. Sketch the IAM trust policy for the GitHub OIDC role so that only the
   `main` branch of your repository can assume it.

## Finish with evidence

You are done when you can show:

- a prompt registry with at least two versions, a moved label and a rollback;
- a golden set with origin, review status and a fingerprint on every run;
- per-case retriever and generator results with failure stages;
- tracked runs you can compare by parameter and metric;
- a noise estimate and thresholds derived from it;
- one blocked and one promoted challenger, decided by code;
- a CI job whose exit code follows the gate;
- a container image deployed by digest with a health-checked rollout plan;
- a dashboard and alert rules covering both application and host;
- one production-style failure added back into the golden set.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Version everything that can change a result, including prompts and models changed outside git.</li>
<li>Validate one configuration strictly; prompts are immutable versions with movable labels and recorded fingerprints.</li>
<li>Score retriever and generator separately and classify each case by the first stage that lost the answer.</li>
<li>Measure noise before setting thresholds; regression and promotion are different gates.</li>
<li>Run the gates in CI and deploy the exact image digest that passed them.</li>
<li>Monitor the application and host, and turn production failures into new dataset cases.</li>
</ul>
</div>

## Sources and further reading

- [Langfuse prompt management](https://langfuse.com/docs/prompt-management/get-started)
  for versions, labels, `get_prompt` and `compile`.
- [Langfuse prompt version control](https://langfuse.com/docs/prompt-management/features/prompt-version-control)
  for labels, rollbacks and protected labels.
- [DeepEval golden synthesizer](https://deepeval.com/docs/golden-synthesizer)
  for generating goldens from documents and saving them.
- [MLflow tracking API](https://mlflow.org/docs/latest/ml/tracking/tracking-api/)
  for runs, parameters, metrics, tags and artefacts.
- [DagsHub MLflow 3 support](https://dagshub.com/blog/dagshub-now-supports-mlflow-3-x/)
  for hosted MLflow tracking.
- [Guardrails AI](https://github.com/guardrails-ai/guardrails) and
  [on-fail actions](https://guardrailsai.com/docs/how_to_guides/use_on_fail_actions)
  for validators and failure handling.
- [GitHub OIDC with AWS](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws)
  for keyless deployments from GitHub Actions.
- [configure-aws-credentials](https://github.com/aws-actions/configure-aws-credentials)
  and [amazon-ecr-login](https://github.com/aws-actions/amazon-ecr-login) actions.
- [AWS CodeDeploy AppSpec hooks](https://docs.aws.amazon.com/codedeploy/latest/userguide/reference-appspec-file-structure-hooks.html)
  for the EC2 lifecycle event order.
- [Prometheus exposition formats](https://prometheus.io/docs/instrumenting/exposition_formats/)
  and [Node Exporter](https://github.com/prometheus/node_exporter).
- [Grafana provisioning](https://grafana.com/docs/grafana/latest/administration/provisioning/)
  for file-based data sources and dashboards.
- [Chroma documentation](https://docs.trychroma.com/) for clients and collections.
- [Week 32 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_32)
  for the code, tests, Compose stack and deployment templates.
