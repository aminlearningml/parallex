# Runbook: [Service / Pipeline Name]

- **Owner:** [You]
- **Criticality:** Low | Medium | High

## Symptoms & Alerts
What triggers this runbook (e.g., pipeline failure, high latency, eval regression, cost spike).

## Quick Checks
Commands to inspect container health, logs, metrics, and last known-good snapshot.

## Recovery / Rollback
How to roll back to the previous immutable snapshot or disable a failing component safely.

## Escalation / Follow-up
Open a postmortem using `docs/ops/postmortem-template.md` if user-facing or integrity-impacting.
