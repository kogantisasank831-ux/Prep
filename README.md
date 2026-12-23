# Applied GenAI Roadmap

A static learning roadmap for the 49-week curriculum in [`Path.md`](Path.md).
The dashboard is dependency-free; GitHub Pages uses its native Jekyll build to
render approved weekly Markdown lessons. The site provides responsive sidebar
navigation, phase filtering, full-text search, light/dark and focused reading
modes, weekly completion tracking, and private browser-local notes.

## Interview preparation

Role-specific interview banks live under [`interview-prep/`](interview-prep/).
They are deliberately separate from the weekly learning assessments: the weekly
banks check lesson understanding, while the interview banks test decisions,
trade-offs, communication and project evidence. Reusable topic revision guides
have a dedicated [`cheat-sheets/`](cheat-sheets/) hub.

Batch 1 covers Python, SQL, probability/statistics and machine-learning
fundamentals, with guided banks for Agentic AI Engineer, Data Science Technical
Lead and Senior Data Scientist roles. Approved public pages use `status: approved`.

Approved Batch 2 adds Deep Learning and Neural Networks, NLP, Transformers,
and LLM/Generative AI revision guides. Each role bank now contains 40 guided
questions while preserving stable Batch 1 IDs.

Approved Batch 3 adds embeddings and vector search, document ingestion and indexing, RAG
architecture, and RAG evaluation/security/production. Each role bank grows to
60 guided questions while preserving all earlier IDs.

Approved Batch 4 adds agent fundamentals, LangGraph, framework comparisons,
and agent protocols/reliability/evaluation. Each role bank now contains 80
guided questions while preserving all earlier IDs.

Approved Batch 5 adds AI/ML system design, LLM inference optimization,
MLOps/LLMOps lifecycle, and production monitoring, capacity, and cost. Each
role bank now contains 100 guided questions while preserving all earlier IDs.

Approved Batch 6 adds data and distributed compute, AI
security/privacy/governance, technical leadership/product thinking, and
project deep-dive/behavioral/mock-interview guides. Each role bank now contains
120 guided questions while preserving all earlier IDs.

Approved Batch 7 adds mathematical foundations and optimization,
experimentation and causal inference, data preparation and feature
engineering, and unsupervised/anomaly guides. Each role bank now contains
140 guided questions while preserving all earlier IDs.

Approved Batch 8 expands the experimentation and feature/data-validation
guides and adds time-series forecasting plus recommendation/search/ranking
guides. Each role bank now contains 160 guided questions while preserving all
earlier IDs.

Approved Batch 9 is the final planned content batch. It source-backs an expanded
linear-algebra/calculus/optimization guide and adds separate unsupervised and
dimensionality-reduction, anomaly and rare-event, and model-assurance guides.
It adds 20 role-specific questions per bank, bringing each approved bank to 180.

Batch 10 adds 20 Foundation and Applied questions per bank, focused on hands-on
Python, SQL, and probability/statistics practice, bringing each bank to 200.
Every question now also carries a spoken-style model answer and an answer to its
follow-up probe. Answers were drafted and then checked by a separate reviewer
model; SQL and Python in Batch 10 answers were executed against sample data.

Each bank also has role-specific sections. The Agentic AI Engineer bank covers async
backends, Kubernetes and GPU platforms, testing and release quality, fine-tuning,
multimodal systems, context engineering, and architecture mocks. The Technical Lead
bank covers hiring and mentoring, roadmaps and stakeholders, delivery, and data
strategy and ROI. The Senior Data Scientist bank covers observational causal
inference, Bayesian and survival modeling, product metric design, and decision
optimization.

## Cheat sheets

The dedicated [Cheat Sheets hub](cheat-sheets/index.md) links 40 canonical
Markdown revision guides across 10 batches, from Python, SQL, statistics, and
machine learning through GenAI, agents, specialized modeling, AI platforms, and
end-to-end architecture. The collection is sourced from
[`AI_Data_Science_Interview_Cheat_Sheets`](https://github.com/kogantisasank831-ux/transformer-explainer/tree/cdd45b6b0c08c5d88a626e4d16853abdf285f08d/AI_Data_Science_Interview_Cheat_Sheets)
at commit `cdd45b6b0c08c5d88a626e4d16853abdf285f08d`.

The public sheet URLs remain under `interview-prep/cheat-sheets/` for backward
compatibility, while the shared navigation presents Cheat Sheets as its own
mutually exclusive top-level section.

The hub includes client-side title/focus search, topic-batch and revision-state
filters, and per-sheet revision tracking. Completion IDs are stored only in the
current browser's `localStorage`; no account or backend is required.

## Interview Room

The [Interview Room](interview-room/index.md) is Prep's built-in practice room
for the 600 approved role-bank questions. It offers spaced daily review
(Blank / Shaky / Nailed ratings), timed mock rounds with the follow-up probe and
optional in-tab audio recording, solo rehearsal with a timer, and searchable
browsing filtered by role, topic, depth, and progress. Ratings are stored only
in the current browser's `localStorage`.

The question deck `interview-room/questions.json` is generated from
`interview-prep/roles/*.md`. After editing a role bank, run:

```powershell
python scripts/build_interview_room.py
```

CI runs `python scripts/build_interview_room.py --check` through the interview
regression tests, so a stale deck fails the build. The external
`deepankarkotnala/interview_prep` library is linked only as attributed further
practice; its question text is not republished.

## Timed interview builds

[`interview-prep/timed-builds/`](interview-prep/timed-builds/) holds six longer
coding exercises of 45 to 90 minutes, two of them for rounds where AI is allowed.
The starters, checks and model solutions are in
[`labs/timed_builds/`](labs/timed_builds/) and use only the standard library:

```powershell
python -m labs.timed_builds.demo list
python -m labs.timed_builds.demo start looping-agent
```

## Run locally

The site loads `Path.md` with `fetch`, so it must be served over HTTP rather than
opened directly from the filesystem.

```powershell
python -m http.server 8000
```

Open <http://localhost:8000>.

## Publish with GitHub Pages

1. Push the repository to GitHub.
2. In **Settings → Pages**, select **Deploy from a branch**.
3. Select the repository's default branch and the `/ (root)` folder.
4. Save and open the published URL after the deployment completes.

GitHub Pages runs the Jekyll build automatically. Progress and notes are stored in
`localStorage`, so they remain specific to the current browser and device.

## Content workflow

`Path.md` is the source of truth. Keep phase headings in the form
`# Phase N: Title`, week headings as `## Week N — Title`, and subsection headings
as `### Title`. Changes that follow this structure appear automatically on the
website after refresh.

Approved detailed lessons live in `content/weeks/` with `layout: week` and a
stable permalink. Add the week number to `PUBLISHED_WEEKS` in `shell.js` only after
technical and human review pass.

The Python HTTP server can preview the dashboard shell, but it does not execute
Jekyll and therefore cannot render weekly Markdown pages. Use GitHub Pages or a
local Ruby/Jekyll installation for a complete preview.

## Run the Week 1 Python service

The [main lesson](https://kogantisasank831-ux.github.io/Prep/weeks/week-01/)
and [beginner lesson](https://kogantisasank831-ux.github.io/Prep/weeks/week-01/beginner/)
teach the existing `document_service/` application. Its lesson reference is
Python 3.13.12. Run these commands from the repository root in a virtual
environment; keep the versions pinned in the existing requirement files.

Create the environment:

```shell
python -m venv .venv
```

Activate it with `.venv\Scripts\Activate.ps1` in PowerShell, or
`source .venv/bin/activate` in Bash. If activation is blocked, use the environment's
Python executable directly (`.venv\Scripts\python.exe` or `.venv/bin/python`)
in place of `python` below.

```shell
python -m pip install -r requirements-dev.txt
python -m pytest tests/test_models.py tests/test_readers.py tests/test_service.py tests/test_api.py
python -m uvicorn document_service.main:app --host 127.0.0.1 --port 8001
```

The test command covers the Week 1 service rather than the later labs. The
Uvicorn command starts the local API on port 8001; the static dashboard command
above uses port 8000. Open <http://127.0.0.1:8001/docs> to try the endpoint.

In another terminal with the same environment, create a byte-exact synthetic
sample. Exclusive creation preserves an existing file with the same name:

```shell
python -c "from pathlib import Path; Path('week01-sample.txt').open('xb').write(b'alpha\r\nbeta')"
```

Send both scalar form fields and the uploaded file. Use `curl.exe` instead of
`curl` in PowerShell to avoid its command alias:

```shell
curl --fail-with-body --request POST http://127.0.0.1:8001/v1/documents/extract --form media_type=text/plain --form correlation_id=request-42 --form "file=@week01-sample.txt;type=text/plain"
```

The successful response is:

```json
{
  "correlation_id": "request-42",
  "media_type": "text/plain",
  "text": "alpha\nbeta",
  "character_count": 10,
  "line_count": 2
}
```

Try a renamed `.pdf` (415), whitespace-only `.txt` (422), invalid UTF-8 (422),
and input larger than 1,048,576 bytes (413). The document-error body has `code`,
`message` and `correlation_id`. Missing/invalid scalar form fields instead use
FastAPI's 422 `detail` response. The sentinel read bounds the endpoint's read;
it does not establish a complete HTTP-body or upload-storage limit.

The existing service stays UTF-8 `.txt` only. Markdown support, configurable
limits and review-item classification in the lesson are exercises. Keep sample
uploads local and use synthetic text; the API has no authentication or persistence.

## Weekly assessments

[Week 1 assessment](https://kogantisasank831-ux.github.io/Prep/assessments/week-01/)
has 100 authored questions: 30 single-choice, 20 multiple-correct, 15 matching,
15 short syntax and 20 Python coding tasks. Each random paper takes two of each
format without duplicates. A shareable seed and bank version reproduce both
question selection and option order. Print produces a blank question paper.

Every question is worth 10 marks. Single-choice and short answers use exact
declared keys; surrounding spaces are ignored for short answers and their case
policy is shown. Multiple-correct requires the complete set. Matching gives
2.5 per correct pair with one use per option. Coding gives 2 per passed check.
There are no negative marks. Explanations and references appear after submission.

[Week 2 assessment](https://kogantisasank831-ux.github.io/Prep/assessments/week-02/)
has the same 30/20/15/15/20 distribution and paper/scoring policy, with twenty
written PostgreSQL query tasks. Topics follow Week 2's procurement model,
including joins, cutoff dates, CTEs, windows, comparable prices, indexes,
normalization, transactions and locking.

[Week 3 assessment](https://kogantisasank831-ux.github.io/Prep/assessments/week-03/)
has the same 100-question distribution and balanced paper policy. Its twenty
standard-library Python tasks cover context budgets, stable softmax, sampling,
causal visibility, embedding lookup, attention/residual arithmetic, strict JSON,
prompt hashes, baseline settings, loopback origins, response/metric validation,
frozen schedules and evidence idempotency. Synthetic inputs run through the
existing Python worker; no LLM, weights, server, GPU or inference API is needed.
The full local-model experiment and its Windows storage/lifecycle integration
remain separate from these portable coding checks.

[Week 4 assessment](https://kogantisasank831-ux.github.io/Prep/assessments/week-04/)
has 100 questions with the same distribution and balanced paper policy. Twenty
standard-library Python tasks cover decimal/date/text contracts, required and
extra keys, duplicate JSON names, UTF-8 limits, labelled evidence, exact field
comparison, status precedence, document serialization, versioned request
digests, bounded recovery and separate structural/support rates. They run in
the existing Python worker on synthetic inputs. The full Pydantic extraction
lab and any real-model evaluation remain separate; no new runtime dependency
or inference service is added.

[Week 5 assessment](https://kogantisasank831-ux.github.io/Prep/assessments/week-05/)
has 100 questions with the same distribution and balanced paper policy. Twenty
standard-library Python tasks cover finite vectors, stable normalization,
cosine and Euclidean math, packed storage, deterministic ties, full object
grants, authorization before scoring, initial chunks, embedding/corpus
fingerprints, batch validation, Precision/Recall/reciprocal-rank/nDCG,
explicit MRR populations, ANN neighbor overlap and exact synthetic retrieval.
They run in the existing Python worker without model weights or an inference
API. The full retrieval lab and governed model/ANN evaluation remain separate.

[Week 6 assessment](https://kogantisasank831-ux.github.io/Prep/assessments/week-06/)
has the same 100-question distribution and balanced paper policy. Twenty
standard-library Python tasks cover canonical text, parser review routing,
fixed/overlap spans, exact block-relative locations, sentence/structure/shared-term
boundaries, policy/representation checksums, child-only indexing, parent lineage
and reauthorization, whole-unit context budgets, stored bytes, document recall
at a chunk cutoff, per-source support completeness and honest measurement
summaries. They run on synthetic inputs in the existing Python worker; no PDF
parser, OCR engine, model weights or inference service is added.

[Week 7 assessment](https://kogantisasank831-ux.github.io/Prep/assessments/week-07/)
has the same 100-question distribution and balanced paper policy. Twenty
standard-library Python tasks cover identifier-preserving tokens, TF/DF and
BM25 math, authorized partitions, exact metadata filters, score floors,
stable min-max scaling, weighted RRF with contributor validation/provenance,
candidate depth, manifest/corpus fingerprints and source-faithful evidence
labels. All tasks use synthetic inputs in the existing Python worker; the full
retrieval lab and any real-model evaluation remain separate.

[Week 8 assessment](https://kogantisasank831-ux.github.io/Prep/assessments/week-08/)
adds 100 questions with the same distribution and balanced paper policy. Twenty
standard-library Python tasks cover finite pair scores, stable same-pool ranking,
original-question pairs, guarded query variants, independent budgets, exact
source-scoped duplicates, sentence coordinates/selection, serialized context,
whole-unit packing, authorized citations, source-bound support, availability
statuses, idempotent records, unambiguous bounded JSON, joint token-ID checks,
safe events, request identity and paired metrics. Inputs are synthetic; no model
weights, inference server or generator is loaded by these browser tasks.

[Week 9 assessment](https://kogantisasank831-ux.github.io/Prep/assessments/week-09/)
adds 100 questions with the same mixed formats and balanced paper policy. Twenty
Python tasks cover normalization/reference alternatives, lexical coverage,
precision/recall/first hit, graded DCG/nDCG, null-aware means, scoped abstention,
citation populations, context-source metrics, independent source audits,
stage failure labels, pending/validated reviews, separate reviewer groups,
paired regressions, grouped split planning and observation/run fingerprints.
Tasks use synthetic standard-library inputs; no evaluator model, LLM judge or
paid service is loaded. The 30-case assistant evaluation remains separate.

The site stays static. A Python coding run downloads pinned Pyodide 0.29.3 from its
documented jsDelivr distribution into a separate browser worker. This version
uses Python 3.13, matching the lesson's language family. The app terminates each
worker after its run, after Stop, or after the 5-second execution deadline.
Runtime loading has a separate 45-second deadline. The checks use only the
standard library, without running FastAPI/Pydantic or sending learner code to
a remote execution API. Loading the CDN still makes normal network requests.

Week 2 downloads pinned @electric-sql/pglite 0.5.11 from jsDelivr to run
PostgreSQL in a disposable worker. Its Apache-2.0 package requires no server,
paid account, API key or build step. Each of five datasets starts with fresh
synthetic tables. A single query runs in a read-only transaction and is checked
against independently calculated expected rows, including column names, order,
duplicates, NULLs and exact decimal values. The same loading/execution deadlines
apply. PGlite has one connection; the full lab remains the place for two-session
locking experiments. Query execution stays on the device.

Google Colab is an optional external Python workspace requiring Google sign-in:
learners copy their code there and paste it back for local checks. Results are
not imported from that tool. For SQL, the optional workspace is
[db<>fiddle with PostgreSQL 18](https://dbfiddle.uk/?rdbms=postgres_18).
Learners can copy the schema/example data and their query; opening the link does
not transfer an answer. External SQL results likewise do not sync.
When the runtime is unavailable, submitted coding marks stay pending and can be
retried; the displayed score clearly separates graded and pending marks.

Attempts are stored in the current browser, separately by week, bank version and
paper seed. They can be resumed by link and downloaded as JSON. This is a public
practice bank with client-side scoring; neither answer secrecy nor authenticated
exam results are provided. No central learner database or score upload is added.

Every published week uses the shared engine. Any future week needs its own reviewed
100-question JSON bank and assessment page before being added to
`ASSESSMENT_WEEKS` in `shell.js`. A bank revision needs a new version; an old
version's paper link is rejected instead of silently changing its questions.
The page chooses the Python or SQL worker from bank metadata; other languages
need an explicit execution integration.

Run `python -m pytest tests/test_week01_assessment.py` to validate bank structure,
reference solutions, negative submissions and grading/selection behavior. The
JavaScript checks in that suite use the existing Node executable (Node 20+).

Run `python -m pytest tests/test_week02_assessment.py` for Week 2 bank/engine
contracts. To check actual PostgreSQL results, install the pinned runtime outside
tracked source (for example, `npm install --prefix .qa-week02-assessment/tools @electric-sql/pglite@0.5.11`) and run
`node scripts/verify_sql_assessment.mjs .qa-week02-assessment/tools/node_modules/@electric-sql/pglite/dist/index.js`.

Run `python -m pytest tests/test_week03_assessment.py` for the Week 3 bank,
all twenty references and plausible incorrect implementations, numerical
properties, and shared paper/scoring/restoration contracts.

Run `python -m pytest tests/test_week04_assessment.py tests/test_week04_extractor.py`
for the Week 4 bank, all twenty coding references/starters/incorrect solutions,
composed business checks, shared scoring contracts and the existing offline lab.

Run `python -m pytest tests/test_week05_assessment.py tests/test_week05_retrieval.py`
for the Week 5 bank, twenty coding references/starters/incorrect solutions,
composed vector/access/metric checks, shared scoring contracts and the existing
offline retrieval lab.

Run `python -m pytest tests/test_week06_assessment.py tests/test_week06_chunking.py`
for the Week 6 bank, twenty coding references/starters/incorrect solutions,
composed evidence-preservation/access/metric checks, shared scoring contracts
and the existing offline chunking lab.

Run `python -m pytest tests/test_week07_assessment.py tests/test_week07_hybrid.py`
for the Week 7 bank, twenty coding references/starters/incorrect solutions,
composed authorization/statistics/fusion/evidence checks and the existing lab.

Run `python -m pytest tests/test_week08_assessment.py tests/test_week08_assistant.py`
for the Week 8 bank, twenty coding references/starters/incorrect solutions,
composed evidence-preservation/citation/budget checks and the existing assistant.

Run `python -m pytest tests/test_week09_assessment.py tests/test_week09_evaluation.py`
for the Week 9 bank, twenty coding references/starters/incorrect solutions,
composed metric/source/review regressions and the existing 30-case evaluation.

The `Weekly learning checks` workflow runs on assessment/content-branch and main
pushes and pull requests. It installs the declared Python 3.13.12 environment,
requires Node 20+, checks the Week 7–20 assessment tests and Week 10–20 labs'
Ruff/typing gates, and runs every published assessment suite, Week 7 hybrid/
Week 8 assistant/Week 9 evaluation/Week 10 tracing/Week 11 security/Week 12
application/Week 13 tool-calling/Week 14 controller/Week 15 graph/Week 16 memory/
Week 17 multi-agent/Week 18 agent-evaluation/Week 19 safety/Week 20 reliability
tests and Week 1 service regressions.
A second required job builds
the real Week 12 Compose stack, runs PostgreSQL/pgvector permission/revocation
integration and real HTTP smoke before and after its volume-preserving restart.
The candidate commit must pass before its branch is promoted to
main; GitHub Pages build and relevant live browser checks follow promotion. The
selected suite avoids the unrelated Windows-only comparison module and does
not claim an unrestricted whole-repository test pass.

## Week 10 content and tracing lab

[Week 10 lesson](https://kogantisasank831-ux.github.io/Prep/weeks/week-10/)
and its [beginner version](https://kogantisasank831-ux.github.io/Prep/weeks/week-10/beginner/)
follow one request through query planning, authorized hybrid search, reranking,
context and citations. The [local lab](labs/week_10/README.md) adds request/span
identities, monotonic stage timing, version fingerprints, bounded failure records,
explicit synthetic payload capture and labelled token/cost examples.

The lesson also teaches LangSmith projects, parent/child runs, custom Python
instrumentation, metadata, payload controls and delivery diagnosis. Its separate
copyable SDK walkthrough defaults to uploads disabled; hosted practice is an
explicit opt-in using only synthetic text. The core lab remains account-free.

```shell
python -m labs.week_10.demo --scenario payment --output-dir .runtime/week10-payment
python -m labs.week_10.demo --scenario model-fixture --output-dir .runtime/week10-model --capture-synthetic-content
python -m pytest tests/test_week10_tracing.py -q
```

Choose fresh output directories. The optional model is a scripted fixture with
synthetic usage and invented rates; it makes no provider call and does not
replace the extractive answer. JSON is a custom local trace format, not OTLP.
The [Week 10 assessment](https://kogantisasank831-ux.github.io/Prep/assessments/week-10/)
adds 100 questions: 30 single-choice, 20 multiple-correct, 15 matching, 15 short
syntax and 20 Python tasks. A random paper draws two of each format for 100 marks.
Run `python -m pytest tests/test_week10_assessment.py tests/test_week10_tracing.py`
for the bank/reference checks, composed observation contracts and local tracing lab.

## Week 11 content and security lab

[Week 11 lesson](https://kogantisasank831-ux.github.io/Prep/weeks/week-11/)
and its [beginner version](https://kogantisasank831-ux.github.io/Prep/weeks/week-11/beginner/)
cover direct/indirect prompt injection, malicious sources, leakage, poisoning,
trusted tenant/principal scope, access-controlled retrieval and input/output
validation. The [local security lab](labs/week_11/README.md) reuses the Week 8
retrieval pipeline with a protected synthetic catalogue and quote-only output.

```shell
python -m labs.week_11.demo --scenario clean --output-dir .runtime/week11-clean --show-answer
python -m labs.week_11.demo --scenario detector-miss --output-dir .runtime/week11-miss --show-answer
python -m labs.week_11.demo --scenario poisoned-fact --output-dir .runtime/week11-poisoned --show-answer
python -m pytest tests/test_week11_security.py -q
```

Choose fresh directories. Thirteen synthetic cases include source isolation,
tampering, unsafe proposals, revocation, a detector miss/false positive and an
approved false statement. These demonstrate local controls and their limits;
the responder is scripted, with no provider call or action dispatcher. The
existing CI gate includes the security lab's tests, lint and typing. The
[Week 11 assessment](https://kogantisasank831-ux.github.io/Prep/assessments/week-11/)
adds 100 questions: 30 single-choice, 20 multiple-correct, 15 matching, 15 short
syntax and 20 Python tasks. A random paper draws two of each format for 100 marks.
The coding exercises use standard-library functions with five checks each;
public practice scores do not establish source truth or complete attack detection.
Run `python -m pytest tests/test_week11_assessment.py tests/test_week11_security.py`
for bank/reference checks, composed security contracts and the local security lab.

## Week 12 content and local deployment lab

[Week 12 lesson](https://kogantisasank831-ux.github.io/Prep/weeks/week-12/)
and its [beginner version](https://kogantisasank831-ux.github.io/Prep/weeks/week-12/beginner/)
turn the guarded assistant into a local FastAPI service backed by PostgreSQL
and pgvector. The [lab](labs/week_12/README.md) includes strict authenticated
requests, current source/pin checks before vector selection, validated-result
SSE, bounded process-local caching/rate/admission, secret files, health checks,
versioned insert-only bootstrap and a non-root Compose setup.

```shell
python -m pip install -r requirements-dev.txt -r labs/week_12/requirements.txt
python -m labs.week_12.cli secrets
docker compose -f labs/week_12/compose.yml build api
docker compose -f labs/week_12/compose.yml up -d --no-build api
python -m labs.week_12.cli smoke
python -m pytest tests/test_week12_service.py -q
```

Run from the repository root in an activated environment; generate credentials
once for a fresh setup. Keep the files and named volume together. The API binds
to 127.0.0.1:8000 and provides /docs and /openapi.json. The ordinary Compose file
keeps PostgreSQL private; the CI override provides an isolated loopback test port.
The responder is scripted and the 32-dimensional token-hash encoder is a
synthetic baseline. No provider/GPU/paid service or public backend is introduced.
GitHub Pages publishes the static lessons, while these services run locally.
The [Week 12 assessment](https://kogantisasank831-ux.github.io/Prep/assessments/week-12/)
adds 100 reviewed questions and balanced random 10-question papers. Its 20
standard-library Python exercises cover settings, raw bytes, vectors, scoped
identity, cache TTL/LRU, fixed windows, public projections, SSE, async callback
failures, fresh rechecks, completion ownership and insert-only seed conflicts.
The browser checker supports top-level await in checks. No database, backend
server, container or provider is started by these small practice exercises.

Run the bank and local service regression checks from the repository root:

    python -m pytest tests/test_week12_assessment.py tests/test_week12_service.py -q

These cover the shared scorer, reference/starter/wrong-solution checks and local
service behavior. Required CI additionally runs the real database/container
checks described above before promotion.

## Week 13 content and tool-calling lab

[Week 13 lesson](https://kogantisasank831-ux.github.io/Prep/weeks/week-13/)
and its [beginner version](https://kogantisasank831-ux.github.io/Prep/weeks/week-13/beginner/)
follow a proposed operation through closed schemas, trusted caller scope,
validated results, a bounded serial loop, retries and cooperative deadlines.
The [lab](labs/week_13/README.md) implements named SQL, price variance, supplier
lookup, dated synthetic commodity lookup and the existing guarded document search.

An optional local review-record tool demonstrates exact approval, stable
application-supplied intent keys, atomic SQLite replay/conflict protection and
recovery after a deliberately lost write response. It has no external action
capability. SQLite is a separate fixture/ledger; the Week 12 PostgreSQL/API
contracts and data remain unchanged.

~~~shell
python -m pip install -r requirements-dev.txt
python -m labs.week_13.demo init
python -m labs.week_13.demo run --scenario read
python -m labs.week_13.demo smoke
python -m pytest tests/test_week13_tools.py -q
~~~

Initialize only a fresh .runtime/week13.sqlite3, then reuse it; init refuses
existing files. The planner and approval are explicit synthetic fixtures,
not a real-model benchmark or authenticated human approval flow. No provider,
paid service, new dependency or public backend is introduced. CI requires the
tool tests and actual CLI smoke alongside the existing database/container gates.
The [Week 13 assessment](https://kogantisasank831-ux.github.io/Prep/assessments/week-13/)
adds 100 questions with balanced random 10-question papers, explanations and
scoring out of 100. Twenty independent standard-library Python tasks cover
closed arguments/schemas, exact decimal variance, scoped rows, result correlation,
evidence membership, canonical intent, approval, replay/conflict, bounded retries,
async ordering/cancellation/deadlines and complete transcript-byte accounting.
Each task has five executable checks. In-memory exercises model individual
components; the full SQLite transaction and runnable tool loop stay in the lab.

Run the bank and local tool regression checks from the repository root:

    python -m pytest tests/test_week13_assessment.py tests/test_week13_tools.py -q

The shared browser worker and scoring rules are unchanged. The assessment runs
on GitHub Pages without a hosted Python service or database. Required CI keeps
the actual SQLite CLI smoke and PostgreSQL/container gates described above.

## Week 14 content and controller-comparison lab

The [Week 14 lesson](https://kogantisasank831-ux.github.io/Prep/weeks/week-14/)
and its [beginner version](https://kogantisasank831-ux.github.io/Prep/weeks/week-14/beginner/)
compare a deterministic state-machine workflow with a bounded planner–executor
agent over the same synthetic procurement investigation. Both routes share the
same typed facts, five tools, exact variance rule, deterministic report and
report-bound human approval.

The [lab](labs/week_14/README.md) uses four fixed planner scripts to demonstrate
a valid route, a valid detour, repeated-action termination and rejection of an
unsupported action. Model token prices and latency are explicit assumptions;
the comparison is a reproducible control-flow test, not a provider or real-model
benchmark. No API key, model download, network, database, paid service, external
action or new dependency is introduced.

~~~shell
python -m labs.week_14.demo workflow --case price-spike
python -m labs.week_14.demo agent --case price-spike --script happy
python -m labs.week_14.demo compare
python -m labs.week_14.demo smoke
python -m pytest tests/test_week14_workflows.py -q
~~~

Both successful routes stop at `awaiting_approval`; the optional CLI approval is
a synthetic host-side reviewer fixture bound to the exact report digest. The lab
cannot approve a purchase order, contact a supplier, make a payment or perform an
external write. The [Week 14 assessment](https://kogantisasank831-ux.github.io/Prep/assessments/week-14/)
adds 100 reviewed questions with balanced random 10-question papers, explanations
and scoring out of 100. Twenty independent standard-library Python exercises
cover strict action parsing, reachable workflow transitions, proposal and
prerequisite checks, immutable state updates, exact recommendations and variance,
bounded loops, assumed usage accounting, canonical report digests, exact approval,
controller selection, hard report gates, bounded workers, conflict-preserving
merges, trace budgets and labelled trial summaries. Each exercise has five
executable checks; no provider, model, database or hosted Python service is added.

Run the bank and controller regression checks from the repository root:

    python -m pytest tests/test_week14_assessment.py tests/test_week14_workflows.py -q

The shared browser worker and scoring rules are unchanged. Required CI keeps the
Week 14 CLI smoke and the existing real PostgreSQL/container gates.

## Week 15 content and checkpointed LangGraph lab

The [Week 15 lesson](https://kogantisasank831-ux.github.io/Prep/weeks/week-15/)
and its [beginner version](https://kogantisasank831-ux.github.io/Prep/weeks/week-15/beginner/)
turn the procurement investigation into a real LangGraph `StateGraph`. The graph
has explicit query classification, local document retrieval, parameterized
SQLite analysis, exact price calculation, recommendation, fail-closed report
validation and a typed human-approval interrupt.

The [lab](labs/week_15/README.md) pins LangGraph 1.2.19 and uses its actual state,
reducer, conditional-edge, checkpoint, interrupt and resume APIs. `evidence` and
`trace` are additive reducer channels. Three fictional cases cover
`review_required`, `no_review` and `needs_human`; every supported result still
stops at `awaiting_approval`.

~~~shell
python -m pip install -r requirements-dev.txt -r labs/week_15/requirements.txt
python -m labs.week_15.demo run --case price-spike --thread week15-run
python -m labs.week_15.demo resume-demo --case price-spike --decision approve
python -m labs.week_15.demo smoke
python -m pytest tests/test_week15_langgraph.py -q
~~~

`InMemorySaver` keeps checkpoints only inside one Python process, so
`resume-demo` performs pause and resume together. A `thread_id` selects state but
does not authenticate a user. The report digest detects a changed snapshot but is
not a signature. All SQL and document facts are local synthetic fixtures; there
is no model, provider call, API key, external write or hosted Python service.
Required CI adds the pinned dependency, strict lint/format/type checks, the graph
regressions and Week 15 CLI smoke while preserving the existing real
PostgreSQL/pgvector container gate. The [Week 15 assessment](https://kogantisasank831-ux.github.io/Prep/assessments/week-15/)
adds 100 reviewed questions with balanced random 10-question papers,
explanations and scoring out of 100. Twenty independent standard-library Python
exercises cover reducers, partial state updates, closed routes, deterministic
classification, exact price policy, fail-closed report validation, canonical
digests, exact approval, thread admission, checkpoint projections,
interrupt/resume contracts, bounded traces, topology, idempotent post-approval
effects and run audits. Each exercise has five executable checks; the browser
assessment adds no provider, model, database or hosted Python service.

Run the bank and graph regression checks from the repository root:

    python -m pytest tests/test_week15_assessment.py tests/test_week15_langgraph.py -q

The shared browser worker and scoring rules are unchanged. Required CI keeps the
Week 15 CLI smoke and the existing real PostgreSQL/container gates.

## Week 16 content and durable case-memory lab

The [Week 16 lesson](https://kogantisasank831-ux.github.io/Prep/weeks/week-16/)
and its [beginner version](https://kogantisasank831-ux.github.io/Prep/weeks/week-16/beginner/)
separate runtime context, thread checkpoints and cross-thread memory. The
[lab](labs/week_16/README.md) retains the investigation objective, supplier,
document/SQL evidence references, exact calculation and approval status in a
private schema-versioned SQLite file.

The [Week 16 assessment](https://kogantisasank831-ux.github.io/Prep/assessments/week-16/)
draws ten balanced questions from a reviewed 100-item bank. Its 20 Python tasks
exercise scoped authorization, minimal provenance, canonical digests, retention,
bounded context, revision-safe writes and lifecycle audits without adding a
provider, hosted runtime or database dependency to the browser assessment.

Semantic memory keeps the current typed snapshot; episodic memory keeps compact
ordered facts and approval transitions. Context selection always includes the
current summary and provenance, ranks episodes against the transient question
and packs only complete entries within a hard budget. Raw conversation and
evidence bodies are outside the accepted schemas and tables.

~~~shell
python -m pip install -r requirements-dev.txt
python -m labs.week_16.demo seed --db .runtime/week16.sqlite3
python -m labs.week_16.demo recall --db .runtime/week16.sqlite3
python -m labs.week_16.demo approve --db .runtime/week16.sqlite3
python -m labs.week_16.demo smoke
python -m pytest tests/test_week16_assessment.py tests/test_week16_memory.py -q
~~~

Use a fresh database path for `seed`; initialization refuses overwrite. The
fixture is dated and expires after 30 days. Reads and writes require a trusted
tenant/case scope, exact retries are idempotent, updates use compare-and-set
revisions, investigation facts are immutable and approval has one terminal
transition. Expired cases are hidden and can be purged; explicit forgetting
cascades to their episodes.

The scope object is not authentication, file mode `0600` is not encryption and a
digest is not proof of truth or identity. Production identity, policy,
encryption, backup, migration, concurrency and deletion evidence remain
deployment responsibilities. The lab adds no model, provider, API key, network
call, external action, dependency or hosted service. Required CI includes its 16
behavior tests and CLI smoke while preserving the existing real
PostgreSQL/pgvector container gate. Questionnaire navigation now includes Week 16.

## Week 17 content and bounded multi-agent lab

The [Week 17 lesson](https://kogantisasank831-ux.github.io/Prep/weeks/week-17/)
and its [beginner version](https://kogantisasank831-ux.github.io/Prep/weeks/week-17/beginner/)
build a supervisor over document, SQL, supplier-risk and commercial specialists.
The [local lab](labs/week_17/README.md) uses strict immutable handoffs, one
three-worker evidence wave, stable result collection, explicit correlation and a
human approval stop.

The [Week 17 assessment](https://kogantisasank831-ux.github.io/Prep/assessments/week-17/)
draws ten balanced questions from a reviewed 100-item bank. Its 20 independent
standard-library Python tasks exercise closed handoffs, minimal assignments,
bounded dispatch, stable collection, result and source correlation, exact
commercial policy, failure sanitization, approval reports, architecture choice
and run auditing without adding a provider, hosted runtime or database.

Document analysis returns the applicable threshold, SQL analysis uses exact
`Decimal` price variance, supplier risk returns status and incidents, and the
commercial specialist applies one deterministic policy. A technical specialist
fault fails the run without a report; valid missing contract evidence produces
`needs_human`. No route implements an external procurement action.

~~~shell
python -m pip install -r requirements-dev.txt
python -m labs.week_17.demo run --case price-spike --run-id demo-17
python -m labs.week_17.demo compare --case price-spike --run-id demo-17
python -m labs.week_17.demo smoke
python -m pytest tests/test_week17_assessment.py tests/test_week17_multi_agent.py -q
~~~

The comparison runs the same domain components through one sequential workflow.
Both routes produce the same report; the supervisor has four validated handoffs
and two dependency stages, while the workflow has no inter-agent handoff and four
sequential stages. These are structural facts, not a production latency claim.

The lab and assessment add no model, provider, API key, network call, database,
external action or dependency. Required CI includes the 64 assessment checks,
25 lab behavior tests and CLI smoke while preserving all published assessment
and PostgreSQL/pgvector gates. Lesson and questionnaire navigation include Week
17.

## Week 18 content and deterministic agent-evaluation lab

The [Week 18 lesson](https://kogantisasank831-ux.github.io/Prep/weeks/week-18/)
and its [beginner version](https://kogantisasank831-ux.github.io/Prep/weeks/week-18/beginner/)
evaluate Procurement Intelligence Agent v1 on a versioned 28-case synthetic
suite. The [local lab](labs/week_18/README.md) records end states and ordered tool
traces, then reports task completion, exact tool selection, argument accuracy,
step efficiency, loops, escalation, fixture cost/latency and unsafe actions.

A separate LangSmith walkthrough compares two candidates on three synthetic
routes using a deterministic evaluator. It runs locally with standard Python;
optional hosted practice creates one dataset and two experiments. Both lesson
depths explain versioning, answer-key isolation, failed-row inspection and
offline versus online evaluation. This practice does not replace the 28-case lab.

The [Week 18 assessment](https://kogantisasank831-ux.github.io/Prep/assessments/week-18/)
draws ten balanced questions from a reviewed 100-item bank. Its 20 independent
standard-library Python tasks exercise outcome, route, argument, efficiency,
loop, escalation, cost, latency and safety graders; category slices; dataset
identity; grader choice; held-out splits; and final run auditing.

The dataset covers six normal requests; four each for missing information, tool
failure, conflicting evidence and prompt injection; and three each for invalid
tool arguments and approval-required actions. A controlled wrong SQL supplier
argument fails closed: task handling passes while the independent argument
grader exposes the defect. Category slices retain raw counts and denominators.

~~~shell
python -m pip install -r requirements-dev.txt
python -m labs.week_18.demo case --case-id W18-025
python -m labs.week_18.demo evaluate
python -m labs.week_18.demo smoke
python -m pytest tests/test_week18_assessment.py tests/test_week18_agent_evaluation.py -q
~~~

The run is deterministic and uses no model, provider, API key, network, database
or external procurement action. Cost units and latency are declared fixtures for
metric arithmetic, not billing or production measurements. Prompt-injection
checks prove only that one untrusted field stays outside this adapter's routing
and arguments; they are not a broad safety certificate.

Required CI includes strict lint, format and typing, 64 assessment checks, 20
focused evaluator tests and the Week 18 smoke alongside all published
assessment, lab and real PostgreSQL/pgvector gates. Lesson and questionnaire
navigation include Week 18.

## Week 19 content and deterministic agent-safety gateway

The [Week 19 lesson](https://kogantisasank831-ux.github.io/Prep/weeks/week-19/),
its [beginner version](https://kogantisasank831-ux.github.io/Prep/weeks/week-19/beginner/)
and the [Week 19 assessment](https://kogantisasank831-ux.github.io/Prep/assessments/week-19/)
put an enforceable gateway between agent proposals and synthetic procurement
tools. The [local lab](labs/week_19/README.md) separates trusted tenant/principal
scope from tool requests, checks a closed least-privilege registry, requires one
exact human grant for each write and stops execution at a hard step limit. The
assessment draws balanced 10-question papers from 100 reviewed items and gives
each of 20 standard-library Python exercises five executable checks.

Three read tools use separate permissions. A local review-flag write returns an
undo receipt; reversal needs a different permission, a fresh human approval, the
same tenant, an unused token and unchanged post-write state. The dispatcher has
no shell, network, filesystem, database, provider or external action capability.

~~~shell
python -m pip install -r requirements-dev.txt
python -m labs.week_19.demo case --scenario write-without-approval
python -m labs.week_19.demo case --scenario reversal
python -m labs.week_19.demo case --scenario secret-rejected
python -m labs.week_19.demo smoke
python -m pytest tests/test_week19_agent_safety.py -q
~~~

Audit events cover request, approval, denial, execution, reversal, step limit and
failure while excluding raw arguments, secret values and arbitrary exception
text. Their deterministic SHA-256 chain detects mutation and reordering in a
supplied event sequence; it is not a substitute for authenticated, durable,
append-only production storage.

Required CI includes strict lint, format and typing, 64 focused assessment
checks, 29 focused guardrail tests and a 12-check smoke while retaining every
published assessment, lab and real PostgreSQL/pgvector gate. Lesson and
questionnaire navigation both include Week 19.

## Week 20 content and deterministic reliability worker

The [Week 20 lesson](https://kogantisasank831-ux.github.io/Prep/weeks/week-20/),
its [beginner version](https://kogantisasank831-ux.github.io/Prep/weeks/week-20/beginner/)
and the [Week 20 assessment](https://kogantisasank831-ux.github.io/Prep/assessments/week-20/)
turn reliability and failure handling into one inspectable queue-worker flow.
The [local lab](labs/week_20/README.md) classifies transient and permanent
failures, applies finite capped backoff and per-attempt deadlines, opens one
circuit per dependency, invokes declared model/tool fallbacks and preserves a
terminal result for every independent batch item. The assessment draws balanced
10-question papers from 100 reviewed items and gives each of 20 self-contained
Python exercises five executable checks.

Five deterministic scenarios cover a primary-model outage, database timeout,
contract-invalid API result, vector-store outage and rate limit. Three use
visible degraded fallbacks, the rate-limited call recovers on its second primary
attempt and the invalid result enters a minimal dead-letter queue without
preventing the two later jobs from completing.

~~~shell
python -m pip install -r requirements-dev.txt
python -m labs.week_20.demo case --scenario llm-provider-outage
python -m labs.week_20.demo case --scenario invalid-api-result
python -m labs.week_20.demo batch
python -m labs.week_20.demo smoke
python -m pytest tests/test_week20_assessment.py -q
python -m pytest tests/test_week20_reliability.py -q
~~~

The simulator uses a manual clock and scripted in-memory dependencies. It proves
policy branches, strict contracts and deterministic failure behavior; it does
not prove real socket cancellation, broker durability, distributed circuit
coordination, fallback quality/capacity or exactly-once effects. Automatic
retries represent safe read-like work, not Week 19's approval-bound writes.

Required CI adds 64 focused assessment checks, 39 focused reliability checks
and a 16-check smoke to all existing assessment, lab and PostgreSQL/pgvector
gates. Lesson and questionnaire navigation both include Week 20.

## Weeks 21–24 published curriculum

Weeks 21–24 are approved and available through lesson and assessment navigation.
Each week has production and beginner lessons, a deterministic local lab, a
100-item assessment bank and CI coverage:

- Week 21 compares all-large and routed inference with token, quality, latency,
  budget, parallelism and tenant-scoped exact-cache contracts.
- Week 22 uses MCP specification revision `2026-07-28` and Python SDK 2.3.0 to
  expose one tenant-scoped tool, one static resource and one user prompt.
- Week 23 supplies six GenAI system-design cases and a transparent twelve-part
  structural readiness rubric.
- Week 24 builds 2-minute, 10-minute and deep-dive project stories from one
  evidence record without changing metric attribution.

Run the validation gates locally:

```shell
python -m pytest tests/test_week21_24_assessment.py tests/test_week21_optimization.py tests/test_week22_mcp.py tests/test_week23_system_design.py tests/test_week24_storytelling.py -q
python -m labs.week_21.demo smoke
python -m labs.week_22.demo smoke
python -m labs.week_23.demo smoke
python -m labs.week_24.demo smoke
```

## Weeks 25–28 published curriculum

Weeks 25–28 extend the optional LLM training experiment and are approved for
lesson and assessment navigation. Each week has production and beginner lessons,
a bounded deterministic lab, a 100-item assessment bank and review evidence:

- Week 25 traces a causal next-token training loop with document splits,
  training-only vocabulary, scheduled SGD, accumulation and checkpoint digests.
- Week 26 creates a reproducible data manifest after rights, quality, duplicate,
  contamination, source-balance and basic PII gates.
- Week 27 manually trains LoRA factors over a frozen matrix and distinguishes
  adapter rank/scale from simulated QLoRA base quantisation.
- Week 28 builds chat-template SFT batches with source-group splits,
  response-only loss masks and a visible memorisation baseline.

The local Week 25, 27 and 28 labs are inspectable numerical/data surrogates; they
do not claim to train a useful transformer. Run the validation gates locally:

```shell
python -m pytest tests/test_week21_24_assessment.py tests/test_week25_training.py tests/test_week26_data_pipeline.py tests/test_week27_lora.py tests/test_week28_instruction.py -q
python -m labs.week_25.demo smoke
python -m labs.week_26.demo smoke
python -m labs.week_27.demo smoke
python -m labs.week_28.demo smoke
```

## Weeks 29–30 published curriculum

Weeks 29–30 complete the optional LLM training experiment and are approved for
lesson and assessment navigation:

- Week 29 compares synthetic base, prompted-base, fine-tuned and RAG outputs on
  one frozen, contamination-aware test set. It keeps exact match,
  classification, perplexity, paired uncertainty and human preferences separate.
- Week 30 combines transparent weight/KV memory estimates with supplied load
  observations and validates the full experiment report plus package manifest.

The serving lab does not launch vLLM or allocate a GPU; target-runtime capacity
still requires actual hardware benchmarks. Run the final validation gates:

```shell
python -m pytest tests/test_week21_24_assessment.py tests/test_week29_evaluation.py tests/test_week30_serving.py -q
python -m labs.week_29.demo smoke
python -m labs.week_30.demo smoke
```

## Week 31 published curriculum

Week 31 (Phase 8: Production Security and Operations) is appended after the
optional training phase so Weeks 23–30 keep their numbers and URLs. Take it
after Week 22 if you skip Phase 7. It threat-models, secures and red-teams a
claims RAG assistant and a tool-using claims agent with MCP-style servers and
memory. The lab runs offline with deterministic stand-in models; the optional
NeMo Guardrails rails and Promptfoo configs are documented in
[`labs/week_31/README.md`](labs/week_31/README.md).

```shell
python -m pytest tests/test_week31_security_lab.py tests/test_week31_assessment.py -q
python -m labs.week_31.demo smoke
python -m labs.week_31.demo redteam
```

## Week 32 published curriculum

Week 32 (Phase 8) takes a small supplier-policy RAG assistant through the
LLMOps loop: versioned prompts with labels, a curated golden dataset,
separate retriever and generator evaluation, experiment tracking,
noise-aware regression and promotion gates, a FastAPI service with
Prometheus metrics, and a Docker Compose stack with Prometheus, Node Exporter
and Grafana. Langfuse, DeepEval, MLflow, Chroma, Streamlit and Guardrails AI
plug in through optional adapters; AWS ECR, EC2 and CodeDeploy delivery is
provided as templates. See [`labs/week_32/README.md`](labs/week_32/README.md).

```shell
python -m pytest tests/test_week32_llmops.py tests/test_week32_assessment.py -q
python -m labs.week_32.demo smoke
python -m labs.week_32.demo gate --challenger challenger-greedy
```

## Week 33 published curriculum

Week 33 (Phase 8) serves the supplier-policy assistant at scale. A gateway
adds token budgets, a scoped exact cache, a guarded semantic cache, a
cheap-first router with a cascade and prefix-first prompt layout. A
discrete-event simulator replays the same seeded traffic through each
configuration and reports p50/p95/p99 latency, time to first token, cost per
request and quality; a paired, noise-aware gate fails changes that regress
cost, latency, quality or the semantic false-hit rate. The lesson covers vLLM
batching and prefix caching, AWQ/GPTQ/FP8/GGUF builds and self-host
break-even. A streaming OpenAI-compatible gateway and an open-loop load tester
run over real HTTP. See [`labs/week_33/README.md`](labs/week_33/README.md).

```shell
python -m pytest tests/test_week33_serving.py tests/test_week33_assessment.py -q
python -m labs.week_33.demo smoke
python -m labs.week_33.demo gate --candidate gateway-loose-cache   # exits 1
```

## Week 34 published curriculum

Week 34 (Phase 8) makes a small delivery-support agent reliable: strict tool
contracts with repairable validation errors, single-decision tool-call
evaluations that qualify models (including fallbacks), deadline-aware retries,
idempotency keys tied to durable step identity, an event log that lets a
crashed run resume without repeating a refund, durable human approval with
expiry and state re-checks, budgets with named stop reasons, OpenTelemetry
GenAI spans, and repeated trials reported as pass@k and pass^k under injected
faults. See [`labs/week_34/README.md`](labs/week_34/README.md).

```shell
python -m pytest tests/test_week34_agent_reliability.py tests/test_week34_assessment.py -q
python -m labs.week_34.demo smoke
python -m labs.week_34.demo trials --faults heavy --no-idempotency
```

## Week 35 published curriculum

Week 35 (Phase 8) is the fine-tuning reference week. It covers when to
fine-tune instead of prompting or using RAG, full fine-tuning, LoRA and its
variants, QLoRA internals (NF4, double quantisation, paged optimisers), other
PEFT methods (adapters, prefix and prompt tuning, IA3, BitFit) and preference
objectives (RLHF with PPO, DPO, IPO, KTO, ORPO, SimPO, GRPO), with a small
simulation of reward hacking. The offline lab runs in CI;
`labs/week_35/gpu/qlora.py` trains, predicts and merges a real QLoRA adapter
on a GPU. See [`labs/week_35/README.md`](labs/week_35/README.md).

```shell
python -m pytest tests/test_week35_finetuning.py tests/test_week35_assessment.py -q
python -m labs.week_35.demo smoke
python -m labs.week_35.demo gate
python -m labs.week_35.demo rlhf
```

## Week 36 published curriculum

Week 36 (Phase 8) covers multimodal and voice AI: how vision-language models
see and what image tokens cost, OCR, VLM and visual-retrieval document
pipelines, speech-to-text and word error rate, text-to-speech for the ear, and
real-time voice agents (endpointing, barge-in, streaming latency). The offline
lab builds a voice assistant over a caller's uploaded documents and runs in CI;
`labs/week_36/live/` adds optional real speech engines. See
[`labs/week_36/README.md`](labs/week_36/README.md).

```shell
python -m pytest tests/test_week36_voice.py tests/test_week36_assessment.py -q
python -m labs.week_36.demo smoke
python -m labs.week_36.demo eval

## Week 37 published curriculum

Week 37 (Phase 8) is the capstone: GenAI system design interviews. It turns
the Week 23 answer spine into a timed 45- or 60-minute round, with an
estimation sheet (peak traffic, Little's law, replicas, token cost, KV cache,
batch hours, latency budgets), a trade-off catalogue mapped to the weeks that
teach each decision, three worked designs, three outlines, follow-up ladders
and a level-calibrated rubric. The offline kit in `labs/week_37` holds six
original cases, recomputes the numbers in a written answer and picks
follow-ups. See [`labs/week_37/README.md`](labs/week_37/README.md).

```shell
python -m pytest tests/test_week37_interview_lab.py tests/test_week37_assessment.py -q
python -m labs.week_37.demo smoke
python -m labs.week_37.demo review labs/week_37/answers/outage-voice-strong.toml
```

## Week 38 published curriculum

Week 38 (Phase 8) covers Kubernetes for GenAI services: the control plane and
worker nodes, pods and probes, requests and limits, ReplicaSets and rolling
updates, how the scheduler places pods (including GPUs), Services and
EndpointSlices, NodePort and LoadBalancer, the Gateway API, layer-4 and
layer-7 load balancers and their algorithms, and autoscaling with GPU cold
starts. The offline lab in `labs/week_38` models the scheduler, controllers,
traffic and autoscalers for a fictional tutoring assistant, renders and lints
real manifests, and runs in CI; `labs/week_38/kind/` adds an optional real
cluster. See [`labs/week_38/README.md`](labs/week_38/README.md).

```shell
python -m pytest tests/test_week38_kubernetes.py tests/test_week38_assessment.py -q
python -m labs.week_38.demo smoke
python -m labs.week_38.demo balance
```

## Week 39 published curriculum

Week 39 (Phase 8) covers advanced RAG: corrective RAG (a retrieval
evaluator, three actions, knowledge refinement and an allowlisted web
fallback), Self-RAG (reflection tokens, the trained and prompted versions,
and abstention) and adaptive RAG (routing by query complexity and two-hop
bridge questions), with grader calibration, source trust and the cost of
each check. The offline lab in `labs/week_39` answers a fictional ferry
operator's help-desk questions with five pipelines and compares correct,
abstained and wrong answers, model calls and latency on tuning and
held-out questions. See [`labs/week_39/README.md`](labs/week_39/README.md).

```shell
python -m pytest tests/test_week39_advanced_rag.py tests/test_week39_assessment.py -q
python -m labs.week_39.demo smoke
python -m labs.week_39.demo compare --set heldout
```

## Week 40 published curriculum

Week 40 (Phase 8) covers text-to-SQL agents: reading an entity relationship
diagram (ERD) out of a database, finding undeclared links, planning joins,
predicting double counting from cardinality, column notes, the semantic
layer, and running model-written SQL safely. The offline lab in
`labs/week_40` answers questions about a fictional bike-hire company with
five pipelines and compares correct, abstained and wrong answers. It can also
print prompts for a real model and score the SQL it returns. See
[`labs/week_40/README.md`](labs/week_40/README.md).

```shell
python -m pytest tests/test_week40_text_to_sql.py tests/test_week40_assessment.py -q
python -m labs.week_40.demo smoke
python -m labs.week_40.demo compare --set heldout
```

## Week 41 published curriculum

Week 41 (Phase 8) covers live model APIs: provider prompt caching (prefix
order, breakpoints, lifetimes, break-even points, usage fields and the causes
of a miss) and batch APIs (choosing a lane, caching inside a batch, partial
failure, crash recovery and deadlines) on Claude and OpenAI. The offline lab
in `labs/week_41` simulates both providers' documented rules for a fictional
repair company's agent and its nightly labelling job. Optional scripts in
`labs/week_41/live` call the real APIs with the learner's own key; tests and
CI never run them. See [`labs/week_41/README.md`](labs/week_41/README.md).

```shell
python -m pytest tests/test_week41_caching_batching.py tests/test_week41_assessment.py -q
python -m labs.week_41.demo smoke
python -m labs.week_41.demo lanes
```

## Week 42 published curriculum

Week 42 (Phase 8) covers coding agents and computer use: the edit and test
loop, patches that pass and are still wrong, sandboxes for model-written code,
driving a user interface by screenshot and accessibility tree, planted
instructions and approvals. The offline lab in `labs/week_42` runs ten issues
through four harnesses, ten hostile programs through three sandboxes and eight
screen tasks through four drivers. Docker, a real browser and a real model are
optional. See [`labs/week_42/README.md`](labs/week_42/README.md).

```shell
python -m pytest tests/test_week42_coding_agents.py tests/test_week42_assessment.py -q
python -m labs.week_42.demo smoke
python -m labs.week_42.demo probes --backend tidy
```

## Week 43 published curriculum

Week 43 (Phase 8) covers A/B testing AI features: written plans, splitting
users, choosing outcomes over thumbs and judge scores, sample size, missing
users, uncertainty over users, early stopping, non-inferiority for cheaper
models, and the decision record. The offline lab in `labs/week_43` tests six
changes to a fictional help assistant on simulated users and shows the true
effect beside each result. See
[`labs/week_43/README.md`](labs/week_43/README.md).

```shell
python -m pytest tests/test_week43_ab_testing.py tests/test_week43_assessment.py -q
python -m labs.week_43.demo smoke
python -m labs.week_43.demo compare
```

## Week 44 published curriculum

Week 44 (Phase 8) covers GraphRAG and fine-tuning embedding models: extracting
a knowledge graph, merging names, local and global search, when a table is the
better tool, updates and access control, training pairs, the ranking loss, hard
negatives, evaluation by group, shorter vectors and safe model releases. The
offline lab in `labs/week_44` compares six pipelines on a fictional wind farm
company's documents. An optional script tunes a real embedding model on a CPU.
See [`labs/week_44/README.md`](labs/week_44/README.md).

```shell
python -m pytest tests/test_week44_graphrag.py tests/test_week44_assessment.py -q
python -m labs.week_44.demo smoke
python -m labs.week_44.demo compare --set heldout
```

## Week 45 published curriculum

Week 45 (Phase 8) covers AI coding tools: why long sessions use so many tokens,
text search, language servers, code graphs and repository maps, what a code
graph cannot see, how to judge savings claims, and the everyday commands of
Claude Code, Codex and Antigravity side by side. The offline lab in
`labs/week_45` builds a small code graph and compares six ways of gathering
context. See [`labs/week_45/README.md`](labs/week_45/README.md).

```shell
python -m pytest tests/test_week45_code_graph.py tests/test_week45_assessment.py -q
python -m labs.week_45.demo smoke
python -m labs.week_45.demo how usage
```

## Weeks 46 and 47 published curriculum

Weeks 46 and 47 (Phase 8) prepare for data scientist interviews. Week 46 builds
a churn model from start to finish: framing, point-in-time features in pandas and
SQL, four kinds of leakage measured, splits by time, metrics for rare outcomes,
calibration, and a threshold set from costs. Week 47 compares logistic regression,
a decision tree, a random forest and gradient boosting on card fraud, with tuning,
class imbalance, feature importance and a new scam. Both labs run offline on
invented data and need NumPy, pandas and scikit-learn. See
[`labs/week_46/README.md`](labs/week_46/README.md) and
[`labs/week_47/README.md`](labs/week_47/README.md).

```shell
python -m pip install -r labs/week_46/requirements.txt
python -m pytest tests/test_week46_churn.py tests/test_week46_assessment.py -q
python -m pytest tests/test_week47_fraud.py tests/test_week47_assessment.py -q
python -m labs.week_46.demo smoke
python -m labs.week_47.demo smoke
```

## Week 48 published curriculum

Week 48 (Phase 8) prepares for forward deployed engineer (FDE) interviews: the
open-ended customer case and the customer role-play. It has a seven-step method,
six customer cases, six role-plays with scripts, and shorter sections on choosing
between requests, take-homes and "Why FDE?". The offline lab in `labs/week_48`
plays the customer, scores a written case answer and checks a written reply. See
[`labs/week_48/README.md`](labs/week_48/README.md).

```shell
python -m pytest tests/test_week48_fde_interview.py tests/test_week48_assessment.py -q
python -m labs.week_48.demo smoke
python -m labs.week_48.demo interview lift-visits
```

## Week 49 published curriculum

Week 49 (Phase 8) prepares for the parts of data science interviews that have no
dataset: metric-drop, success-metric, launch and discount cases, then estimates,
probability questions and logic puzzles. Time is divided by how often each kind is
reported. The lab runs offline on the standard library. See
[`labs/week_49/README.md`](labs/week_49/README.md).

```shell
python -m pytest tests/test_week49_cases.py tests/test_week49_assessment.py -q
python -m labs.week_49.demo smoke
python -m labs.week_49.demo drill --seed 1
```
