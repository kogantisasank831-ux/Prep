---
layout: week
week: 32
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-06
estimated_hours: 10
permalink: /weeks/week-32/beginner/
title: "Run an LLM app like a careful kitchen"
description: Learn LLMOps one step at a time with a small supplier-policy assistant, from saving prompt versions to watching a dashboard after release.
summary: Write down every recipe change, taste-test against a fixed menu, only swap the recipe when the new one is clearly better, and keep watching the kitchen after opening.
kicker_primary: Beginner path
kicker_secondary: Versions, test sets, experiments, gates, deployment and monitoring
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-32/
---

## Before you start

This route is for someone who has built a small RAG assistant but has not run
one for other people yet. You should be comfortable running Python commands
and reading JSON. You do not need cloud experience; the lab runs on your own
machine. If retrieval, evaluation metrics or FastAPI are new, read the
beginner routes for [Week 9]({{ '/weeks/week-09/beginner/' | relative_url }})
and [Week 12]({{ '/weeks/week-12/beginner/' | relative_url }}) first.

On your first pass, focus on the core idea of each section and run the lab
commands. Treat the AWS deployment and the Docker monitoring stack as stretch
work you can come back to.

| Time | Work | A small success to show |
| --- | --- | --- |
| Hour 1 | Learn the words and the loop | Explain LLMOps in two sentences |
| Hour 2 | Save prompt versions | Move a label and move it back |
| Hour 3 | Build a test set | Explain why one candidate was rejected |
| Hour 4 | Score retrieval and answers separately | Name the stage that failed for one case |
| Hour 5 | Record experiments | Compare two runs in a table |
| Hour 6 | Measure noise | Explain why a fixed pass mark fails |
| Hour 7 | Use gates | Show one blocked and one promoted change |
| Hour 8 | Run gates automatically | Explain what CI does with an exit code |
| Hour 9 | Package and deploy | Describe the steps from commit to server |
| Hour 10 | Watch the running service | Read one number from a dashboard |

The [Week 32 assessment]({{ '/assessments/week-32/' | relative_url }}) checks
these ideas with ten questions.

## A restaurant kitchen, not a single meal

Cooking one good meal at home is like building a prototype: you taste as you
go and adjust. Running a restaurant is different. Many cooks change recipes,
suppliers change ingredients, and hundreds of customers eat every day. A good
kitchen:

- writes recipes down and numbers each version;
- keeps a fixed tasting menu to check every new recipe;
- writes down every tasting result;
- only replaces a recipe when the new one is clearly better, not just
  different on one lucky day;
- serves food the same way every time;
- keeps watching the dining room after opening.

**LLMOps** is the same habit for applications built on large language models.
It means the practices that keep an LLM application reliable after the first
demo: versioning, testing, tracking, gating, deploying and monitoring.

### Why it is not just "MLOps"

MLOps is about models you train yourself. Most LLM applications do not train a
model. They change through prompts, retrieval settings and the model provider.
Three things make them tricky:

1. **Answers are free text.** You cannot just check "is the number equal to 7".
2. **Answers change between identical runs.** Ask the same question twice and
   the wording, or even the answer, can differ.
3. **Some changes happen outside your code.** Someone can edit a prompt in a
   web tool, or the provider can update the model.

## The example assistant

The lab uses a tiny assistant that answers questions about six made-up
supplier policies: payment terms, onboarding, returns, contracts,
sustainability and audit travel. For example:

> **Question:** How quickly do we pay suppliers in the small-business programme?
>
> **Answer:** Suppliers in the small-business programme are paid within 15 days.

So the lab can run anywhere without an API key, the "model" is a small script
(`ScriptedModel`) that picks the best matching sentence from the retrieved
text. It behaves like an LLM in two ways that matter this week: it follows
instructions in the prompt, and it gives slightly different answers when its
temperature is above zero.

## Step 1: keep every setting in one place

Before anything else, put every setting that can change an answer into one
file. The lab uses `labs/week_32/experiments.toml`:

```toml
[experiments.champion]
prompt_name = "rag-answer"
prompt_label = "production"
top_k = 1            # how many chunks (pieces of text) to retrieve
temperature = 0.7    # how random the model is
```

A Pydantic model (Pydantic is a Python library that checks data against declared types) checks this file when it loads. If you type `topk` instead of
`top_k`, loading fails straight away instead of quietly using a default. API
keys never go in this file; they come from environment variables.

## Step 2: save prompt versions

A prompt is the instruction you send to the model. Small wording changes can
change every answer, so treat prompts like code.

Three words to learn:

- **Version**: a saved copy of a prompt. Version 1, version 2, and so on. A
  version never changes after it is saved.
- **Label**: a name that points at one version, such as `production` (what
  users get) or `staging` (what you are testing).
- **Fingerprint**: a short code computed from the prompt text, so you can tell
  two prompts apart even if someone reused a name.

In the lab:

```text
rag-answer version 1  "Answer the question using only the context..."   <- production
rag-answer version 2  "... Cite the source id in square brackets ..."   <- staging
```

Releasing version 2 means moving the `production` label to it. Rolling back
means moving the label back to version 1. No one edits version 1.

**Langfuse** is a tool that stores prompts this way online, so you can change
the production prompt without redeploying the app:

```python
from langfuse import get_client

langfuse = get_client()   # keys come from LANGFUSE_* environment variables
prompt = langfuse.get_prompt("rag-answer", label="production")
text = prompt.compile(context=context, question=question)
```

If the prompt service is unreachable, the lab falls back to a local copy so the
assistant keeps working.

## Step 3: build a golden dataset

A **golden dataset** is your fixed tasting menu: a set of questions with
correct answers that you use to test every change. Each case in the lab has:

- the question;
- the expected answer, such as "15 days";
- which document it comes from, and the exact sentence that proves it;
- where it came from (made by a tool, written by a person, or taken from real use);
- whether a person has approved it.

### Let a tool draft, let a person decide

Writing hundreds of questions by hand is slow, so tools can draft them. The
**DeepEval** library can read your documents and propose questions and answers
with an LLM. The lab cannot call an LLM, so it uses a simple rule instead:
every sentence with a number becomes a question.

```text
Sentence:  Damaged goods must be reported within 7 days of delivery.
Question:  Damaged goods must be reported within how many days of delivery?
Answer:    7 days
```

Drafts are not trusted. The lab first runs automatic checks and rejects a
draft if:

- its answer is not in its own source sentence;
- the source sentence is not really in the document;
- the question is too short;
- it duplicates another question;
- the answer appears in two documents and the question does not say which one.

The last rule matters. "Within how many days is it done?" with the answer
"30 days" fits both the returns policy and the travel-expense policy, so a
correct assistant could give either. That is a bad test question.

After the checks, a person approves or rejects each remaining case. The lab
refuses to score a dataset that still has unapproved cases.

### Add questions people would really ask

Tool-made questions copy the document's words, which makes them easy. The lab
adds eight questions written in everyday language, such as "How long does it
take to set up a new vendor?" when the document says "Onboarding normally
takes 10 business days". Those are the questions that catch real problems.

### Give the dataset a fingerprint

Like prompts, the dataset gets a fingerprint. If you compare two scores, check
both used the same dataset fingerprint. Otherwise you are comparing different
menus.

## Step 4: score retrieval and answers separately

A RAG assistant has two jobs: **find** the right text (retrieval) and **write**
a good answer from it (generation). If you only score the final answer, you
cannot tell which job failed.

| Job | Question we ask | Lab metric |
| --- | --- | --- |
| Find | Did we fetch the right document? | hit rate |
| Find | Was it near the top? | MRR (mean reciprocal rank: 1 for first place, 1/2 for second, and so on) |
| Find | Does the fetched text contain the answer? | context recall |
| Write | Does the answer contain the expected answer? | correctness |
| Write | Is everything in the answer backed by the fetched text? | faithfulness |

Then each case gets one label for the first thing that went wrong:
`retrieval_miss`, `unfaithful_answer`, `incomplete_answer`, `guarded` (a
safety check blocked it; see Step 9) or `passed`.

Run it:

```shell
python -m labs.week_32.demo evaluate
```

```text
retrieval_miss:    hum-7, hum-8
incomplete_answer: syn-returns-0, hum-3
correctness 0.778
```

Now you know what to fix. `hum-7` and `hum-8` never found the right document,
because the question says "vendor" and "framework agreement" but the documents
say "supplier" and "framework contract". `hum-3` found the right text but
picked the wrong sentence from it.

The lab's metrics compare words, so they run instantly and give the same
result every time. Real projects often use an LLM as a judge for these
questions ([Week 9]({{ '/weeks/week-09/beginner/' | relative_url }})); DeepEval
provides ready-made judge metrics such as `FaithfulnessMetric` and
`ContextualRecallMetric`.

You can also add your own checks. The lab tracks `citation_rate`: does the
answer name its source in square brackets?

## Step 5: write down every experiment

Every change is an experiment. Write down:

- **parameters**: what you set (prompt label, top k, temperature);
- **metrics**: what you measured (correctness, hit rate...);
- **tags**: which dataset and prompt fingerprints, which code commit;
- **artefacts**: files such as the per-case results.

The lab saves these as JSON folders. **MLflow** is a popular tool that stores
the same things and shows them in a web page where you can sort and compare
runs:

```python
import mlflow

mlflow.set_tracking_uri("sqlite:///mlflow.db")
with mlflow.start_run():
    mlflow.log_params({"top_k": 2, "temperature": 0.0})
    mlflow.log_metrics({"correctness": 0.889})
```

To share runs with teammates you can point MLflow at a hosted service such as
DagsHub, with the password in an environment variable.

## Step 6: measure the wobble

Take the current production setup, called the **champion**, and run it five
times, changing only the random **seed** (the number that controls the
model's random choices):

```text
correctness: 0.722  0.722  0.833  0.694  0.778
average 0.750, typical wobble (standard deviation) 0.056
```

Nothing changed, yet the score moved. This wobble is called **noise**. With
18 questions, one answer flipping moves the score by about 0.056.

Imagine the rule "fail if correctness is below 0.75". Three of these five
identical runs would fail. That rule is useless. Instead, measure the wobble
first and allow drops smaller than about two wobbles:

```text
lowest acceptable = average - 2 × wobble = 0.750 - 2 × 0.056 = 0.639
```

## Step 7: two kinds of gate

A **gate** is an automatic yes or no on a change.

- **Regression gate**: "Did this change make anything worse?" Every change
  must pass. It fails if a score falls below its lowest acceptable value.
- **Promotion gate**: "Is the new version clearly better than the current
  one?" Only changes meant to replace production must pass. It needs a gain
  bigger than the wobble, no drop in safety-type scores, and no previously
  passing questions now failing.

As in Step 6, the current production version is the **champion**. The proposed
version is the **challenger**. The lab tries two challengers.

**Challenger "wide"** (new prompt, more chunks, same randomness):

```text
average correctness 0.763, needed 0.871  -> blocked
```

It was a little higher on average, but well within the wobble. Shipping it
would be a guess.

**Challenger "greedy"** (new prompt, two chunks, no randomness):

```text
average correctness 0.889, needed 0.829  -> promoted
production label moves from prompt version 1 to version 2
```

Try both. A program's **exit code** is how it reports success (0) or failure
(anything else); Step 8 uses it:

```shell
python -m labs.week_32.demo gate --challenger challenger-wide     # exit code 1
python -m labs.week_32.demo gate --challenger challenger-greedy   # exit code 0
```

## Step 8: let CI run the gates

**Continuous integration (CI)** means a service such as GitHub Actions runs
your checks every time someone proposes a change. Programs report success with
exit code 0 and failure with anything else. Because the lab's gate command
exits with 1 when a gate fails, GitHub Actions marks the pull request as failed
and it cannot be merged by accident.

A workflow file is a list of steps:

```yaml
on: pull_request
jobs:
  test-and-gate:
    steps:
      - run: python -m pytest tests/test_week32_llmops.py -q   # pytest runs the unit tests
      - run: python -m labs.week_32.demo gate --challenger challenger-greedy
```

Keep API keys for judge models in GitHub's encrypted **secrets**, never in the
file. The full template is `labs/week_32/deploy/github/llmops-eval.yml`.

## Step 9: serve, package and deploy

**Serving.** The assistant runs as a small FastAPI web service
(`service.py`) with three addresses: `/v1/ask` for questions, `/health` to
check it is alive, and `/metrics` for monitoring. A **Streamlit** page
(`streamlit_app.py`) gives a simple chat window that calls the service.

**Keeping knowledge fresh.** When one policy document changes, the lab only
re-processes the pieces of text that changed instead of rebuilding everything.
**Chroma** is a vector database that can store those pieces; the lab includes a
Chroma version of its store.

**Packaging.** A **Docker image** bundles the code and its libraries so it runs
the same on every machine. Build it once and deploy that exact image.

**Deploying to AWS (stretch).** The template follows these steps after the
gates pass on the main branch:

1. GitHub proves its identity to AWS without stored passwords, using OIDC (a
   standard way for one service to vouch for a job's identity to another).
2. The image is pushed to **Amazon ECR**, AWS's image store.
3. **AWS CodeDeploy** tells each **EC2** server to stop the old container, pull
   the new image, start it, and check `/health`.
4. If the health check fails, CodeDeploy can roll back to the last good
   version.

You do not need an AWS account for this week. Read the files in
`labs/week_32/deploy/` and make sure you can explain each step.

**Guardrails.** Before and after the model, small checks block unsafe input or
output and return a polite fallback answer. The lab blocks personal data,
over-long questions and answers that forget to cite a source. **Guardrails AI**
is a library of ready-made checks. [Week 31]({{ '/weeks/week-31/beginner/' | relative_url }})
covers safety and attacks properly.

## Step 10: watch the running service

After release, two kinds of monitoring help:

- **Application monitoring**: how many questions, how fast, how many blocked.
- **Infrastructure monitoring**: is the server healthy (CPU, memory, disk)?

Three tools work together:

- **Node Exporter** reads the server's health numbers.
- **Prometheus** collects numbers from the app's `/metrics` and from Node
  Exporter every 15 seconds and stores them.
- **Grafana** draws dashboards from Prometheus and can alert you.

If you have Docker, start everything:

```shell
docker compose -f labs/week_32/deploy/compose.yml up --build
```

Ask a question at `http://localhost:8032/v1/ask`, then open Grafana at
`http://localhost:3032`. The "Week 32 RAG service and host" dashboard shows
requests, latency, CPU, memory and disk.

Quality needs watching too. Tracing tools such as Langfuse record each request,
and you can score a sample of real answers. When you find a bad answer, write
the correct one and add it to the golden dataset after review. The next change
is then tested against that real mistake. That is the loop that keeps the
assistant improving.

## Avoid these beginner mistakes

### Editing a prompt in place

You lose the ability to compare or roll back. Save a new version and move the
label.

### Trusting generated test questions without review

Generated answers can be wrong or ambiguous. Check automatically, then have a
person approve.

### Comparing scores from different datasets

Check the dataset fingerprints match before comparing two runs.

### Using a fixed pass mark

Scores wobble. Measure the wobble and set the limit from it.

### Shipping because the average went up

A small rise can be luck. The promotion gate needs a rise bigger than the
wobble and no new failures.

### Deploying "latest"

Deploy the exact image that passed the gates, identified by its digest (a
unique code computed from the image's contents), not by a movable name such as
`latest`.

### Watching only the server

A healthy server can still give wrong answers. Watch quality as well as CPU.

## Practice questions

1. What is the difference between a prompt version and a prompt label?
2. Why does the lab reject a test question whose answer appears in two documents?
3. A case has `hit = false`. Which stage failed, and what kind of fix would you try?
4. Five identical runs score 0.70, 0.78, 0.74, 0.76 and 0.72. Would a fixed
   pass mark of 0.75 be sensible?
5. Which gate must a dependency upgrade pass, and which can it skip?
6. Why does the CI job rely on the gate command's exit code?
7. What does Node Exporter measure that `/metrics` in the app does not?
8. How does a bad production answer end up improving the next release?

## Read alongside the lab

- [Week 32 production version]({{ '/weeks/week-32/' | relative_url }}) for the
  formulas, trade-offs and deployment details.
- [Week 32 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_32)
  for the code and tests.
- [Langfuse prompt management](https://langfuse.com/docs/prompt-management/get-started),
  [DeepEval synthesizer](https://deepeval.com/docs/golden-synthesizer) and
  [MLflow tracking](https://mlflow.org/docs/latest/ml/tracking/) for the tools.
