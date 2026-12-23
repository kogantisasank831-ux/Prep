---
layout: "week"
status: "approved"
version: "1.10.0"
last_reviewed: "2026-12-23"
header_context: "Interview preparation"
back_label: "Interview prep"
back_url: "/interview-prep/"
toc_heading: "Interview sections"
pagination_label: "Interview prep hub"
pagination_url: "/interview-prep/"
title: "AI and Data Science interview preparation"
description: "Role-specific interview banks and compact revision guides for AI Engineer, Agentic AI Engineer, Senior Data Scientist, and Data Science Technical Lead roles."
summary: "Convert the validated learning roadmap into concise revision, spoken answers, system-design reasoning, and project evidence."
permalink: "/interview-prep/"
kicker_primary: "Interview conversion"
kicker_secondary: "Role banks · Cheat sheets"
current_label: "Interview prep hub"
---
## Start with your target role

| Role bank | Best for | Current coverage |
| --- | --- | --- |
| [Agentic AI Engineer]({{ '/interview-prep/roles/agentic-ai-engineer/' | relative_url }}) | AI Engineer, GenAI Engineer, Agentic AI Engineer | Production LLM, RAG and agent engineering, backends, GPU platforms, testing, fine-tuning, multimodal and architecture mocks |
| [Data Science Technical Lead]({{ '/interview-prep/roles/data-science-technical-lead/' | relative_url }}) | Data Science Lead, Technical Lead, Applied AI Lead | Hiring and mentoring, roadmaps and stakeholders, delivery, data strategy and ROI, plus ML/LLM decisions and governance |
| [Senior Data Scientist]({{ '/interview-prep/roles/senior-data-scientist/' | relative_url }}) | Senior Data Scientist, Applied Scientist | Statistics, experimentation, causal and Bayesian methods, survival analysis, product metrics, optimization and impact |

Each role bank now contains 200 guided questions across Batches 1–10, with strong-answer signals, a spoken model answer, a deeper follow-up probe with its answer, and direct revision links. Batch 10 adds Foundation and hands-on Python, SQL, and statistics practice. Each role also has its own sections: engineering platforms and multimodal systems for the Agentic AI Engineer, people, roadmap, delivery, and ROI leadership for the Technical Lead, and causal, Bayesian, survival, metric-design, and optimization work for the Senior Data Scientist. All ten batches are approved. Stable IDs let you track weak areas and support later random-paper conversion.

The complete 40-topic revision collection now has its own [Cheat Sheets hub]({{ '/cheat-sheets/' | relative_url }}), grouped into 10 batches from core foundations through specialized modeling and AI platform engineering.

## Follow a study plan

Short on time? The [12-week interview study plan]({{ '/interview-prep/study-plan/' | relative_url }}) covers data scientist, agentic AI engineer and forward deployed engineer interviews in 4 to 6 hours a week, and says what to skip.

## Timed interview builds

[Timed interview builds]({{ '/interview-prep/timed-builds/' | relative_url }}) are six longer coding exercises of 45 to 90 minutes, such as building a Q&A system with its own eval set or fixing an agent that loops forever. Each has a starter, hidden checks, a model solution and follow-up questions. Two are for rounds where AI is allowed.

## Customer-facing roles

Applying as a forward deployed engineer, or for a role that works directly with customers? [Week 48]({{ '/weeks/week-48/' | relative_url }}) covers the open-ended customer case and the role-play, with six cases, six scripted conversations and a lab that plays the customer.

## Batch 1 cheat sheets

| Revision sheet | Use it for |
| --- | --- |
| [Python]({{ '/interview-prep/cheat-sheets/python/' | relative_url }}) | Coding, debugging, concurrency, APIs, tests and production practices |
| [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }}) | Query correctness, joins, windows, analytics, transactions and optimization |
| [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }}) | Probability, estimation, inference, power, experiments and causal interpretation |
| [Machine-learning fundamentals]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }}) | Framing, algorithms, metrics, validation, leakage, deployment and monitoring |

## Batch 2 cheat sheets

| Revision sheet | Use it for |
| --- | --- |
| [Deep learning and neural networks]({{ '/interview-prep/cheat-sheets/deep-learning-neural-networks/' | relative_url }}) | Forward/backpropagation, losses, optimization, regularization, architectures and training failures |
| [Natural language processing]({{ '/interview-prep/cheat-sheets/nlp/' | relative_url }}) | Text data, tokenization, representations, classification, extraction, evaluation and multilingual systems |
| [Transformers]({{ '/interview-prep/cheat-sheets/transformers/' | relative_url }}) | Attention, masks, position, architecture families, KV cache, GQA/MQA and efficiency |
| [LLM and Generative AI]({{ '/interview-prep/cheat-sheets/llm-generative-ai/' | relative_url }}) | Generation, prompting, structured output, fine-tuning, evaluation, safety and serving decisions |

## Batch 3 cheat sheets

| Revision sheet | Use it for |
| --- | --- |
| [Embeddings and vector search]({{ '/interview-prep/cheat-sheets/embeddings-vector-search/' | relative_url }}) | Similarity, sparse/dense/hybrid retrieval, bi-encoders, reranking, ANN indexes, filtering and search failures |
| [Document ingestion, chunking, and indexing]({{ '/interview-prep/cheat-sheets/document-ingestion-chunking-indexing/' | relative_url }}) | Parsing, provenance, chunking, idempotency, updates, deletions, backfills and index operations |
| [RAG architecture, retrieval, and generation]({{ '/interview-prep/cheat-sheets/rag-architecture-retrieval-generation/' | relative_url }}) | Query transformation, staged retrieval, reranking, context assembly, grounded generation, citations and abstention |
| [RAG evaluation, security, and production]({{ '/interview-prep/cheat-sheets/rag-evaluation-security-production/' | relative_url }}) | Retrieval and generation metrics, release gates, prompt injection defenses, observability, SLOs and incidents |

## Batch 4 cheat sheets

| Revision sheet | Use it for |
| --- | --- |
| [Agent fundamentals and workflow patterns]({{ '/interview-prep/cheat-sheets/agent-fundamentals-workflow-patterns/' | relative_url }}) | Agent boundaries, tool contracts, state, memory, routing, multi-agent patterns, budgets and human approval |
| [LangGraph deep dive]({{ '/interview-prep/cheat-sheets/langgraph-deep-dive/' | relative_url }}) | Typed state, reducers, routing, fan-out, checkpoints, stores, interrupts, replay, caching and tests |
| [Agent frameworks and libraries comparison]({{ '/interview-prep/cheat-sheets/agent-frameworks-libraries-comparison/' | relative_url }}) | LangGraph, Google ADK, OpenAI Agents SDK, PydanticAI, DSPy, retrieval frameworks, Microsoft and NVIDIA layers |
| [Agent protocols, reliability, security, and evaluation]({{ '/interview-prep/cheat-sheets/agent-protocols-reliability-evaluation/' | relative_url }}) | MCP, A2A, identity, idempotency, retries, resilience, trajectory evaluation, SLOs and release gates |

## Batch 5 cheat sheets

| Revision sheet | Use it for |
| --- | --- |
| [AI/ML system design and production architecture]({{ '/interview-prep/cheat-sheets/ai-ml-system-design-production-architecture/' | relative_url }}) | Requirements, metric hierarchy, capacity estimates, control and serving planes, storage, APIs, queues, tenancy, security, reliability and rollout |
| [LLM inference and serving optimization]({{ '/interview-prep/cheat-sheets/llm-inference-serving-optimization/' | relative_url }}) | TTFT/TPOT, prefill/decode, GPU and KV memory, batching, caching, quantization, parallelism, engine selection, benchmarking and autoscaling |
| [MLOps, LLMOps, deployment, and lifecycle]({{ '/interview-prep/cheat-sheets/mlops-llmops-deployment-lifecycle/' | relative_url }}) | Reproducibility, lineage, registries, CI/CD/CT, prompt/index/agent lifecycle, containers, Kubernetes, deployment strategies and rollback |
| [AI production monitoring, cost, and capacity]({{ '/interview-prep/cheat-sheets/ai-production-monitoring-cost-capacity/' | relative_url }}) | Release lineage, observability, SLOs, drift, delayed labels, LLM/RAG/agent monitoring, telemetry quality, capacity, autoscaling and FinOps |

## Batch 6 cheat sheets

| Revision sheet | Use it for |
| --- | --- |
| [Data and distributed compute engineering]({{ '/interview-prep/cheat-sheets/data-distributed-compute-engineering/' | relative_url }}) | Workload contracts, execution boundaries, partitions, shuffles, skew, storage, Kafka, event time, exactly-once effects, backfills and distributed training |
| [AI security, privacy, and governance]({{ '/interview-prep/cheat-sheets/ai-security-privacy-governance/' | relative_url }}) | Threat modeling, injection, RAG and agent security, privacy, supply chain, red teaming, lifecycle governance, regulation and incidents |
| [AI technical leadership and product thinking]({{ '/interview-prep/cheat-sheets/ai-technical-leadership-product-thinking/' | relative_url }}) | Problem framing, AI alternatives, metrics, roadmaps, architecture, build-versus-buy, operating models, delegation, delivery and incident leadership |
| [Project deep dives, behavioral answers, and mock interviews]({{ '/interview-prep/cheat-sheets/project-deep-dive-behavioral-mock-interview/' | relative_url }}) | Project portfolio, truthful contribution, data and architecture defense, impact attribution, CARL+ stories, mock cases, scoring and practice |

## Batch 7 cheat sheets

| Revision sheet | Use it for |
| --- | --- |
| [Linear algebra, calculus, and optimization]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }}) | Shapes, vector geometry, rank, projections, eigen/SVD/PCA, gradients, backpropagation, optimizers, regularization, constraints and numerical stability |
| [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }}) | Estimands, power, randomization, A/A and SRM, CUPED, sequential decisions, switchbacks, DAGs and observational causal methods |
| [Data preparation, EDA, and feature engineering]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }}) | Grain, labels, splits, leakage, quality, missingness, encoding, temporal aggregates, imbalance, point-in-time features and monitoring |
| [Unsupervised learning and anomaly detection]({{ '/interview-prep/cheat-sheets/unsupervised-learning-anomaly-detection/' | relative_url }}) | Clustering, mixtures, dimensionality reduction, anomaly methods, scarce-label evaluation, thresholds, alert economics and operations |

## Batch 8 cheat sheets

| Revision sheet | Use it for |
| --- | --- |
| [Experimentation and causal inference — expanded]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }}) | Causal contracts, power, trustworthy telemetry, ratio metrics, variance reduction, sequential decisions, interference, observational identification and uplift |
| [Feature engineering and ML data validation — expanded]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }}) | Data identity, deployment-aligned splits, leakage, point-in-time features, validation layers, failure policy, drift and online/offline parity |
| [Time series and forecasting]({{ '/interview-prep/cheat-sheets/time-series-forecasting/' | relative_url }}) | Forecasting contracts, baselines, statistical/ML/global models, rolling-origin evaluation, metrics, uncertainty, hierarchy and production |
| [Recommendation, search, and ranking]({{ '/interview-prep/cheat-sheets/recommendation-search-ranking/' | relative_url }}) | Candidate generation, ranking, feedback and exposure, collaborative/two-tower models, metrics, counterfactual evaluation, cold start and reliability |

## Batch 9 cheat sheets

| Revision sheet | Use it for |
| --- | --- |
| [Linear algebra, calculus, and optimization — expanded]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }}) | Shapes and conditioning, eigen/SVD/PCA, derivatives and autodiff, optimizers, curvature, constraints, regularization and numerical stability |
| [Unsupervised learning and dimensionality reduction]({{ '/interview-prep/cheat-sheets/unsupervised-learning-dimensionality-reduction/' | relative_url }}) | Representation and distance, k-means, mixtures and EM, hierarchical/density/graph clustering, PCA, t-SNE/UMAP, stability and production |
| [Anomaly detection and rare-event modeling]({{ '/interview-prep/cheat-sheets/anomaly-detection-rare-event-modeling/' | relative_url }}) | Detection contracts, robust and learned methods, change points, imbalance, calibration, rare-event metrics, thresholds, backtests and alert operations |
| [Explainability, fairness, uncertainty, and model governance]({{ '/interview-prep/cheat-sheets/explainability-fairness-uncertainty-model-governance/' | relative_url }}) | Global/local explanations, uncertainty, calibration, conformal coverage, fairness harms and metrics, mitigation, evidence and release gates |

Use the [complete master index]({{ '/interview-prep/master-index/' | relative_url }}) to see the full topic backlog and expected depth for each role.

## Interview answer standard

A senior answer should normally cover:

1. the decision, user, and constraints;
2. assumptions and data or system boundaries;
3. the chosen approach and a credible baseline;
4. trade-offs and rejected alternatives;
5. evaluation and operational metrics;
6. failure handling, security, cost, and rollback where relevant;
7. measurable business or user impact;
8. what remains uncertain or unproven.

## Suggested weekly routine

| Session | Time | Work |
| --- | ---: | --- |
| Revision | 30 minutes | One cheat-sheet section and five recall prompts |
| Spoken practice | 45 minutes | Five role-bank questions, recorded |
| Deep dive | 45 minutes | One system/case question with trade-offs and metrics |
| Project evidence | 30 minutes | Add one example, number, failure, or lesson from your own work |

Once a week, swap the deep dive for a [timed build]({{ '/interview-prep/timed-builds/' | relative_url }}).

## Next review step

All nine planned interview-preparation batches are approved. Future changes should follow the same source, role-calibration, regression, approval, and publication gates.

> The Week 1–30 question banks remain learning checks. These interview banks deliberately test role performance, decision quality, communication, and production judgment.
