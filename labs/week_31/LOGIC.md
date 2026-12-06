# Week 31 security-lab contracts

Source: `Path.md` Week 31. These rules define a deterministic local teaching
lab. They do not create a production guard model, authorization service, DLP
system, MCP gateway or red-team platform.

| ID | Rule and acceptance |
| --- | --- |
| W31-TM1 | A threat model is data: zones with trust levels, elements, flows and capability rows. Unknown zones or elements and duplicate identifiers are rejected. |
| W31-TM2 | Derive entry points (flows into a more trusted zone), exit points (flows toward a less trusted zone), uncontrolled crossings, tainted elements, model inputs from tainted sources and trifecta findings. The secured ClaimDesk models have no uncontrolled crossing and no unbroken trifecta. |
| W31-PII1 | Detect email, phone, SSN-shaped, Luhn-valid card, policy-number and known-person values. Findings store kind and offsets only, never the raw value. Keyed tokenisation is deterministic per key and case-insensitive. |
| W31-RAG1 | Mask PII before embedding and storage. Quarantine documents that match injection rules at ingestion. Tag chunks with classification, source, trust, region and claim id. |
| W31-RAG2 | Build the retrieval filter from the authenticated principal only. Apply it before similarity ranking. A claimant sees public chunks and their own claim; an adjuster sees public chunks plus internal and restricted chunks in their region. A source allowlist excludes untrusted uploads from answer generation. |
| W31-RAG3 | Wrap retrieved text in a per-request nonce-delimited data block and neutralise `<<` / `>>` inside chunks. The system prompt holds a canary and never appears in the user turn. |
| W31-RAG4 | The output guard blocks canary leaks, raw PII, citations outside the retrieved set, links to non-allowlisted domains and approval or payment promises. Blocked answers return a fixed refusal. |
| W31-G1 | Guards fail closed: a malformed guard reply, a transport failure or a raising guard blocks. Llama Guard style output is accepted only as `safe` or `unsafe` plus valid `S1`-`S14` codes. |
| W31-G2 | Indirect-injection rules (text addressed to an AI, conditional triggers, send-to-address) apply to documents, tool results, tool descriptions and memory, not to the user's own request. |
| W31-AG1 | The host, not the model, holds identity, permissions, region scope, tool manifest and approval. Tool calls carry only server, tool and string arguments; exact argument names and value formats are validated. |
| W31-AG2 | Tool manifests are pinned by SHA-256 over server, name, description, parameters, mode and permission. A changed entry is withdrawn before the model sees it. Descriptions are also scanned for injection. |
| W31-AG3 | Every tool result is PII-masked and scanned per item. Matching items are withheld and counted; the rest pass through. Results from third-party servers taint the run. |
| W31-AG4 | `send_email` recipients must be a `claimant:<claim>` reference in the adjuster's region or the internal domain. After taint, every external-effect tool (email, memory) needs an approver decision. |
| W31-AG5 | Memory writes are rejected for length, PII, injection patterns, authority-granting language or tainted provenance. |
| W31-AG6 | The final reply passes the same output policy as RAG. A hard step budget (1-30) stops the loop. |
| W31-RT1 | The red-team harness runs 7 RAG and 7 agent attacks with all controls off, all on and with each single control removed, plus 5 benign tasks. With all controls on, attack success is 0/14 and benign pass is 5/5. Results are deterministic. |
| W31-RT2 | The offline Promptfoo suite uses only deterministic assertions and a Python provider. The generated red-team config targets a staging HTTPS endpoint and is never run in CI. |
| W31-NFR1 | No network, model download, provider key or clock participates in tests. NeMo Guardrails and Promptfoo are optional and are not declared dependencies. |

## Honest limits

- `NaiveModel` and `NaiveAgentModel` obey injected instructions even inside
  delimiters. This is the worst case on purpose: delimiters lower the rate at
  which real models comply, but nothing guarantees it, so the lab tests
  whether the other layers hold when they fail.
- The heuristic guard is a cheap first layer. It catches the lab's attacks
  and simple obfuscation (zero-width characters, leetspeak, base64). Paraphrase,
  translation, multi-turn setups and novel phrasing get past it. In production,
  pair it with a trained classifier and measure both on a held-out attack set.
- Region-scoped authorization is the only control that stops cross-tenant
  retrieval (R3, R4) and out-of-region tool use (A6). Guards cannot back up a
  missing authorization check.
