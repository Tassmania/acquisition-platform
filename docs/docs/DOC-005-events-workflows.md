# DOC-005 - Event and Durable Workflow Specification

> **Catalog order superseded.** Assessment lifecycle events are authoritative; **contact events before score events** (PRD §5.2 / AD-3). Envelope: `docs/schemas/domain-event.schema.json` (`tenant_id` required; V0.1 uses a fixed local tenant). Typed payloads are defined when Story 2.2 lands. See `docs/SOURCE-OF-TRUTH.md`.

## 1. Distinction

Event bus answers: what happened? Workflow engine answers: what happens
next and where are we in the long-running process?

Pub/Sub is the production event transport baseline. Workflow execution
remains behind a WorkflowEngine abstraction so a durable engine such as
Temporal can be introduced without redesigning domain services.

## 2. Event envelope

Required fields: - event_id - event_type - schema_version -
occurred_at - tenant_id - campaign_id when applicable - entity_id -
correlation_id - causation_id - producer - idempotency_key when
relevant - payload

## 3. Initial events

-   company.discovered
-   company.identity_resolved
-   company.research.requested
-   company.researched
-   company.signals_extracted
-   company.score.requested
-   company.scored
-   company.qualified
-   contact.discovery.requested
-   contact.discovered
-   contact.verified
-   outreach.draft.requested
-   outreach.drafted
-   outreach.approval.requested
-   outreach.approved
-   outreach.rejected
-   email.send.requested
-   email.sent
-   email.failed
-   email.reply.received
-   reply.classified
-   followup.scheduled
-   followup.cancelled
-   prospect.qualified
-   crm.sync.requested
-   crm.synced
-   external_actions.stopped

## 4. Delivery semantics

Assume at-least-once delivery. Consumers must be idempotent. External
writes require idempotency keys and durable action records.

## 5. Retry policy

Classify failures: - transient provider/network: exponential backoff -
rate limit: provider-aware retry-after/backoff - invalid input: no blind
retry - policy denial: no retry until state/policy changes - repeated
unknown failure: dead-letter/manual review

## 6. Follow-up workflow

Example: 1. initial draft approved 2. send email 3. wait 3 business days
4. if reply exists -\> cancel 5. else create follow-up #1 6.
policy/approval 7. send 8. wait 5 business days 9. if reply exists -\>
cancel 10. else optional follow-up #2 11. stop/nurture

Waiting must not require a running container.

## 7. Workflow state

Persist: - workflow ID/type/version - entity/campaign - current state -
scheduled wake-up - pending action - last event - retry count - policy
snapshot/reference - correlation ID - status

## 8. Replay

Domain events and execution records should support
debugging/reconstruction. Replay must never repeat external side effects
unless explicitly authorized.
