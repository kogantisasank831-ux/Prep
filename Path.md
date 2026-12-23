
# Phase 1: Foundations for Applied GenAI

## Learning and assessment contract

Every week has two depths with different starting assumptions:

- The **beginner version** assumes the topic is new. It states prerequisites,
  introduces one idea at a time in plain language, follows one concrete example,
  and separates the core route from optional stretch material.
- The **production version** assumes basic familiarity or relevant experience. It
  focuses on trade-offs, failure modes, testing, operational limits and evidence
  that another engineer can review.

Weekly assessments check whether the learner understands the lesson: first by
recognising and explaining a concept, then by predicting behavior and applying
it to a small problem. Exact syntax remains a small, explicit part of technical
fluency; it is not a substitute for reasoning. These learning checks are separate
from the role-specific Data Scientist and AI Engineer interview banks and topic
cheat sheets that will be added after the weekly validation batches.

## Week 1 — Python for production AI systems

### Learn

* Functions, classes and modules
* Type hints
* Dataclasses and Pydantic models
* Exception handling
* Logging
* Iterators and generators
* Async programming fundamentals
* Writing reusable and testable code
* Basic unit testing with `pytest`

### Build

Create a small Python service that:

* Accepts a document
* Extracts text
* Validates inputs
* Produces structured JSON
* Logs failures
* Includes unit tests

### Interview preparation

Be ready to explain:

* Mutable versus immutable objects
* Generators versus lists
* Threads versus async
* Why type validation matters in LLM applications

---

## Week 2 — SQL and data modelling

### Learn

* Joins
* CTEs
* Window functions
* Subqueries
* Aggregations
* Date operations
* Database indexes
* Normalisation versus denormalisation
* Transaction fundamentals

### Build

Design a PostgreSQL database containing:

* Suppliers
* Purchase orders
* Products
* Contracts
* Deliveries
* Commodity prices

Write queries for:

* Supplier performance
* Price variance
* Delayed orders
* Monthly procurement spend
* Most reliable suppliers

### Interview preparation

Solve approximately:

* 8 medium SQL questions
* 2 product analytics SQL questions

---

## Week 3 — LLM foundations

### Learn

* Tokenisation
* Embeddings
* Transformer architecture
* Self-attention
* Positional information
* Pretraining
* Instruction tuning
* Context windows
* Temperature and sampling parameters
* Hosted versus open-weight models

### Build

Create a simple application that:

* Sends prompts to two different models
* Captures output, latency and token usage
* Compares output quality
* Stores results for later evaluation

### Interview preparation

Prepare explanations for:

* Why transformers replaced many recurrent architectures
* Why hallucinations occur
* Why larger context windows do not automatically produce better answers
* Embedding models versus generative models

---

## Week 4 — Prompting and structured output

### Learn

* System, user and tool messages
* Zero-shot and few-shot prompting
* Role prompting
* Structured outputs
* JSON schema validation
* Prompt versioning
* Retry strategies
* Prompt sensitivity

### Build

Create a procurement-document extractor that returns:

* Supplier name
* Product
* Unit price
* Quantity
* Delivery date
* Payment terms
* Currency
* Confidence or validation status

Use Pydantic or JSON Schema to validate the response.

### Interview preparation

Explain why structured outputs are preferable to parsing free-form LLM responses.

# Phase 2: RAG Engineering

## Week 5 — Embeddings and vector retrieval

### Learn

* Semantic embeddings
* Similarity measures
* Cosine similarity
* Dense retrieval
* Vector indexing
* Approximate nearest-neighbour search
* Embedding dimensionality
* Domain-specific embeddings

### Build

Create a basic semantic-search system over procurement documents.

Do not use an orchestration framework initially. Implement:

* Document loading
* Chunking
* Embedding
* Vector storage
* Top-k retrieval

### Interview preparation

Prepare answers for:

* How embedding models are evaluated
* Why semantically similar text may still retrieve incorrectly
* How top-k affects recall and noise

---

## Week 6 — Document parsing and chunking

### Learn

* Fixed-size chunking
* Overlapping chunks
* Sentence-based chunking
* Semantic chunking
* Structure-aware chunking
* Parent-child retrieval
* Metadata extraction
* Table and PDF challenges

### Build

Compare at least three chunking strategies on the same document collection.

Record:

* Retrieval quality
* Number of chunks
* Average chunk length
* Storage impact
* Answer quality

### Interview preparation

Answer:

> How would you choose the correct chunk size?

Your response should discuss document structure, retrieval unit, context budget and evaluation—not just a fixed number such as 500 tokens.

---

## Week 7 — Sparse and hybrid retrieval

### Learn

* BM25
* Keyword retrieval
* Dense versus sparse search
* Hybrid retrieval
* Score normalisation
* Reciprocal rank fusion
* Metadata filtering

### Build

Add BM25 to your project and compare:

* Dense retrieval
* Sparse retrieval
* Hybrid retrieval

Use procurement queries containing:

* Exact product codes
* Supplier names
* Commercial terms
* Semantic questions

### Interview preparation

Explain why dense search may perform poorly for product codes, abbreviations and exact identifiers.

---

## Week 8 — Reranking and context construction

### Learn

* Cross-encoder rerankers
* Bi-encoder versus cross-encoder
* Query rewriting
* Multi-query retrieval
* Context compression
* Deduplication
* Lost-in-the-middle problems

### Build

Add:

* Retrieval
* Reranking
* Deduplication
* Context formatting
* Source citations

Measure whether reranking improves the top retrieved documents.

### Project milestone

By the end of Week 8, you should have:

**Procurement Knowledge Assistant v1**

It should support document ingestion, hybrid retrieval, reranking, cited answers and basic logging.

# Phase 3: RAG Evaluation and Production Quality

## Week 9 — RAG evaluation fundamentals

### Learn

Separate evaluation into:

* Parsing quality
* Chunking quality
* Retrieval quality
* Context relevance
* Answer faithfulness
* Answer correctness
* Citation correctness

Understand:

* Precision@k
* Recall@k
* Mean reciprocal rank
* NDCG
* Exact match
* Semantic similarity
* LLM-as-judge
* Human evaluation

### Build

Create a test dataset with approximately:

* 30 questions
* Expected answers
* Relevant source documents
* Expected citations

Run your system and store the results.

### Interview preparation

Explain why evaluating only the final answer hides retrieval failures.

---

## Week 10 — Observability, tracing and LangSmith

### Learn

* Request tracing
* Prompt tracing
* Retrieval traces
* Tool traces
* Latency tracking
* Token usage
* Cost monitoring
* Failure classification
* Prompt and model versioning
* LangSmith projects, traces, runs and metadata
* Custom instrumentation with `traceable` and `tracing_context`
* Payload controls, sampling and trace-delivery troubleshooting

### Build

Add traces for:

* User query
* Rewritten query
* Retrieved documents
* Reranking results
* Prompt
* Model response
* Token consumption
* End-to-end latency

Complete the LangSmith walkthrough in the lesson: first run the synthetic
Python example with uploads disabled, then optionally inspect its parent/child
runs in a private LangSmith project. Keep the local JSON lab as an account-free
route. Distinguish trace collection from answer-quality evaluation.

### Interview preparation

Prepare a debugging workflow for:

> The assistant answered correctly last week but now answers incorrectly.

Explain how LangSmith differs from LangGraph, and why a successful trace does
not establish a correct answer.

---

## Week 11 — RAG security

### Learn

* Prompt injection
* Indirect prompt injection
* Malicious documents
* Data exfiltration
* Sensitive-data leakage
* Retrieval poisoning
* Tenant isolation
* Access-controlled retrieval
* Input and output filtering

### Build

Add:

* Document-level access metadata
* User-level filtering
* Prompt-injection test cases
* Output validation
* Unsafe instruction detection
* Maximum context limits

### Interview preparation

Explain why hiding instructions in a system prompt is not a complete security control.

---

## Week 12 — Deploying the RAG service

### Learn

* FastAPI
* Async endpoints
* Streaming
* Docker
* Environment configuration
* Secrets management
* Health checks
* Caching
* Rate limiting

### Build

Deploy your assistant as:

* FastAPI backend
* PostgreSQL database
* Vector store
* Dockerised services
* Simple interface or API documentation

### Project milestone

By the end of Week 12, your RAG project should be demonstrable in an interview.

# Phase 4: Agentic AI

## Week 13 — Tool calling

### Learn

* Function definitions
* Tool schemas
* Tool selection
* Argument generation
* Structured validation
* Tool-result handling
* Retries
* Timeouts
* Idempotency
* Side-effect protection

### Build

Give the assistant tools for:

* SQL queries
* Price-variance calculation
* Supplier lookup
* Commodity-price lookup
* Document search

### Interview preparation

Explain:

* What happens when tool arguments are invalid
* How duplicate tool execution can cause damage
* How to make a write operation idempotent

---

## Week 14 — Workflows versus agents

### Learn

* Deterministic workflows
* LLM-based routing
* State machines
* Agent loops
* Planner-executor
* Evaluator-optimizer
* Orchestrator-worker
* Human approval

### Build

Implement one procurement investigation in two ways:

1. A deterministic workflow
2. An autonomous tool-using agent

Compare:

* Reliability
* Number of model calls
* Cost
* Latency
* Failure rate
* Explainability

### Interview preparation

Prepare to answer:

> When should you not use an agent?

---

## Week 15 — LangGraph fundamentals

### Learn

* State
* Nodes
* Edges
* Conditional routing
* Reducers
* Checkpointing
* Interrupts
* Persistence

### Build

Create a graph with:

* Query classification
* Document retrieval
* SQL analysis
* Price calculation
* Recommendation generation
* Validation
* Human approval

### Interview preparation

Explain why graph-based orchestration can be more reliable than an unrestricted agent loop.

---

## Week 16 — Memory and context engineering

### Learn

* Conversation state
* Working memory
* Long-term memory
* Semantic memory
* Episodic memory
* Summarisation
* Context selection
* Memory expiry
* Privacy
* Incorrect-memory prevention

### Build

Add case-level memory to your procurement agent.

The system should remember:

* Investigation objective
* Selected supplier
* Retrieved evidence
* Calculations
* Approval status

Do not store all raw conversation data indefinitely.

---

## Week 17 — Multi-agent systems

### Learn

* Supervisor-specialist pattern
* Handoffs
* Agent boundaries
* Shared state
* Parallel execution
* Coordination failures
* Error propagation
* When multi-agent designs are unnecessary

### Build

Create specialists for:

* Document analysis
* SQL analysis
* Supplier-risk assessment
* Commercial recommendation

The supervisor should combine results.

Then compare this architecture against the single-agent or graph workflow.

### Interview preparation

Be prepared to justify why each agent exists.

---

## Week 18 — Agent evaluation

### Learn

* Task-completion rate
* Tool-selection accuracy
* Tool-argument accuracy
* Step efficiency
* Loop rate
* Human escalation rate
* Cost per successful task
* Latency per task
* Unsafe-action rate
* LangSmith datasets, reference outputs, evaluators and experiments
* Comparing candidates on the same versioned examples
* Offline evaluation versus online evaluation of sampled traces

### Build

Create approximately 20–30 agent test cases.

Include:

* Normal requests
* Missing information
* Tool failures
* Conflicting evidence
* Prompt injection
* Invalid tool arguments
* Requests requiring approval

Run the lesson's small LangSmith experiment locally before optionally uploading
its synthetic dataset. Compare a baseline and candidate with the same code
evaluator, inspect individual failures, and record dataset/candidate/grader
identities. Apply the same experiment design to the 28-case local agent suite;
the three-case walkthrough does not replace that suite.

### Project milestone

By the end of Week 18, you should have:

**Procurement Intelligence Agent v1**

# Phase 5: Production Agent Systems

## Week 19 — Agent safety and guardrails

### Learn

* Least-privilege tools
* Read versus write permissions
* Approval gates
* Allowlisted operations
* Maximum-step limits
* Sandboxed execution
* Secret isolation
* Audit trails
* Reversible actions

### Build

Add:

* Human approval before write actions
* Maximum iteration limits
* Tool permission checks
* Full audit logging
* Safe failure responses

---

## Week 20 — Reliability and failure handling

### Learn

* Retries with backoff
* Circuit breakers
* Model fallbacks
* Tool fallbacks
* Timeout handling
* Queue-based processing
* Partial failure
* Graceful degradation
* Dead-letter queues

### Build

Simulate:

* LLM-provider outage
* Database timeout
* Invalid API result
* Vector-store failure
* Rate-limit errors

Document how the system behaves in each case.

---

## Week 21 — Cost and latency optimisation

### Learn

* Model routing
* Small versus large models
* Prompt compression
* Context pruning
* Semantic caching
* Response caching
* Parallel tool calls
* Batching
* Streaming
* Token budgeting

### Build

Compare:

* One large model for all tasks
* Small model for routing and extraction
* Large model only for complex recommendations

Track quality, latency and estimated cost.

---

## Week 22 — MCP and interoperable tools

### Learn

* MCP host
* MCP client
* MCP server
* Tools
* Resources
* Prompts
* Capability discovery
* Security boundaries

### Build

Expose one project capability through a small MCP server, such as:

* Supplier lookup
* Contract search
* Procurement-policy search
* Price analysis

MCP should remain a supporting topic, not the centre of your preparation.

# Phase 6: Interview Conversion

## Week 23 — GenAI system design

Practise designing:

* Enterprise RAG platform
* Procurement copilot
* Analytics assistant
* Customer-support agent
* Research agent
* Multi-tenant document assistant

Use this answer structure:

**requirements → metrics → data → architecture → retrieval/tools → model choice → evaluation → deployment → monitoring → security → cost → failure handling**

Record yourself answering at least two system-design questions.

---

## Week 24 — Project storytelling and mock interviews

Prepare your main project explanation at three depths:

### Two-minute version

* Business problem
* Solution
* Architecture
* Outcome

### Ten-minute version

* Requirements
* Major design decisions
* Evaluation
* Deployment
* Challenges
* Results

### Deep-dive version

Be prepared to defend:

* Chunking choice
* Embedding choice
* Agent versus workflow choice
* Evaluation design
* Security controls
* Cost
* Failure handling
* Scalability

Also prepare leadership stories around:

* Technical disagreement
* Mentoring
* Ambiguity
* Project failure
* Production issue
* Stakeholder communication
* Scope reduction
* Architectural decision

# Optional Phase 7: LLM Training Experiment

This comes **after the main 24-week track**. It is useful for learning, but you should not delay applications until it is complete.

## Week 25 — Training foundations

### Learn

* Pretraining objective
* Causal language modelling
* Dataset construction
* Tokenisation
* Training-validation split
* Optimisers
* Learning-rate schedules
* Gradient accumulation
* Mixed precision
* Checkpointing

### Experiment

Train a very small transformer on a small financial or procurement text corpus.

The goal is understanding the training loop, not building a useful production LLM.

---

## Week 26 — Data preparation

### Learn

* Deduplication
* Cleaning
* Language filtering
* Quality filtering
* Document mixing
* Contamination
* Licensing
* Personal information removal

### Build

Create a reproducible data pipeline that:

* Loads documents
* Cleans them
* Removes duplicates
* Chunks or packs sequences
* Tokenises
* Produces train and validation datasets

---

## Week 27 — Fine-tuning and LoRA

### Learn

* Full fine-tuning
* Parameter-efficient fine-tuning
* LoRA
* QLoRA
* Rank and alpha
* Target modules
* Catastrophic forgetting
* Training stability

### Experiment

Fine-tune a small open-weight model for:

* Financial question answering
* Procurement terminology
* Structured extraction
* Domain classification

---

## Week 28 — Instruction tuning

### Learn

* Instruction-response datasets
* Chat templates
* Supervised fine-tuning
* Dataset diversity
* Response formatting
* Overfitting
* Domain adaptation

### Build

Create a small instruction dataset from your domain and run supervised fine-tuning.

---

## Week 29 — Model evaluation

### Learn

* Perplexity
* Task-specific benchmarks
* Exact match
* Classification metrics
* Pairwise human evaluation
* LLM-as-judge limitations
* Baseline comparison

### Evaluate

Compare:

* Base model
* Prompted base model
* Fine-tuned model
* RAG system

A common result may be that RAG outperforms fine-tuning for factual knowledge. That is still a valuable experiment.

---

## Week 30 — Serving and documentation

### Learn

* Quantisation
* Model serving
* vLLM or equivalent serving tools
* Throughput
* Batching
* GPU memory
* Latency
* Model packaging

### Deliverable

Create an experiment report covering:

* Objective
* Dataset
* Training configuration
* Compute used
* Loss curves
* Evaluation
* Failures
* Cost
* Comparison with RAG
* Lessons learned

# Phase 8: Production Security and Operations

Take this phase after Week 22 if you skip the optional training experiment.
It assumes Weeks 11, 19 and 22.

## Week 31 — Threat modelling, guardrails and red teaming

### Learn

* Threat modelling as a repeatable six-pass procedure
* Data flow diagrams, trust zones and trust boundaries
* Entry points, exit points and taint through stores
* Capability tables and the lethal trifecta
* OWASP Top 10 for LLM Applications (2026) and STRIDE
* PII masking and keyed tokenisation before the vector database
* Authentication plus pre-retrieval metadata filtering
* Input guardrails: heuristics, injection classifiers and Llama Guard
* Delimiting retrieved documents as data
* Output guardrails and NVIDIA NeMo Guardrails rails
* MCP tool poisoning, rug pulls and manifest pinning
* Guarding every tool and MCP result
* Memory write protection against PII and poisoned lessons
* Red teaming with ablations and Promptfoo

### Build

Threat-model, secure and attack two systems for a fictional insurer:

* A claims RAG assistant with PII masking, pre-retrieval access filters,
  ingestion quarantine, input and output guards and delimiters
* A claims agent with MCP-style tools, manifest pins, result guards,
  recipient policy, approval after taint and a memory guard
* A red-team harness that runs every attack with controls off, on and
  with each control removed, plus benign tasks
* An offline Promptfoo regression suite and NeMo Guardrails rails

### Interview preparation

Be ready to explain:

* How you threat-model an LLM application from scratch
* Why retrieval filters must run before ranking
* Why guard models must fail closed
* How you stop an agent from exfiltrating data after reading a hostile email
* Which controls have no backup, and how you would test them

## Week 32 — LLMOps: versioning, evaluation gates, deployment and monitoring

### Learn

* What LLMOps adds to MLOps: open-text outputs, run-to-run noise and changes outside the code
* One validated configuration file for every experiment
* Prompt versions, movable labels and fingerprints with Langfuse
* Golden datasets: synthetic generation with DeepEval, curation and human review
* Evaluating the retriever and the generator separately, with failure stages
* Custom evaluation criteria for your own use case
* Experiment tracking with MLflow, optionally hosted on DagsHub
* Measuring metric noise and deriving thresholds from it
* Regression and promotion gates with champion and challenger
* Continuous integration with GitHub Actions running evaluation gates
* Serving with FastAPI and a Streamlit front end; incremental knowledge-base updates with Chroma
* Light guardrails at input, retrieval and output with Guardrails AI
* Docker images, Amazon ECR, EC2 and AWS CodeDeploy with GitHub OIDC
* Infrastructure monitoring with Node Exporter, Prometheus and Grafana
* Tracing and online evaluation that feed production failures back into the golden set

### Build

Take a small RAG assistant through the full operating loop:

* A prompt registry with versions, labels and a Langfuse source with fallback
* A curated, reviewed and fingerprinted golden dataset
* Per-case retriever and generator results with failure stages
* Tracked runs, a noise estimate, and one blocked and one promoted challenger
* A CI job whose exit code follows the gates
* A FastAPI service with Prometheus metrics, a Docker Compose monitoring stack
  and AWS delivery templates

### Interview preparation

Be ready to explain:

* Why a fixed pass mark fails for LLM metrics, and what you use instead
* The difference between a regression gate and a promotion gate
* How you build and maintain a golden dataset
* How a change goes from pull request to a health-checked deployment
* How production failures become tomorrow's test cases

## Week 33 — Serving at scale: caching, routing, cost and latency

### Learn

* SLOs for TTFT, inter-token and end-to-end latency; p50, p95 and p99 by nearest rank
* Queueing, Little's law, utilisation headroom and replica sizing
* How vLLM serves: prefill and decode, continuous batching, PagedAttention,
  chunked prefill, automatic prefix caching and speculative decoding
* Quantised builds for serving: FP8, AWQ, GPTQ and GGUF with llama.cpp
* Self-hosting versus paying per token: blended prices, utilisation and break-even
* Prompt layout for provider and engine prefix caching
* Exact response caching scoped by tenant, knowledge base and prompt version
* Semantic caching, near-miss false hits, entity guards and RedisVL
* Cheap-first routing, threshold calibration and cascades
* Streaming with server-sent events, truncation detection and cancellation
* Token budgets, token buckets, 429 with Retry-After and load shedding
* Open-loop load testing and coordinated omission
* Paired, noise-aware cost and latency gates in CI

### Build

Put a gateway in front of the supplier-policy assistant and prove it:

* Scoped exact and semantic caches, a router with a cascade and per-tenant budgets
* A replayable trace with bursts, popular questions, paraphrases and near-misses
* A before-and-after benchmark of p50/p95, TTFT, cost per request and quality
* A CI gate that blocks a cheaper change that breaks quality
* A streaming OpenAI-compatible gateway and an open-loop load test
* vLLM and llama.cpp launch templates for quantised builds

### Interview preparation

Be ready to explain:

* Why p95 and misses-only latency matter more than the mean
* How you size replicas for a traffic forecast
* What continuous batching and prefix caching change, and how to exploit them
* When self-hosting beats an API, and how teams fool themselves
* How a semantic cache can serve the wrong answer and how you stop it
* How you would gate cost and latency in CI without flaky failures

## Week 34 — Agent reliability: consistency, durable runs and human approval

### Learn

* Why per-step errors compound into task failures, and the five failure classes
* Repeated trials, pass@k and pass^k
* Tool contracts: strict schemas, units and enums, validation and bounded repair
* Single-decision tool-call evaluations and a model qualification gate
* Retries inside an agent: retry ownership, deadlines, full jitter and ambiguous writes
* Idempotency keys derived from durable step identity
* Durable execution with an event log: replaying decisions and resuming unfinished steps
* LangGraph checkpointers and interrupts; Temporal activities
* Human approval as a durable pause with expiry, edits and state re-checks
* Budgets and named stop reasons
* Qualified model fallbacks and degrading to a person
* Tracing agent runs with the OpenTelemetry GenAI conventions
* Fault-injection testing, reliability SLOs, error budgets and burn rates

### Build

Make a small delivery-support agent reliable:

* Strict tool schemas with repairable validation errors
* Thirteen tool-call cases and a qualification report per model
* Eight trials per task with pass@k and pass^k, under three fault profiles
* A crash after a committed refund that resumes without a second refund
* Approve, edit, reject, expired and stale approval cases
* A qualified fallback chain, budgets with named stop reasons, and GenAI spans

### Interview preparation

Be ready to explain:

* Why pass^k matters more than pass@k for an agent that acts for users
* How you stop a retried or resumed write from happening twice
* What an event log must record for a run to resume correctly
* How you keep a human approval valid when it arrives hours later
* How you decide which models may serve as fallbacks

## Week 35 — Fine-tuning methods: full, LoRA, QLoRA, PEFT and preference tuning

Week 35 assumes the training-loop basics from Week 25. Weeks 27 and 28 are
useful context but not required.

### Learn

* When to fine-tune versus prompting or RAG: behaviour, not knowledge
* Full fine-tuning: optimiser memory, sharding and catastrophic forgetting
* LoRA: low-rank updates, rank, alpha, target modules, rsLoRA and LoRA+
* DoRA and other LoRA variants
* QLoRA: NF4, blockwise and double quantisation, paged optimisers and compute dtype
* Other PEFT methods: bottleneck adapters, prefix tuning, prompt tuning, IA3 and BitFit
* Mergeable versus non-mergeable methods and multi-adapter serving
* RLHF step by step: comparisons, reward model, PPO with a KL penalty, and reward hacking
* Preference tuning: DPO, IPO, KTO, ORPO, SimPO and GRPO with verifiable rewards
* Data for fine-tuning: chat templates, completion-only loss, refusal cases and leakage-proof splits
* Evaluating a fine-tune against base and prompted baselines, including forgetting and the merged artefact

### Build

Fine-tune a small open model with QLoRA to turn technician notes into JSON work orders:

* A synthetic dataset split by example and by phrasing family, with a leakage check
* A validated QLoRA configuration and memory estimates for three model sizes
* NF4 quantisation, PEFT parameter counts and five preference losses in plain Python
* A small RLHF loop that trains a reward model, shows a policy hacking it, and compares three repairs
* A QLoRA training, prediction and merge script for a real model
* A ship gate comparing base, prompted, adapter and merged predictions

### Interview preparation

Be ready to explain:

* How you decide between prompting, RAG and fine-tuning
* LoRA versus QLoRA versus full fine-tuning, with memory numbers
* How NF4 and double quantisation work
* How RLHF works, what reward hacking is, and how you would detect and limit it
* When you would choose DPO, KTO, ORPO or GRPO
* How you prove a fine-tune is better and has not forgotten general skills

## Week 36 — Multimodal and voice AI: vision-language models, documents and voice agents

Week 36 assumes retrieval and citations from Weeks 7 and 8 and the latency
vocabulary from Week 33.

### Learn

* How vision-language models see: patches, vision encoders, projectors and image tokens
* Image-token cost, resolution and what VLMs get wrong
* Document pipelines: OCR and layout, VLM transcription and visual retrieval (ColPali)
* Reading order, tables, forms and figures, with provenance for citations
* Routing hard pages to a VLM and reconciling its numbers with OCR
* Speech-to-text: CTC, transducers and encoder-decoders, streaming partials and finals
* Word error rate, normalisation, corpus WER and entity errors
* Confidence, confirmation and hallucination on silence
* Text-to-speech: text normalisation, streaming, real-time factor and time to first audio
* Real-time voice agents: cascaded versus speech-to-speech, transport, VAD, endpointing, barge-in and latency budgets

### Build

Build a voice assistant that answers questions about a caller's uploaded documents:

* Layout-aware ingestion with VLM routing, image-token accounting and OCR/VLM reconciliation
* Cited retrieval scoped to the caller, with abstention on near misses
* WER, validated transcripts and a confirmation policy for low-confidence words
* Real WAV audio through a VAD, a silence-timeout sweep and a smart endpointer
* Streaming versus blocking latency, barge-in handling and a release gate
* Optional real speech-to-text and text-to-speech with faster-whisper and Piper

### Interview preparation

Be ready to explain:

* When you would use OCR, a VLM or visual retrieval for a document
* How you estimate and control image-token cost
* Why WER is not task success, and how you report it
* How endpointing trades interruptions against latency
* Cascaded versus speech-to-speech voice agents
* How you would gate a voice assistant before real callers use it

## Week 37 — GenAI system design interviews: the full loop

Week 37 is the capstone. It assumes Week 23 and draws on every earlier
week, including Weeks 31 to 36.

### Learn

* What interviewers score, and the signals that separate mid, senior and staff answers
* A timed 45- and 60-minute round plan and the opening five minutes
* An estimation sheet: peak traffic, Little's law, replicas, tokens and cost, KV cache, batch hours and latency budgets
* A trade-off catalogue: default, switch condition and evidence for twelve recurring decisions
* Worked designs: a power-outage voice agent, insurance claim intake and a multi-tenant SaaS copilot
* Outlines: a code-review agent, overnight catalogue enrichment and a security alert triage copilot
* Follow-up ladders, twists, saying "I don't know" and correcting yourself out loud
* Red flags and a rubric with level calibration

### Build

Run mock design rounds with a small offline kit:

* Six original cases with facts revealed only when asked, and twists
* A round planner and a deterministic interviewer that targets weak areas
* Estimation formulas that recompute every number in a written answer
* A structural rubric with red flags and level calibration
* A weak and a strong written answer to compare

### Interview preparation

Be ready to:

* Open any design prompt with the five questions that change the design
* Estimate traffic, concurrency, cost per unit, KV cache and a latency budget on a whiteboard
* Defend a choice with the rejected option and the evidence that would reverse it
* Answer the third rung of a follow-up ladder in any area
* Run a 45-minute round and finish on time

## Week 38 — Kubernetes for GenAI services: nodes, pods, scheduling, load balancers and autoscaling

Week 38 can be taken any time after Week 33; it comes after the capstone
only because it was added later. It assumes containers and CI/CD from
Week 32 and the serving vocabulary from Weeks 30 and 33.

### Learn

* Control plane and worker nodes: API server, etcd, scheduler, controllers, kubelet, container runtime and kube-proxy
* What happens between `kubectl apply` and a running, ready pod
* Pods, probes (startup, readiness, liveness), requests, limits and QoS classes
* Replicas: ReplicaSets, Deployments, rolling updates with maxSurge and maxUnavailable, and rollbacks
* How the scheduler places pods: filters, scores, taints, selectors, affinity, topology spread, priority and GPUs
* Services: selectors, EndpointSlices, ClusterIP and kube-proxy, DNS, headless, NodePort and LoadBalancer
* externalTrafficPolicy, PreferSameZone, Ingress and the Gateway API
* Types of load balancer (layer 4 and layer 7, external and internal, north-south and east-west) and their algorithms
* Why LLM traffic needs load-aware and cache-aware balancing
* Autoscaling: HPA, VPA, cluster autoscaler, GPU cold starts and scheduled floors
* Disruptions: node failure, drains, PodDisruptionBudgets and graceful termination

### Build

Run AskTutor (a gateway, a retriever and a GPU model server) on a modelled cluster:

* A scheduler with Pending messages, LeastAllocated versus MostAllocated and zone spreading
* ReplicaSet reconciliation, node failure, drains under a disruption budget and rolling-update steps
* EndpointSlices, external traffic shares for Cluster and Local, PreferSameZone and an HTTPRoute with a canary
* Seven load-balancing policies compared on LLM-shaped traffic, plus consistent hashing
* An HPA and cluster autoscaler through a traffic spike, with four capacity plans
* Real manifests rendered from the same settings, a linter with twelve rules, and a kind walkthrough

### Interview preparation

Be ready to explain:

* The difference between where a pod runs and which pod receives a request
* How to read a Pending message and what fixes each reason
* ClusterIP, NodePort, LoadBalancer, Ingress and Gateway, and when to use each
* Layer-4 versus layer-7 load balancing, and which algorithm suits LLM traffic
* How you would autoscale a GPU model server and cover its cold start
* How you would roll out a new model version and drain a GPU node safely

## Week 39 — Advanced RAG: Self-RAG, corrective RAG and adaptive retrieval

Week 39 can be taken any time after Week 15; it comes after Week 38 only
because it was added later. It assumes the RAG phase (Weeks 5 to 12) and
the bounded graphs of Weeks 14 and 15.

### Learn

* Where naive retrieve-then-generate fails, and where in the pipeline each fix acts
* Corrective RAG: the retrieval evaluator, Correct, Ambiguous and Incorrect, and the two thresholds
* Knowledge refinement (decompose, filter, recompose) and a web fallback with query rewriting
* Self-RAG: the Retrieve, IsRel, IsSup and IsUse reflection tokens, critic and generator training, and segment-level beam search
* Prompted Self-RAG in production, its extra calls, and abstention as a feature
* Adaptive RAG: routing by query complexity, multi-hop and bridge questions, and active retrieval (FLARE)
* Grader calibration on labelled pairs, and choosing thresholds from the cost of each error
* Why a support check cannot catch a bad source, and source allowlists
* The cost and latency of every check, and evaluation on held-out questions

### Build

Answer front-desk questions for a fictional ferry operator five ways over the same questions:

* Closed-book and naive RAG baselines
* Corrective RAG with an evaluator, three actions, strip refinement and an allowlisted web fallback
* Prompted Self-RAG with relevance, support and usefulness critiques, one rewrite-and-retry and abstention
* Adaptive RAG with a route classifier, a two-hop path and a final support check
* A comparison of correct, abstained and wrong answers, model calls, latency and cost on tuning and held-out sets
* Grader precision and recall by threshold, and a sweep of CRAG bands

### Interview preparation

Be ready to explain:

* How you would make a working RAG assistant more reliable, failure by failure
* CRAG's three actions, and why Correct needs only one good passage
* The four Self-RAG tokens, and why IsSup and IsUse are separate
* Why prompted Self-RAG costs more than the trained model
* How you would calibrate a relevance grader and pick its thresholds
* Why a supported answer can still be wrong, and what stops it

## Week 40 — Text-to-SQL agents: ERDs, join paths and the semantic layer

Week 40 can be taken any time after Week 13; it comes after Week 39 only
because it was added later. It assumes the SQL and data modelling of Week 2.

### Learn

* Why SQL that runs can still be wrong, and the five decisions behind every query
* Entity relationship diagrams (ERDs): keys, relationships, cardinality, bridge tables and roles
* Extracting an ERD from a live database, and finding links nobody declared
* Join paths, schema linking, and what to do when two paths exist
* Grain and fan-out: using cardinality to predict double counting
* Column notes for codes, units and stored values
* The semantic layer: agreed metrics and dimensions, and how it differs from an ERD
* Refusing or asking when a question has no safe answer, and the limits of repair loops
* Running model-written SQL safely: least privilege, row-level security, limits and hidden columns
* Execution accuracy, and what BIRD and Spider 2.0 do and do not tell you

### Build

Answer managers' questions about a fictional bike-hire company from a nine-table database, five ways:

* From table and column names only
* With an ERD read from the database, including one inferred link
* With column notes added
* Through a semantic layer that declines what it does not define
* As an agent that tries the semantic layer first, then writes SQL with a grain check
* Behind a guard that gives each user only their own rows and blocks hostile SQL
* With a comparison on tuning and held-out questions, and a way to score a real model's SQL

### Interview preparation

Be ready to explain:

* How you would build an agent that answers business questions from a database
* What an ERD gives the agent, and what a semantic layer adds
* How you would find foreign keys that were never declared
* Why a join can double a total, and why SUM(DISTINCT) does not fix it
* Why a retry loop raises the share of queries that run more than the share that are right
* How you would stop one tenant from seeing another tenant's rows

## Week 41 — Live model APIs: prompt caching and batching

Week 41 can be taken any time after Week 33. It assumes that you can already
build an agent, and changes only how its requests are sent.

### Learn

* How a provider prompt cache matches an exact prefix, and why order matters
* Breakpoints for the static part and the growing tail of an agent loop, on Claude and OpenAI
* Cache lifetimes, write surcharges and break-even points
* Usage fields that differ between providers, and one shape for both
* Finding the cause of a cache miss from two consecutive requests
* Batch APIs: half price, a 24-hour window and separate limits
* Choosing between synchronous and batch, with and without caching
* Partial failure, meaningful ids, a submission ledger and crash recovery
* Deadlines, cut-over to live calls, and how cached tokens count toward rate limits

### Build

Cut the bill of a fictional repair company's two AI workloads:

* One 12-call agent run in six prompt layouts, with the cost of each
* A miss finder that names the first difference between two requests
* A lifetime table by gap between requests, and a warmed fan-out
* A lane table for 2,400 nightly labels: synchronous, batch, cached and both
* A batch pipeline that survives expiry, bad output and a lost reply without paying twice
* A deadline plan that cuts over from batch to live calls

### Interview preparation

Be ready to explain:

* How you would cut the cost of an agent that resends a long prompt
* How prompt caching can raise a bill, and how you would notice
* Why trimming history can cost more than keeping it
* When a batch API fits, and why an agent loop usually does not
* When caching inside a batch loses money
* What happens if your process dies just after it creates a batch
* How you would promise a result in four hours with a 24-hour API

## Week 42 — Coding agents and computer use: edits, sandboxes and screens

Week 42 can be taken any time after Week 31. It builds on the agent loop of
Week 14 and the approval gateway of Week 19.

### Learn

* The coding agent loop: search, read, edit, run, look, and what the harness does
* Exact edits, short tool results and repository guidance files
* How a patch passes its tests and is still wrong, and what each check catches
* When an agent should stop and ask
* Subprocesses, containers, gVisor and virtual machines, and choosing between them
* Isolating files and network together, and keeping secrets out
* Computer use by screenshot and by accessibility tree: scaling, stale views and unnamed controls
* Planted instructions, host allowlists, and approval for steps that cannot be undone
* Measuring both kinds of agent by what changed, and the limits of public benchmarks

### Build

Run two agents for a fictional bus company, and attack the space they work in:

* A coding agent that fixes ten issues under four harnesses, scored in a clean copy
* An edit tool that refuses ambiguous edits, protected files and links that lead outside
* Ten harmless hostile programs run against a subprocess, a tidied one and a container
* A planted note that asks for a secret, followed on purpose in each sandbox
* A screen agent that does eight tasks by pixels, by page structure and with guards
* An optional real-browser version, and a way to score a real model's edits

### Interview preparation

Be ready to explain:

* How you would design an agent that fixes small bugs and opens pull requests
* How you would safely run code that a model wrote
* Why a timeout and a memory limit are not a sandbox
* How an agent can pass every test and still be wrong
* When you would choose screenshots, page structure or an API
* What stops a web page from giving your agent orders

## Week 43 — A/B testing AI features: proving a change helped real users

Week 43 can be taken any time after Week 32; it comes later only because it
was added later. It assumes offline evaluation (Week 9) and noise-aware gates
(Week 32).

### Learn

* What an A/B test can prove that an offline evaluation cannot
* The written plan: one main metric, guardrails, size and decision rule
* Splitting users with a salted hash, and leaks through caches, memory and rate limits
* Choosing outcomes over thumbs and judge scores
* Sample size, power, affected users only, and CUPED
* Sample ratio mismatch, assignment logging and intention to treat
* Uncertainty over users, not requests (the delta method)
* Peeking, sequential tests, many comparisons and the winner's curse
* Non-inferiority margins for cheaper models
* Holdbacks, fairness to users, and what to do when you can't split them

### Build

Plan, check and judge six changes to a fictional help assistant on simulated users:

* A prompt that the judge and thumbs prefer, and that helps fewer people
* A prompt the judge shrugs at, and that helps
* A cheaper model tested against a margin
* A "win" caused by timeouts that were never logged
* A day-2 result that fades by day 14
* An A/A test, replayed to measure false alarms

### Interview preparation

Be ready to explain:

* How you would prove that a prompt change helped users
* Why thumbs-up is a poor main metric
* What you do when the arms are not the planned sizes
* Why you can't stop as soon as p drops below 0.05
* How you would show that a cheaper model is good enough
* What to do with too few users for a test

## Week 44 — GraphRAG and fine-tuning embedding models

Week 44 can be taken any time after Week 39; it comes later only because it
was added later. It assumes RAG and its evaluation (Weeks 5 to 9).

### Learn

* Telling a relationship gap from a vocabulary gap, and picking the matching fix
* Extracting typed entities and relationships, with the source sentence kept
* Merging names: splitting evidence against inventing links
* What an ontology is, and using one to check the facts in a graph
* Local search, global search, communities and reports
* When a table and a query beat a graph
* What a graph index costs to build, update, delete from and secure
* Training pairs, in-batch negatives and the multiple-negatives ranking loss
* Hard negatives, and mined negatives that are really right answers
* Testing taught terms, untaught terms and plain questions separately
* Shorter vectors, and releasing a new embedding model with a rebuilt index

### Build

Answer engineers' questions about a fictional wind farm company from 55 documents:

* With vector search, graph search, both, community reports, a table and a router
* With three rules for merging names, two of which go wrong
* With a small ontology that accepts, renames or refuses new facts
* With an embedding model before and after you teach it technicians' slang
* With one new document, to count the reports it makes stale
* With one restricted document, to see its content leak through the graph
* On held-out questions, and optionally with a real embedding model tuned on a CPU

### Interview preparation

Be ready to explain:

* Whether you would use GraphRAG or tune the embedding model, and how you would decide
* How an ontology differs from a knowledge graph
* How local and global search differ
* Why a bad name merge is worse than a missed one
* Why the ranking loss needs only pairs, and why batch size matters
* How a tuned model can raise the average and still make things worse
* What has to happen to the index when the embedding model changes

## Week 45 — AI coding tools: code graphs, token budgets and commands

Week 45 can be taken any time, and is useful early if you already use a coding
tool. It comes last only because it was added last. Week 42 explains how such
tools work inside.

### Learn

* Why a file read early in a session costs more than one read late
* Clearing, compacting, short logs and narrow reads
* Text search, language servers, code graphs, repository maps and embeddings
* How a code graph resolves imports, aliases and types, and marks its guesses
* What a code graph cannot see, and how an old index misleads
* Real tools, and how to judge a claim of saved tokens
* Claude Code, Codex and Antigravity: prompts, usage, context, permissions and setup
* Writing one short `AGENTS.md` that serves all three

### Build

Work on a fictional library's Python package:

* Build a code graph, and ask who calls a function and what a change affects
* Compare six ways of gathering context on twelve jobs
* Find a function that looks unused and is not
* Watch an old index miss a new caller
* Work out what each habit saves in a long session
* Look up the same command in three tools, then use it on your own repository

### Interview preparation

Be ready to explain:

* How you use AI coding tools, and what you never hand over
* What to do when a team's coding agent bill doubles
* How to give an agent knowledge of a very large repository
* When you would use a code graph, a language server, embeddings or plain search
* Why "no callers" does not mean that code is safe to delete

## Week 46 — Machine learning interviews, part 1: a churn model from start to finish

Weeks 46 and 47 are for data scientist and machine learning roles. They need only
Python, so they can be taken any time. Take them early if such interviews are close.

### Learn

* Turning "predict churn" into a row, a snapshot, a label and an action
* Point-in-time features, in pandas and in SQL
* Four kinds of data leakage, and which ones matter most
* Splitting by time, with a gap for the labels
* Precision, recall, ROC AUC and average precision for a rare outcome
* Calibration, and what class weights do to it
* Setting a threshold from costs and capacity
* Finding the group for which the model is wrong

### Build

Work on a fictional tea subscription:

* Build one row per customer per month from dated events
* Make four leakage mistakes, and compare the reported score with the live one
* Beat the rule that the team uses today, and put an interval on the gain
* Work out who to call, and what each policy earns
* Explain why the model missed a price rise

### Interview preparation

Be ready to explain:

* How you would build a churn model for a company you have just met
* How you find leakage
* Why 97% accuracy can be useless
* When to use average precision instead of ROC AUC
* Why predicting who leaves is not the same as knowing who can be kept
* How to spend a few hours on a take-home task

## Week 47 — Machine learning interviews, part 2: random forest against gradient boosting

### Learn

* How a tree chooses a split, worked out by hand
* Bagging, and why trees that disagree make a better forest
* Gradient boosting, the learning rate, rounds and penalties
* Tuning both models fairly, on earlier weeks
* Rare classes: weights, copies and SMOTE
* Built-in, shuffled and per-prediction importance
* Why trees can't continue a trend
* Delayed labels, and fraud that changes

### Build

Work on a fictional card processor's payments:

* Write a split and a small booster yourself
* Compare five models inside a budget of 40 reviews a day
* Make boosting overfit, then make it fall apart, and fix both
* Produce a worthless score of 0.999 with one line in the wrong place
* Watch a new scam get past the model, and plan the response

### Interview preparation

Be ready to explain:

* When you would choose a random forest over gradient boosting
* Bias and variance, using these two models
* What you do about imbalanced data, and in what order
* Why a feature importance chart can mislead
* What happens to a fraud model when the fraud changes

## Week 48 — Forward deployed engineer interviews: the customer case and the role-play

This week is for forward deployed engineer (FDE) roles, and for any role that works
directly with customers. It can be taken any time after Week 24.

### Learn

* What an FDE does, and which rounds to expect
* Telling a customer's request apart from their problem
* Seven steps for a vague case in 60 minutes
* Checking who typed a number before trusting it
* Choosing where to start: share of the problem times the share you can fix
* Giving bad news, refusing a bad request and explaining limits in plain words

### Build

Practise with fictional customers:

* Question six customers, and find the problem behind each request
* Read the same 1,500 repair visits two ways, and get opposite answers
* Write up a case and score its structure
* Play six difficult conversations, and write your own opening for each
* Do one case and one role-play with a friend

### Interview preparation

Be ready to explain:

* What you do when a customer asks for a chatbot
* How you choose a first version, and when you would stop it
* How you tell a customer that Monday's launch is off
* Why the system can't be right every time
* Why you want an FDE role, and what it costs

## Week 49 — Data science case studies and interview puzzles

For data scientist interviews. It can be taken any time. Take it early if an
interview is close, and skip the puzzles for agentic and forward deployed roles.

### Learn

* How often cases, estimates, probability and puzzles are reported, by employer
* One method for every case: clarify, aim, break down, test, recommend
* Finding why a metric moved, and when nothing is wrong
* Mix effects and Simpson's paradox
* Success metrics, guardrails and how each can mislead
* Launch and discount decisions, compared with doing nothing
* Estimates with ranges, checked by a second route
* Five methods for probability questions, and six ways into a logic puzzle

### Build

Work four invented weeks at a fictional grocery delivery app:

* Diagnose two almost equal drops that have different causes
* Show that a conversion rate fell while no group got worse
* Work out what a coupon really earned
* Estimate a published figure by two routes
* Check probability answers by playing each game 20,000 times
* Record a mock round, and score it

### Interview preparation

Be ready to explain:

* What you do when a key metric drops 10%
* How you would measure the success of a feature, and how that could mislead
* Whether to ship a change that raises orders and shrinks baskets
* How you reached an estimate, and which guess matters most
* How you approach a puzzle you have never seen

# What to do every week

Maintain four documents throughout the roadmap.

## 1. Interview notebook

Record:

* Concepts learned
* Questions you struggled with
* Improved answers
* Common mistakes

## 2. Architecture decision records

For each major project choice, document:

* Decision
* Alternatives
* Rationale
* Trade-offs
* Consequences

Examples:

* Why hybrid retrieval?
* Why LangGraph?
* Why not a fully autonomous agent?
* Why PostgreSQL?
* Why this reranker?

## 3. Evaluation log

Track:

* Dataset version
* Prompt version
* Model version
* Retrieval settings
* Metrics
* Failed cases

## 4. Weekly project changelog

Record what you completed each week. This helps with resume writing, GitHub documentation and interview storytelling.

# When to begin applying

You should not wait for Week 24.

Start in stages:

* **Week 4:** update resume and LinkedIn
* **Week 8:** begin applying selectively
* **Week 12:** actively apply to Senior Data Scientist–GenAI and Applied AI roles
* **Week 18 onward:** apply to stronger product companies and technical-owner roles
* **Week 24:** begin intensive interview cycles

# Minimum weekly schedule

A practical working-professional schedule:

| Day      |    Time | Work                            |
| -------- | ------: | ------------------------------- |
| Tuesday  |  1 hour | Concepts                        |
| Thursday |  1 hour | Concepts                        |
| Friday   |  1 hour | Interview questions             |
| Saturday | 3 hours | Side project                    |
| Sunday   | 2 hours | Side project, testing and notes |

On difficult work weeks, preserve at least:

* 1 hour learning
* 1 hour interview preparation
* 2 hours project work

Consistency is more important than occasionally doing a 12-hour weekend.

The main objective after 24 weeks is not to know every GenAI framework. It is to be able to **design, build, evaluate, secure, deploy and defend a production-grade RAG and agentic system**, while retaining sufficient Python, SQL, statistics, ML and leadership depth for a senior or technical-lead interview.
