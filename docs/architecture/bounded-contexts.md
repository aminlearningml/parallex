# Bounded Contexts (Domain-Driven Design)

> Draft boundaries — validate and refine in RFCs.

| Context | Responsibility | Owns | Does NOT Do |
| :--- | :--- | :--- | :--- |
| **Corpus & Ingestion** | Fetch, validate, filter (native-only), normalize (`fa`/`en`), attach license/provenance tags | Raw manifests, normalized documents, sentence IDs | Embedding math or explanations |
| **Distributional Learning** | Learn word neighborhoods/representations per language & corpus | Monolingual representations, collocation stats | Cross-lingual comparison |
| **Alignment & Comparison** | Multi-anchor mapping, shared vs. unique neighbor extraction, confidence score from anchor sensitivity | Versioned alignment snapshots, divergence metrics | Generating prose explanations |
| **Dictionary** | List the meanings of a word from one fixed copy of Wiktionary, and join those that are one for us ([ADR-009](../adr/009-dictionary.md)) | The copy and its checksum, lists of meanings | Counting, or giving proof |
| **Evidence & Retrieval (RAG)** | Fetch real proof sentences backing each neighbor/difference, verify verbatim citations | Sentence index, citation verification results | Changing computed scores |
| **Explanation & Guardrails** | Summarize differences using *only* retrieved proof sentences; enforce non-claims; fast Jev checks | Prompt/classifier configs, grounded narrative cache | Inventing unsupported claims |
| **Serving / MCP Interface** | Read-only query API and small MCP server exposing versioned snapshots | Query contracts, rate limits, auth, audit logs | Recomputing pipelines inline |

## Where Event-Driven / CQRS Fits (And Where It Doesn't)
- **Fits:** Async ingestion -> normalization -> learning -> alignment -> snapshot publish (heavy batch/event pipeline producing immutable read models).
- **Does not fit:** Over-engineering microservices for v1; start as a **modular monolith** or minimal containers with clear module boundaries unless workload proves a split is needed.
