---
name: spec-and-slice
description: Turn an accepted ADR or milestone goal into a readable RFC, concrete acceptance tests/evals, and small understandable implementation increments before coding begins.
disable-model-invocation: true
---

# Spec & Slice (Before Writing Code)

## Process
1. Confirm the goal aligns with `docs/00-roadmap.md` and accepted ADRs.
2. Draft or update an RFC using `docs/rfcs/0000-template.md`. Include:
   - Clear **Non-Goals**
   - Boundaries & interfaces (respecting `docs/architecture/bounded-contexts.md`)
   - Failure modes, provenance/licensing impact, and cost impact (if AI calls are involved)
3. Define **concrete pass/fail acceptance checks** before implementation:
   - Automated tests (unit / integration inside containers)
   - Relevant scientific or AI checks from `docs/research/validation-and-claims.md`
4. Propose a sequence of small, understandable increments (e.g., Increment 1: contracts + failing tests, Increment 2: core logic, Increment 3: wiring + verification) so the user can follow and steer easily.
5. **Stop and wait for explicit approval** of the spec and first increment before implementing.
