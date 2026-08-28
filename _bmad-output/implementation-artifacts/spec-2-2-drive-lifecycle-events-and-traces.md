---
title: 'Drive lifecycle, events, and traces'
type: 'feature'
created: '2026-08-15'
status: 'done'
baseline_commit: '3426cad6cfce41ab901463c331d9bdc697964726'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-2-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Story 2.1 inserts an Assessment at `CREATED` and stops. Nothing may legally advance `lifecycle_state`, so later workers have no owner, no outbox, and no ExecutionTrace.

**Approach:** Add `AssessmentStateMachine` + `WorkflowEngine` as the only mutators of `lifecycle_state`. After a 2.1 create, `AssessmentApplicationService` requests the next step. An accepted transition persists in one transaction: compare-and-swap `lifecycle_state` UPDATE + outbox insert + accepted ExecutionTrace. Workers claim an outbox row with `FOR UPDATE SKIP LOCKED` and mark it claimed/published in that same transaction — claim does not advance lifecycle. No research, scoring, draft, CRM, or Epic 3 review transitions.

## Boundaries & Constraints

**Always:**
- `assess_company` stays a CREATED insert. Surfaces then call `request_next_step(assessment_id)` — they never `UPDATE assessments SET lifecycle_state`.
- Only `WorkflowEngine` / `AssessmentStateMachine` persist lifecycle UPDATEs. Happy path: `CREATED → RESEARCHING → RESEARCHED → CONTACT_RESEARCH → SCORING → SCORED → DRAFTING → READY_FOR_REVIEW`. `CONTACT_RESEARCH` before `SCORING` is mandatory.
- `PARTIAL | FAILED | CANCELLED` only from AD-3 in-progress states (`RESEARCHING`…`DRAFTING`). `CREATED` only → `RESEARCHING`.
- `APPROVED | REJECTED | IRRELEVANT` are reserved on the enum; requests to enter them are rejected. No ApprovalService.
- Accepted transition persists in **one transaction**: `UPDATE assessments SET lifecycle_state = <to> WHERE id = ? AND lifecycle_state = <from>` + outbox insert `assessment.<to_state_snake>` (e.g. `assessment.contact_research`, `assessment.ready_for_review`) conforming to `docs/schemas/domain-event.schema.json` + accepted ExecutionTrace. Never `crm.sync.requested`.
- ExecutionTrace skeleton per attempt (accepted or rejected): agent/version, status, correlation ID. Zero rows from the compare-and-swap UPDATE → reject: no outbox event, rejected trace only (no state change). Graph-rejected attempts are the same: no UPDATE, no outbox, rejected trace only.
- Workers claim an unpublished outbox row with `FOR UPDATE SKIP LOCKED` and mark it claimed/published **in that same transaction** (the lock only holds until commit). Claim does not advance lifecycle. In-memory locked pop must ack the same way. DiscoveryWorker stays a no-op stub.
- Compose stays `control-api` + `worker` + `postgres` (host `5434:5432`). New SQL in `infra/docker/init/` (initdb + apply-on-connect). CI in-memory (claim = locked pop). Widen the worker image like control-api and set worker `DATABASE_URL`. No new service, no port/`CRM_BASE_URL` change.

**Ask First:**
- Changing published host ports, adding a Compose service, or operating on `~/twenty` / Auda_Systems3.
- Implementing Story 2.3–2.9 (research, signals, contacts, scoring, draft, CRM) or ApprovalService / review transitions.

**Never:**
- `UPDATE assessments SET lifecycle_state` outside WorkflowEngine. Auto-walk the happy path in the worker. Emit `crm.sync.requested`. Authorize `SEND_EMAIL`. Flip MANUAL / kill-switch defaults.
- Change `CRM_BASE_URL` / Docker-to-Twenty networking; add Twenty or Redis; touch Auda_Systems3, `compliance-*`, or host ports `5432` / `5433` / `6379`.
- Change fingerprinted Campaign fields without a new version, or invent `70`.
- Let `layer_votes` authorize `FOLLOW_UP` / `ADVANCE_PIPELINE` when campaign switches are false (pin like `SEND_EMAIL` if PolicyEngine is touched — prefer not to touch it).
- Start/stop/exec/compose Auda_Systems3.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Request next from CREATED | 2.1 Assessment `CREATED` | One txn: CAS UPDATE `CREATED`→`RESEARCHING` + outbox `assessment.researching` + accepted trace | N/A |
| CLI/API start | `assess` / `POST /api/v1/assessments` | Insert `CREATED`, then `request_next_step`; print/return `RESEARCHING`. Flip 2.1 surface tests that expect `CREATED` | Create errors still 4xx / exit 2 |
| Happy walk | Repeated `request_next_step` | Path through `READY_FOR_REVIEW`; contact event before score event | N/A |
| Skip contact | `RESEARCHED` → `SCORING` | Rejected; unchanged; no outbox | Transition error; rejected trace |
| Exception | In-progress → `PARTIAL` / `FAILED` / `CANCELLED` | Accepted; matching `assessment.*` event + trace | N/A |
| CREATED exception / Epic 3 / terminal next | `CREATED` → `CANCELLED`; any → `APPROVED`/`REJECTED`/`IRRELEVANT`; `request_next_step` from `READY_FOR_REVIEW` or exception | Rejected; no ApprovalService | Transition error |
| Stale CAS | UPDATE `WHERE id=? AND lifecycle_state=<from>` matches 0 rows | Reject; no outbox; rejected trace only | Transition error |
| Illegal SQL | Repo / worker / AppService | No lifecycle UPDATE except WorkflowEngine adapter | Fail test |
| Claim | Unpublished outbox row | SKIP LOCKED (PG) or locked pop (memory); mark claimed/published in the same txn; no lifecycle advance | Concurrent claimers skip locked rows |
| No CRM / discovery stub | Reach `READY_FOR_REVIEW` or `PARTIAL`; worker process | No `crm.sync.requested`; `DiscoveryWorker` no-op; `/health` on `:8081` | N/A |
| assess_company | Direct service call | Still insert-only `CREATED`; no intel fields | N/A |

</frozen-after-approval>

## Code Map

**Read-only:**
- `epics.md:411-435` — Story 2.2 ACs
- `ARCHITECTURE-SPINE.md:110-157` (AD-3), `:194-206` (AD-7), `:208-241` (AD-8; no `crm.sync.requested` here)
- `docs/schemas/domain-event.schema.json` — required envelope; `additionalProperties: false`
- `docs/SOURCE-OF-TRUTH.md:21,25` — CONTACT before SCORING
- `services/policy/engine.py:193-194` — `SEND_EMAIL` hard-deny; do not touch unless pinning follow-up/advance

**Reuse:**
- `services/assessment/service.py:45-70` — `assess_company` INSERT `CREATED` only
- `services/assessment/repository.py:26-27` — `save_assessment` stays insert-only
- `services/assessment/postgres.py:29-52,266-291` — `ensure_schema` + INSERT; no public lifecycle UPDATE
- `services/assessment/factory.py:22-39` — Postgres when `DATABASE_URL` / Compose
- `infra/docker/init/001_company_assessment.sql` — keep; add a new numbered SQL file
- `infra/docker/docker-compose.yml:4-13,22-45` — three services; worker lacks `DATABASE_URL` and repo-root build (`:47-68`)
- `apps/control-api/Dockerfile` — pattern for widening the worker image
- `tests/unit/test_assess_company.py` — flip CLI/API surface assertions that expect `CREATED` (`:126-149`, API parity); keep `assess_company` insert-only `CREATED`; rewrite `:444-466` “no WorkflowEngine in service.py”; keep no-research / no-CRM / no-score / no-draft
- `tests/infra/test_compose_isolation.py` + `test_health_stubs.py:31` — isolation + worker `/health`

**Create:**
- `packages/domain/assessment.py` — expand `LifecycleState`; `AssessmentStateMachine` (pure graph)
- `packages/events/` — `DomainEvent` matching the JSON schema
- `services/assessment/` — `WorkflowEngine` port + memory/Postgres adapters; **only** that adapter may `UPDATE assessments SET lifecycle_state` (`WHERE id=? AND lifecycle_state=<from>` in the same txn as outbox + accepted trace)
- `infra/docker/init/002_*.sql` — `domain_events` + `execution_traces` (picked up by `schema_statements`)
- `services/assessment/service.py` — `request_next_step` + explicit exception request; CLI + API call it after create
- `apps/worker/` — claim + same-txn claimed/published ack; `DiscoveryWorker` no-op; keep `HealthHandler` `:8081`; widen Dockerfile + Compose `DATABASE_URL`
- `tests/unit/` — matrix including stale CAS and claim-ack; SKIP LOCKED SQL in the Postgres claimer; no lifecycle UPDATE outside the engine

**Do not create:** research/signals/contacts/scoring/draft workers, CrmSyncWorker, ApprovalService, email send, Twenty/Redis.

## Tasks & Acceptance

**Execution:**
- [x] `packages/domain/assessment.py` + `packages/events/` -- enum + pure SM + DomainEvent -- AD-3 / NFR-23
- [x] `services/assessment/` -- WorkflowEngine only lifecycle UPDATE; one-txn CAS + outbox + accepted trace; `request_next_step`; assess_company unchanged -- AD-3
- [x] `infra/docker/init/002_*.sql` -- outbox + traces via initdb and apply-on-connect -- AD-7
- [x] `src/acquisition/cli.py` + `apps/control-api/main.py` -- after create, request next; return `RESEARCHING`; flip 2.1 surface `CREATED` assertions -- Story 2.2 trigger
- [x] `apps/worker/` + Compose worker -- SKIP LOCKED claim + same-txn claimed/published ack; no lifecycle advance; DiscoveryWorker no-op; `/health` kept; image + `DATABASE_URL` widened -- AD-7 / AD-10
- [x] `tests/unit/` -- I/O matrix (incl. stale CAS + claim-ack); flip 2.1 no-engine guard; isolation + fingerprints unchanged

**Acceptance Criteria:**
- Given an Assessment in `CREATED` from Story 2.1, when the ApplicationService requests the next step, then only WorkflowEngine / AssessmentStateMachine mutates `lifecycle_state`, the happy path through `READY_FOR_REVIEW` and exceptions `PARTIAL | FAILED | CANCELLED` are implemented, `CONTACT_RESEARCH` is before `SCORING`, and `APPROVED | REJECTED | IRRELEVANT` are rejected without ApprovalService.
- Given an accepted lifecycle transition, when it is persisted, then `lifecycle_state` UPDATE (compare-and-swap on id + from-state), the outbox event, and the accepted ExecutionTrace commit in one transaction; a zero-row UPDATE rejects with no outbox event and a rejected trace only; workers claim with `FOR UPDATE SKIP LOCKED` and mark the row claimed/published in that same transaction without advancing lifecycle; `crm.sync.requested` is not emitted; DiscoveryWorker remains a no-op stub.

## Spec Change Log

## Design Notes

`request_next_step` asks for the unique happy-path successor. Exceptions are an explicit request, not “next”. Outbox rows are the local jobs (AD-7). SKIP LOCKED only holds the row until commit — the claim txn must set claimed/published or the row is visible again. The Compose `_claim_loop` only claims AD-10 discovery types (`company.discovered`, `company.identity_resolved`); it must not ack `assessment.*` so Story 2.3 can claim `assessment.researching`. `claim_and_ack()` without a type filter stays the unfiltered primitive. Worker image today copies only `main.py` — widen like `apps/control-api/Dockerfile` and set worker `DATABASE_URL` to the same Compose Postgres URL as control-api.

## Verification

**Commands:**
- `python3 -m pytest tests/unit tests/infra/test_compose_isolation.py tests/infra/test_health_stubs.py` -- expected: pass, including lifecycle matrix, stale CAS, claim-ack, flipped 2.1 surface `CREATED` + no-engine guard, unchanged isolation + fingerprints

**Manual checks:**
- Compose still three services; host `5434:5432`; `CRM_BASE_URL` default `http://localhost:3000`; no Twenty/Redis; no `crm.sync.requested`; no email send; YAML fingerprinted fields unchanged; no invented `70`.

## Suggested Review Order

**State machine**

- Pure AD-3 graph: CONTACT before SCORING; Epic 3 terminals rejected.
  [`assessment.py:73`](../../packages/domain/assessment.py#L73)

- Surfaces request next; they never UPDATE lifecycle_state.
  [`service.py:77`](../../services/assessment/service.py#L77)

- `request_exception` accepts only PARTIAL | FAILED | CANCELLED.
  [`service.py:81`](../../services/assessment/service.py#L81)

**One-transaction persist**

- Sole SQL mutator: CAS UPDATE + outbox + accepted trace.
  [`workflow_postgres.py:26`](../../services/assessment/workflow_postgres.py#L26)

- Same transaction; zero-row CAS → rejected trace only.
  [`workflow_postgres.py:90`](../../services/assessment/workflow_postgres.py#L90)

- Failed write rolls back when `transaction()` is absent.
  [`workflow.py:130`](../../services/assessment/workflow.py#L130)

- In-memory compare-and-swap under a lock.
  [`memory.py:136`](../../services/assessment/memory.py#L136)

**Surfaces**

- `assess_company` still inserts CREATED only.
  [`service.py:50`](../../services/assessment/service.py#L50)

- CLI create then request_next; print RESEARCHING.
  [`cli.py:31`](../../src/acquisition/cli.py#L31)

- Same two-step path on POST /api/v1/assessments.
  [`main.py:47`](../../apps/control-api/main.py#L47)

**Claim-ack**

- SKIP LOCKED select + claimed/published ack in one txn.
  [`outbox.py:13`](../../services/assessment/outbox.py#L13)

- Compose loop claims only discovery types; never acks `assessment.*`.
  [`main.py:48`](../../apps/worker/main.py#L48)

- Claim does not advance lifecycle; DiscoveryWorker is a no-op.
  [`main.py:35`](../../apps/worker/main.py#L35)

**Schema and Compose**

- Outbox + ExecutionTrace skeleton via initdb and apply-on-connect.
  [`002_domain_events_and_traces.sql:1`](../../infra/docker/init/002_domain_events_and_traces.sql#L1)

- Worker image + DATABASE_URL; still three services, 5434:5432.
  [`docker-compose.yml:47`](../../infra/docker/docker-compose.yml#L47)

**Tests**

- Matrix: happy walk, skip-contact, stale CAS, claim-ack, illegal SQL.
  [`test_lifecycle_events.py:205`](../../tests/unit/test_lifecycle_events.py#L205)
