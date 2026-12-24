---
name: explain-and-review
description: Generate a clear, steerable summary of current changes or a component, highlighting key decisions, risks, exact file:line pointers, and an optional visual walkthrough so the engineer understands everything deeply.
disable-model-invocation: true
---

# Explain & Review (Steering Brief)

Use this after implementing an increment or when reviewing a branch/PR.

## Output Format
1. **Plain-Language Summary:** What this change does and why, written so the engineer immediately understands the moving parts without reading every line.
2. **How It Flows:** A short text trace or Mermaid diagram showing data/control flow across boundaries.
3. **Key Decisions & Trade-offs:** Any choices made during implementation (especially anything not explicitly covered in the RFC/ADR).
4. **Where to Look Closely:** Exact `file:line` pointers for logic worth human review (boundaries, math/alignment, Persian normalization, AI prompts/guardrails, licensing, security, cost).
5. **Verification Evidence:** Commands run and actual results (from `/verify`).
6. **Learning Note (Optional):** 2–3 lines unpacking any non-obvious engineering, NLP, or AI concept used, plus suggested questions to explore next.
