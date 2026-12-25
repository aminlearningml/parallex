# System Overview

> Status: **Draft**. Built from [ADR-001](../adr/001-text-sources.md), [ADR-002](../adr/002-comparison-method.md) and [ADR-003](../adr/003-tech-stack.md).

## High-Level Goals
- Clean separation between **offline/async analysis pipeline** (write side, immutable snapshots) and **query/evidence serving** (read side, cached, citable).
- Deterministic, reproducible runs: `output = f(corpus_version, normalizer_version, anchor_set_version, method_version)`.
- Local containerized development from day one.

## System Diagram
Solid lines are Phase 1. Dotted lines come later.

```mermaid
flowchart LR
  Corpora[Corpora] --> Engine
  subgraph Engine[Engine: one Python container]
    direction LR
    Ingest[Corpus and Ingestion] --> Learn[Distributional Learning] --> Align[Alignment and Comparison] --> Evidence[Evidence and Retrieval]
  end
  Engine --> Snapshot[(Snapshot: Parquet files)]
  Snapshot -.-> Dashboard[Dashboard: TypeScript]
  Snapshot -.->|Phase 2| Postgres[(Postgres with pgvector)]
  Postgres -.-> MCP[MCP server]
```

Inside the Engine, DuckDB reads and writes the Parquet files. The Engine never goes online. Only a Snapshot does.

## Key External Dependencies & Services
- **Now:** the corpora in [corpora and licensing](../data/corpora-and-licensing.md), and the packages named in ADR-003.
- **Not decided:** where the results and Postgres are hosted, and the AI model.
