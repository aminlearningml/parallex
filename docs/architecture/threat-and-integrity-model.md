# Threat & Data Integrity Model

> Status: **Draft** — expand alongside each new surface area.

## Assets to Protect
- **Epistemic integrity:** Trust that every output comes from real data, not hallucinated stereotypes.
- **License compliance:** Never redistribute restricted text or mix non-profit-only sources into commercial outputs.
- **API keys & cost budget:** Prevent secret leaks and runaway LLM/API spend.
- **Auditability:** Trace every output back to exact inputs, code version, and license tag.

## Key Risks & Mitigations
| Risk | Category | Mitigation |
| :--- | :--- | :--- |
| LLM invents a difference or ignores proof sentences | Integrity / Hallucination | Strict RAG citation verification + Jev grounding check + refusal when proof sentences are weak |
| Translated / MT text contaminates native corpus | Data Integrity | Provenance tracking + automated native-text hygiene filter + cross-corpus stability eval |
| Prompt injection inside scraped corpus sentences | AI Security | Treat corpus text as untrusted data; separate instructions/data; read-only MCP tools |
| Non-profit or restricted corpus leaked publicly | Licensing | Mandatory license tag per sentence; policy check before returning snippets |
| Runaway LLM costs / abuse on exposed endpoints | Cost / DoS | Caching, rate limiting, per-request token caps, hard provider budget alerts |
| Missing auth/audit trail if exposed beyond local use | Security | Add auth, roles, rate limits, and immutable query/pipeline audit log before public launch |
