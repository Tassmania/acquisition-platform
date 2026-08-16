# ADR-022 — Assessment completion independent of CRM synchronization

## Title

Assessment completion is independent of CRM synchronization

## Status

Accepted

## Decision

A successfully generated Assessment remains complete (e.g. READY_FOR_REVIEW or intentional PARTIAL) even when CRM synchronization fails. CRM synchronization is an independently retryable side effect with its own status (PENDING / SUCCEEDED / FAILED). CRM outage must not force re-research or invalidate intelligence already produced.

## Consequences

Workflow/workers must separate Assessment lifecycle transitions from CRM sync workers/retries. Acceptance demos should still attempt successful sync, but product semantics and failure handling treat sync as orthogonal. Initial CRM provider remains Twenty via adapter (ADR-012).
