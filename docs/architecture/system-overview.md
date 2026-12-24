# System Overview

> Status: **TBD** — populate after ADR-001 (Corpora), ADR-002 (Method), and ADR-003 (Stack).

## High-Level Goals
- Clean separation between **offline/async analysis pipeline** (write side, immutable snapshots) and **query/evidence serving** (read side, cached, citable).
- Deterministic, reproducible runs: `output = f(corpus_version, normalizer_version, anchor_set_version, method_version)`.
- Local containerized development from day one.

## System Diagram
*Add Mermaid or C4 diagram once ADR-003 is accepted.*

## Key External Dependencies & Services
*TBD.*
