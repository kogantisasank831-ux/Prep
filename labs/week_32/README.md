# Week 32 LLMOps lab

One small supplier-policy RAG application, taken through the operational loop:
versioned prompts, a curated golden dataset, separate retriever and generator
evaluation, experiment tracking, noise-aware regression and promotion gates,
light guardrails, a FastAPI service with Prometheus metrics, a Streamlit front
end, a Docker Compose monitoring stack and AWS deployment templates.

Everything runs offline with the repository's normal dependencies. Real
services (Langfuse, DeepEval, MLflow, Chroma, Guardrails AI, AWS) plug in
through optional adapters; see `requirements-optional.txt`.

## Run it

```shell
python -m labs.week_32.demo golden      # synthesize, curate and review the golden set
python -m labs.week_32.demo evaluate    # champion metrics and per-case failures
python -m labs.week_32.demo gate --challenger challenger-wide    # exits 1: blocked
python -m labs.week_32.demo gate --challenger challenger-greedy  # exits 0: promoted
python -m labs.week_32.demo sync        # incremental knowledge-base update
python -m labs.week_32.demo smoke       # everything, as CI runs it
python -m pytest tests/test_week32_llmops.py -q
```

Serve it and open the front end:

```shell
uvicorn labs.week_32.service:app --port 8032
pip install streamlit && streamlit run labs/week_32/streamlit_app.py
```

Run the monitoring stack (API, Prometheus, Node Exporter, Grafana):

```shell
docker compose -f labs/week_32/deploy/compose.yml up --build
# Grafana http://localhost:3032 (user admin, password $GRAFANA_ADMIN_PASSWORD
# or change-me-locally), Prometheus http://localhost:9090
docker compose -f labs/week_32/deploy/compose.yml down -v
```

## Files

| File | What it shows |
| --- | --- |
| `prompts.py` | Versioned prompts, movable labels, strict compile, Langfuse source with local fallback |
| `golden.py` | Synthetic candidates, curation rules, human review, dataset fingerprint, DeepEval conversion |
| `retrieval.py` | Chunking, offline embeddings, in-memory and Chroma stores, incremental sync |
| `rag.py` | The pipeline under test and the offline `ScriptedModel` |
| `evaluation.py` | Retriever and generator metrics, failure classification, custom criteria, DeepEval test cases |
| `tracking.py` | Local JSON tracker and MLflow tracker with the same record |
| `gates.py` | Noise estimate, regression gate, promotion gate, paired wins and losses |
| `guards.py` | Input, retrieval and output checks with a fallback answer |
| `tracing.py` | Local span recorder and Langfuse tracer |
| `metrics.py`, `service.py` | Prometheus exposition and the FastAPI service |
| `experiments.toml`, `config.py` | One validated configuration file for every experiment |
| `deploy/` | Dockerfile, Compose stack, Prometheus alerts, Grafana dashboard, CodeDeploy bundle, GitHub Actions templates |

## Limits

The lexical metrics and `ScriptedModel` stand in for a judge model and an LLM
so the lab is deterministic. They are easier to fool than judge metrics and
must not be quoted as quality evidence for a real system. The AWS workflow and
CodeDeploy scripts are templates and were not run against an AWS account.
