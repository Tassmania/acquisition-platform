---
name: 'acquisition-platform V0.1'
type: architecture-spine
purpose: build-substrate
altitude: initiative
paradigm: 'event-driven hexagonal (ports & adapters)'
scope: 'Auda AI Customer Acquisition Platform V0.1 — V0.1A assess slice then gated V0.1B discovery'
status: final
created: '2026-08-15'
updated: '2026-08-15'
binds: ['FR-1','FR-2','FR-3','FR-4','FR-5','FR-6','FR-7','FR-8','FR-9','FR-9b','FR-10','FR-11','FR-12','FR-13','FR-14','FR-15','FR-16','FR-17','FR-18','FR-19','FR-20','FR-25','FR-24']
sources:
  - '_bmad-output/planning-artifacts/prds/prd-acquisition-platform-2026-08-15/prd.md'
  - '_bmad-output/planning-artifacts/prds/prd-acquisition-platform-2026-08-15/addendum.md'
  - 'docs/ (DOC-002–010, schemas, examples)'
  - 'docs/adr/ (esp. ADR-001–013, 016–017, 019, 021, 022, 023)'
companions: []
---

# Architecture Spine — acquisition-platform V0.1

## Design Paradigm

**Event-driven hexagonal (ports & adapters).** Agents implement `PlatformAgent` and call **platform interfaces only**. Domain services own Assessment lifecycle, Evidence chain, and deterministic scoring. Provider SDKs live exclusively in adapters. Domain events record what happened; a WorkflowEngine records where we are next — never collapse the two (ADR-008/009).

```mermaid
flowchart TB
  subgraph surfaces [Surfaces]
    CLI[CLI]
    API[Control API]
    UI[Reviewer UI later]
  end
  subgraph control [Control / Application]
    AppSvc[AssessmentApplicationService]
    Policy[PolicyEngine]
    Registry[AgentRegistry]
    ApprovalSvc[ApprovalService]
    DiscJobs[DiscoveryJob model]
  end
  subgraph exec [Execution]
    WF[WorkflowEngine Assessment SM]
    Bus[EventBus]
    AW[AssessmentWorkers]
    CW[CrmSyncWorker]
    DW[DiscoveryWorker stub]
  end
  subgraph domain [Domain]
    Assess[Assessment aggregate]
    Twin[Company Digital Twin]
    EvChain[Evidence→Observation→Signal]
    Score[ScoringService]
  end
  subgraph ports [Ports]
    AI[AIGateway]
    CRM[CRMAdapter]
    Email[EmailProvider]
    Disc[DiscoveryConnector]
    Enrich[ContactEnrichmentProvider]
    Store[ObjectStore]
  end
  subgraph adapters [Adapters]
    AIad[LLM vendor adapters]
    Twenty[TwentyCRMAdapter]
    Gmail[GmailAdapter no-send]
    LocalBus[PostgresOutboxEventBus]
    LocalFS[LocalObjectStore]
  end
  CLI --> AppSvc
  API --> AppSvc
  UI --> AppSvc
  UI --> ApprovalSvc
  AppSvc --> WF
  AppSvc --> Policy
  ApprovalSvc --> Policy
  WF --> Bus
  Bus --> AW
  Bus --> CW
  Bus --> DW
  AW --> Assess
  AW --> EvChain
  AW --> Score
  AW --> AI
  CW --> CRM
  DW --> Disc
  AW --> Enrich
  AW --> Store
  AI --> AIad
  CRM --> Twenty
  Email --> Gmail
  Bus --> LocalBus
  Store --> LocalFS
```

Dependency rule: `apps/agents → packages/agent-sdk → packages/domain|events` ; `services/* → packages/domain + ports` ; `connectors|adapters → ports implementations` . **Never** `agents → connectors` or `domain → provider SDKs`.

## Invariants & Rules

### AD-1 — Vertical slice before platform abstraction `[ADOPTED]`

- **Binds:** all V0.1 work; ADR-001
- **Prevents:** discovery/SDK hardening blocking the assess path; premature multi-tenant SaaS abstractions
- **Rule:** Ship V0.1A `assess_company` end-to-end and accept it before coding V0.1B discovery connectors. Harden Agent/Connector SDKs only after ~10–20 successful Chilean Assessments.

### AD-2 — Assessment is the aggregate of record

- **Binds:** FR-2, FR-9, FR-9b, FR-13, FR-16, FR-25; DOC-003 gap closure
- **Prevents:** lifecycle state living only in workflows/events without a durable row; dual scores orphaned on `CompanyScore`
- **Rule:** Persist `Assessment` with at least: `id`, `tenant_id`, `company_id`, `campaign_id` + `campaign_version`, `lifecycle_state`, `crm_sync_status`, `opportunity_score`, `assessment_confidence`, `confidence_formula_version`, `qualification`, `scoring_profile_id/version`, reproducibility metadata (agent/prompt/model versions, evidence refs), and links to Evidence/Observations/Signals/Contacts/Draft/ExecutionTrace. DOC-003 entities remain; Assessment is additive and authoritative for a run.

### AD-3 — Assessment lifecycle state machine `[ADOPTED]`

- **Binds:** PRD §5.2; FR-11; FR-17
- **Prevents:** CONTACT after score; inventing FALSE from missing evidence; PARTIAL excluded from review
- **Rule:** Only `WorkflowEngine` / `AssessmentStateMachine` may mutate `lifecycle_state`. Workers and ApplicationServices **request** transitions via commands; they never `UPDATE assessments SET lifecycle_state=…` directly. Canonical happy path:

```text
CREATED → RESEARCHING → RESEARCHED → CONTACT_RESEARCH → SCORING → SCORED
  → DRAFTING → READY_FOR_REVIEW → APPROVED | REJECTED | IRRELEVANT
```

`CONTACT_RESEARCH` **before** `SCORING` is mandatory (contactability Signals feed the Scoring Profile). Exception states: `PARTIAL` | `FAILED` | `CANCELLED`. `PARTIAL` and `READY_FOR_REVIEW` both appear in the Sales Reviewer queue. Absence of evidence → Signal `UNKNOWN`, never coerced to `FALSE`. Partial/failure outcomes follow the PRD normative table (§5.2).

```mermaid
stateDiagram-v2
  [*] --> CREATED
  CREATED --> RESEARCHING
  RESEARCHING --> RESEARCHED
  RESEARCHING --> PARTIAL
  RESEARCHING --> FAILED
  RESEARCHING --> CANCELLED
  RESEARCHED --> CONTACT_RESEARCH
  RESEARCHED --> PARTIAL
  RESEARCHED --> FAILED
  RESEARCHED --> CANCELLED
  CONTACT_RESEARCH --> SCORING
  CONTACT_RESEARCH --> PARTIAL
  CONTACT_RESEARCH --> FAILED
  CONTACT_RESEARCH --> CANCELLED
  SCORING --> SCORED
  SCORING --> PARTIAL
  SCORING --> FAILED
  SCORING --> CANCELLED
  SCORED --> DRAFTING
  SCORED --> PARTIAL
  SCORED --> FAILED
  SCORED --> CANCELLED
  DRAFTING --> READY_FOR_REVIEW
  DRAFTING --> PARTIAL
  DRAFTING --> FAILED
  DRAFTING --> CANCELLED
  READY_FOR_REVIEW --> APPROVED
  READY_FOR_REVIEW --> REJECTED
  READY_FOR_REVIEW --> IRRELEVANT
  PARTIAL --> APPROVED
  PARTIAL --> REJECTED
  PARTIAL --> IRRELEVANT
```

### AD-4 — CRM Sync Status orthogonal to lifecycle `[ADOPTED]`

- **Binds:** FR-13; ADR-022; SM-5
- **Prevents:** CRM outage forcing re-research; sync failures invalidating Assessments; lifecycle workers owning CRM retries
- **Rule:** `crm_sync_status ∈ {CRM_SYNC_PENDING, CRM_SYNC_SUCCEEDED, CRM_SYNC_FAILED}` is independent of `lifecycle_state`. Completing intelligence may set sync to `PENDING` and emit `crm.sync.requested`. `CrmSyncWorker` alone advances sync status. Retry sync uses stable business idempotency keys — never a new Assessment. CRM failure must not transition lifecycle to `FAILED`.

### AD-5 — Typed Signals; dual scores; Confidence formula v1 `[ADOPTED bounds / ASSUMPTION weights]`

- **Binds:** FR-8, FR-9, FR-9b; ADR-021; ADR-017
- **Prevents:** boolean-only Signals; Opportunity Score used as confidence; LLM self-report as sole confidence; silent UNKNOWN→FALSE
- **Rule:**
  1. Signal value space is exactly the enum **`TRUE | FALSE | UNKNOWN | LIKELY | UNLIKELY`**, plus an optional numeric `signal_confidence` ∈ [0,1] that does **not** replace the enum. Absence of evidence → `UNKNOWN`, never coerced to `FALSE`. Scoring Profile maps enum values → Opportunity Score (0–100, deterministic; AI must not hide arithmetic). Do not invent alternate typed-value schemas in V0.1.
  2. **Opportunity Score ≠ Assessment Confidence.** Store both on Assessment.
  3. **Assessment Confidence v1** (`assessment_confidence_v1`), 0–100, deterministic:

```text
AC = 100 × (0.40·Coverage + 0.25·Certainty + 0.25·EvidenceStrength + 0.10·Freshness)

Coverage         = |required Signals ≠ UNKNOWN| / |Scoring Profile required Signals|
Certainty        = 1 − (|material LIKELY∪UNLIKELY| / |material Signals|)   # empty → 0
EvidenceStrength = |material Observations with FR-7 Evidence| / |material Observations|
Freshness        = 1 − (|material items past stale_after| / |material items|)
                   # no Campaign freshness policy → Freshness = 1.0
```

Clamp to `[0, 100]`. Version with Scoring Profile / Campaign. **v1 intentionally excludes LLM self-report** (stricter than FR-9b's optional mapped input; may add as an explicit weighted term in a later formula version). Source-class tiers, if Campaign defines them, multiply EvidenceStrength contributions — default weight 1.0. Campaign Owner must accept before Scoring Profile freeze; recalibrate after 10–20 Assessments without changing FR-9b factor set.

Qualification (FR-10): Campaign `qualification_threshold` on Opportunity Score; optional `minimum_assessment_confidence` — if unset, confidence is display/log only and does not block Qualification.

### AD-6 — Evidence-first + decision reproducibility `[ADOPTED]`

- **Binds:** FR-7, FR-12, FR-25; ADR-016; SM-2, SM-4b
- **Prevents:** claims without provenance; non-reconstructible scores/drafts
- **Rule:** Chain `Source → Evidence → Observation → Signal → OpportunityScore → Qualification → OutreachDraft`. Every materially important Observation (supports a Scoring Profile Signal, an Outreach claim, or Reviewer decision-relevant profile fact) stores Evidence (source, timestamps, extractor/version, confidence, fingerprint/ref). **Run-scoped provenance:** Evidence/Observation/Signal rows used for a score are linked to `assessment_id` (and may also project onto the Company twin). Twin projections must not be scored independently of the Assessment’s run-scoped set. Assessment records Campaign/config version, Scoring Profile version, agent/prompt/model versions, Evidence refs, and Confidence formula version. Not byte-identical LLM replay.

### AD-7 — Execution boundaries: control vs workers vs adapters

- **Binds:** DOC-002; ADR-008/009/010/011; addendum agent path
- **Prevents:** Pub/Sub-as-workflow; agent→Gmail/CRM/secrets; dual owners of Assessment mutation
- **Rule:**
  - **Control plane** (Control API + CLI sharing one ApplicationService): authz, Campaign load, enqueue Assessment, query status, Approvals — **no provider SDKs**.
  - **WorkflowEngine:** durable Assessment state + “what next”; V0.1 = **persisted Postgres state machine** `[ASSUMPTION]`; Temporal-compatible port later. Replay of workflow/events must not repeat external side effects (idempotent adapters).
  - **EventBus:** “what happened”; at-least-once; consumers idempotent. Local adapter = **Postgres outbox + `FOR UPDATE SKIP LOCKED` job claims** `[ASSUMPTION]`; prod adapter = GCP Pub/Sub. Redis is Twenty’s dependency, not the platform bus.
  - **Workers:** Assessment stage workers (research, contact, signals, score, draft) and **separate** `CrmSyncWorker`. Discovery worker is a stub until V0.1B. Workers are effectively stateless beyond claimed job + domain reads. Workers mutate Assessment **intelligence fields** (scores, qualification, draft links, traces) only through Assessment aggregate / domain service APIs — never raw SQL on those columns.
  - **ScoringService:** in-process domain service, deterministic, no LLM.
  - **AIGateway (ADR-010):** sole LLM entry; owns structured-output validation, provider retries, model/prompt policy hooks, and usage/cost telemetry emitted to Execution Trace.
  - **Required ports (DOC-002/009):** `AIGateway`, `CRMAdapter`, `EmailProvider`, `DiscoveryConnector`, `ContactEnrichmentProvider`, `EventBus`, `WorkflowEngine`, `SecretProvider`, `ObjectStore` (local filesystem V0.1; Cloud Storage later).
  - Agents → `PlatformAgent` → ports → adapters only.

### AD-8 — `assess_company(domain, campaign)` path (V0.1A)

- **Binds:** FR-2, FR-4; UJ-1; DOC-010 Phase 1
- **Prevents:** CLI/API divergence; discovery required for first acceptance; twin duplication
- **Rule:** Single ApplicationService path for `acquisition assess --domain … --campaign …` and `POST /api/v1/assessments`. Identity resolution (FR-4): match Company by deterministic identifiers first (normalized domain, known registration ids); else confidence-based matching; re-assess of the same domain attaches to the same Digital Twin. Persona *hypotheses* may appear in RESEARCHING; named Contact Candidates (with source + verification state) are produced in CONTACT_RESEARCH.

```mermaid
sequenceDiagram
  participant Op as Operator
  participant App as AssessmentApplicationService
  participant WF as WorkflowEngine
  participant Bus as EventBus
  participant W as AssessmentWorkers
  participant Score as ScoringService
  participant CRM as CrmSyncWorker
  Op->>App: assess(domain, campaign_id)
  App->>App: resolve/create Company FR-4
  App->>WF: create Assessment CREATED
  App->>Bus: assessment.created
  Bus->>W: RESEARCHING…RESEARCHED
  W->>W: Evidence/Observations/Signals
  Bus->>W: CONTACT_RESEARCH
  W->>W: contacts + contactability Signals
  Bus->>W: SCORING
  W->>Score: OpportunityScore + Confidence v1
  Bus->>W: DRAFTING
  W->>WF: READY_FOR_REVIEW or PARTIAL or FAILED
  Note over WF,CRM: crm.sync.requested only if READY_FOR_REVIEW or PARTIAL
  WF->>Bus: crm.sync.requested
  Bus->>CRM: sync (retryable)
  App-->>Op: assessment_id + dual scores + lifecycle + crm_sync_status
```

Emit `crm.sync.requested` only when lifecycle reaches `READY_FOR_REVIEW` or `PARTIAL` — not on `FAILED`/`CANCELLED`. No email send. Minimal Reviewer UI only after this CLI/API path works.

### AD-9 — Retryable CRM sync worker

- **Binds:** FR-13, FR-18; ADR-012/022; DOC-005 §5
- **Prevents:** sync logic inside Assessment workers; non-idempotent CRM upserts
- **Rule:** `CrmSyncWorker` consumes `crm.sync.requested`; calls `CRMAdapter` (Twenty initial at `CRM_BASE_URL`, locally `http://localhost:3000` per AD-17); sets `CRM_SYNC_SUCCEEDED` or `CRM_SYNC_FAILED`. Transient failures: exponential backoff. Rate limits: honor retry-after. Invalid/policy errors: no blind retry. Exhausted/unknown: dead-letter + manual retry endpoint that **does not** re-run research. Idempotency key = stable business action (`assessment_id` + sync operation), not retry UUID. **CRMAdapter owns** the provisional Twenty object/field/stage map (versioned in `connectors/crm/twenty/`); ratify during the CRM adapter epic — do not fork a second map in workers or Reviewer UI.

### AD-10 — V0.1B discovery hooks without expanding V0.1A

- **Binds:** FR-1, FR-24; ADR-001/018; DOC-009 DiscoveryConnector
- **Prevents:** connector coding before V0.1A gate; forked assess pipeline; restricted-platform scraping
- **Rule:** In V0.1A shape only: (1) Campaign `discovery_sources: []` allowed; (2) `DiscoveryJob` entity + statuses; (3) `DiscoveryConnector` port; (4) reserved events `company.discovered`, `company.identity_resolved`; (5) `DiscoveryWorker` no-op stub; (6) repo dirs `services/discovery/`, `connectors/chile/` may exist empty. V0.1B enqueues Assessments onto the **same** AD-8 path. No connector implementations, no FR-26 continuous crawl, until V0.1A acceptance.

### AD-11 — No email send; EmailProvider port only `[ADOPTED]`

- **Binds:** ADR-013; FR-21–23 deferred
- **Prevents:** accidental send; missing future seam
- **Rule:** Implement `EmailProvider` interface; Gmail adapter may exist as dry-run/no-op. Domain models Communication/Draft. **Sending is out of V0.1.**

### AD-12 — Policy, autonomy, secrets `[ADOPTED]`

- **Binds:** FR-19, FR-20; ADR-014/015; addendum §6
- **Prevents:** prompt injection enabling tools/credentials; secrets in prompts/logs; ad-hoc autonomy flags
- **Rule:** Autonomy Mode = MANUAL in V0.1A. Kill switch stops external actions. Policy hierarchy most-restrictive-wins: Global → Tenant → Campaign → Action → Execution context. Secrets via `SecretProvider` only — never in prompts, ordinary logs, or source control. Persist autonomy switch fields on Tenant/Campaign policy (all false / MANUAL in V0.1A except where CRM sync is explicitly attempted): `global_autonomy_enabled`, `campaign_autonomy_enabled`, `auto_send_email`, `auto_follow_up`, `auto_create_crm_records`, `auto_advance_pipeline`, `minimum_opportunity_score`, `minimum_confidence`, daily/hours limits, `require_verified_contact`, `require_no_risk_flags`.

### AD-13 — Approval record + invalidation

- **Binds:** FR-14, FR-15
- **Prevents:** untracked reviewer decisions; stale Approvals after payload edits; dual owners of APPROVED
- **Rule:** `Approval` is a durable control-plane record: requested action, payload hash, reviewer, decision, edits, timestamp, policy/campaign version, agent/version, evidence refs. **ApprovalService** writes Approval rows only; **WorkflowEngine** alone transitions `READY_FOR_REVIEW|PARTIAL → APPROVED|REJECTED|IRRELEVANT` after an Approval decision is recorded. Material change to the approved payload **invalidates** the Approval (`valid=false`) and, if lifecycle was `APPROVED`, WorkflowEngine transitions back to `READY_FOR_REVIEW`. **Scope:** Approval gates future consequential actions (email send, pipeline advance, autonomy). **CRM sync of the intelligence package (AD-4/AD-9) does not require Approval** and may run on `READY_FOR_REVIEW`/`PARTIAL`.

### AD-14 — Campaign YAML V0.1A acceptance subset `[ADOPTED]`

- **Binds:** FR-1
- **Prevents:** drifting Campaign schemas that break acceptance
- **Rule:** V0.1A Campaign YAML must include: `id` + version; geography; language; Autonomy Mode = MANUAL; Scoring Profile id/version (or inline); qualification threshold; target personas; outreach language + messaging policy ref (no-unsupported-legal-claims); optional `minimum_assessment_confidence` (unset = display-only). `discovery_sources` optional empty. Extra fields allowed if ignored safely.

### AD-15 — Monorepo boundary + Cursor CLI `[ADOPTED]`

- **Binds:** ADR-002, ADR-020
- **Prevents:** burying acquisition code inside Auda product repos; non-CLI-first operator path
- **Rule:** This platform lives in a **separate Git monorepo** from Auda product repos. Cursor CLI is the preferred operator/dev interface alongside the Control API. Local runtime topology is AD-17 — do not embed Auda product or Twenty infrastructure into this repo’s Compose.

### AD-16 — Contact model ownership

- **Binds:** FR-11; DOC-003 Person/ContactPoint
- **Prevents:** dual contact owners (ContactCandidate vs Person) with clashing CRM hashes
- **Rule:** V0.1 Assessment-scoped **`ContactCandidate`** is the write model produced in CONTACT_RESEARCH (source + verification_state required). Optional link to twin `Person`/`ContactPoint` when identity resolves. CRM sync and Approval payload hashes read ContactCandidates for the Assessment — not a parallel contact table invented by the CRM worker.

### AD-17 — Local Docker: reuse workstation Twenty; platform owns Postgres `[ADOPTED]`

- **Binds:** ADR-003, ADR-005, ADR-007, ADR-012, ADR-023; workstation reality 2026-08-15
- **Prevents:** touching Auda_Systems3 Docker; a second Twenty on `:3000`; sharing Twenty’s DB; host port collisions on `:5432` / `:5433` / `:6379`
- **Rule:**
  1. **Auda_Systems3 is off-limits.** Never start, stop, restart, exec, compose, migrate, or bind to the Auda_Systems3 / `compliance-*` stack (`compliance-db-local`, `compliance-pgbouncer-local`, `compliance-redis-local`, host `:5432` / `:5433` / `:6379`, or `Documents/Auda_Systems3/docker-compose.local.yml`). Treat that project as a foreign system.
  2. **CRM is external.** Reuse the already-running Twenty Compose at `~/twenty` — image **`twentycrm/twenty:v2.31.1`**, server at **`http://localhost:3000`**. `CRMAdapter` talks to that URL. This repo’s Compose **must not** start `twenty`, Twenty’s Postgres, or Twenty’s Redis. Do not `docker compose` against `~/twenty` unless the operator explicitly asks to start/stop Twenty.
  3. **Platform Postgres is dedicated.** `infra/docker/` runs **this platform’s** PostgreSQL only (canonical domain, outbox, workflow SM). Host port **`5434:5432`**. Do **not** use `twenty-db-1` or any Auda_Systems3 database.
  4. **No platform Redis.** Local EventBus remains Postgres outbox + `SKIP LOCKED` (AD-7).
  5. Platform Compose services: `control-api` · `worker` · `postgres` only. Twenty is an **external** dependency (`CRM_BASE_URL=http://localhost:3000`).
  6. Pin Twenty client/docs/adapter tests to **`v2.31.1`**. Never float `latest`.
  7. Allowed Docker actions for this project: read-only inspect of Twenty if needed; create/manage **only** containers defined under `acquisition-platform/infra/docker/`.

## Consistency Conventions

| Concern | Convention |
| --- | --- |
| IDs | Prefer UUID v7 via `uuid6`/`uuid7` library on Python 3.13 (stdlib `uuid.uuid7` is 3.14+); opaque string IDs on API |
| Time | UTC ISO-8601; twin fields `observed_at`, `last_verified_at`; Campaign `stale_after` |
| Events | Conform to `docs/schemas/domain-event.schema.json`; `additionalProperties: false` |
| Lifecycle events | `assessment.<lifecycle_phase>` (e.g. `assessment.contact_research.started`, `assessment.ready_for_review`) + `company.*` / `crm.*`. **Supersedes DOC-005 catalog order:** contact events before score events for Assessment runs (PRD AD-3). Assessment lifecycle events are authoritative; `company.researched`/`company.scored` may still emit as twin projections. |
| Execution Trace | Every agent/tool run records timing, inputs/outputs refs, errors, and **estimated AI usage/cost** attributable by `campaign_id` / `company_id` / `agent` / `model` (FR-16, SM-4) |
| Errors | Typed domain errors; worker failures recorded on Execution Trace; exhausted → `FAILED` |
| Idempotency | External writes keyed by stable business action id |
| Naming | Python packages `snake_case`; events `dot.case`; ports `PascalCase` protocols |
| Config | Versioned Campaign YAML under `configs/campaigns/` per AD-14; Scoring Profiles versioned beside Campaigns |
| Claims | Observations distinguish fact vs inference vs recommendation where claims policy applies; unsupported legal/compliance conclusions prohibited (FR-12) |
| Auth V0.1 | Single-operator local auth sufficient until Reviewer UI epic `[ASSUMPTION]` |
| Local CRM | External Twenty `v2.31.1` at `http://localhost:3000` (AD-17); not a Compose service in this repo |
| Local platform DB | Compose Postgres on host port **5434** (AD-17) |
| Off-limits Docker | Auda_Systems3 / `compliance-*` — never touch (AD-17) |
| Tenant | Single logical tenant in V0.1; keep `tenant_id` on rows for future multi-tenant boundaries |
| Identity match | Confidence-match threshold for FR-4 second pass lives in Campaign/config; default conservative `[ASSUMPTION: 0.92]` until calibrated |
| Observability | Structured logs + trace ids correlated to `assessment_id` / `correlation_id`; metrics deferred beyond AI cost attribution |
| i18n | Campaign language drives draft language (Spanish for Auda Chile) |
| Rate/cost | Conservative AI and connector rate limits via AIGateway + worker policies (beyond CRM retry-after) |

## Stack

| Name | Version |
| --- | --- |
| Python | 3.13 (baseline; 3.14.7 current latest as of 2026-08-15) |
| PostgreSQL (platform) | 18.x in `infra/docker/`; host **5434:5432** (do not share Twenty PG16 or Auda PG15) |
| Docker Compose | `docker compose` CLI plugin (current line ~5.4 as of 2026-08) — this repo: api + worker + platform postgres only |
| Twenty CRM | **`twentycrm/twenty:v2.31.1`** already running via `~/twenty` on **localhost:3000** — external; never `latest` |
| Event transport (local) | Postgres outbox + SKIP LOCKED `[ASSUMPTION]` |
| Event transport (prod) | GCP Pub/Sub |
| WorkflowEngine V0.1 | Persisted Postgres state machine `[ASSUMPTION]` |
| AI Gateway | Provider-independent port (vendor unpinned) |
| Email | Gmail / Google Workspace via `EmailProvider` — no send |
| Prod target | GCP Cloud Run, Pub/Sub, Secret Manager, Cloud SQL |
| Explicit non-goals V0.1 | Kubernetes, graph DB, Temporal (port reserved), multi-tenant SaaS UX |

## Structural Seed

```text
acquisition-platform/
  apps/
    control-api/          # FastAPI (or equivalent) — CLI shares services
    reviewer-web/         # Sales Reviewer UI after V0.1A CLI/API gate
  agents/
    website-research/
    signal-extraction/
    contact-research/
    outreach/
  services/
    assessment/           # ApplicationService + state machine
    scoring/              # Deterministic Opportunity + Confidence v1
    crm-sync/             # CrmSyncWorker
    discovery/            # stub until V0.1B
    policy/
  connectors/
    chile/                # empty until V0.1B
    web/
    crm/twenty/
    email/gmail/          # interface / dry-run
  packages/
    agent-sdk/            # PlatformAgent
    domain/               # Assessment, Company, Evidence chain
    events/               # schemas + envelopes
    ai-gateway/
    observability/
  configs/campaigns/auda-chile/
  infra/docker/           # Compose: control-api, worker, platform postgres :5434 — Twenty is external
  infra/gcp/              # later
  tests/
```

```mermaid
erDiagram
  Campaign ||--o{ Assessment : versions
  Company ||--o{ Assessment : assessed_by
  Assessment ||--o{ Signal : produces
  Assessment ||--o{ Evidence : cites
  Assessment ||--o{ Observation : materializes
  Assessment ||--o{ ContactCandidate : may_have
  Assessment ||--o| OutreachDraft : drafts
  Assessment ||--o| ExecutionTrace : records
  Assessment ||--o{ Approval : may_have
  Company ||--o{ CompanyIdentifier : identified_by
  Observation ||--o{ Evidence : supported_by
  Signal ||--o{ Observation : derived_from
  DiscoveryJob ||--o{ Company : seeds
  ContactCandidate {
    string source
    string verification_state
  }
  Assessment {
    string lifecycle_state
    string crm_sync_status
    int opportunity_score
    float assessment_confidence
    string confidence_formula_version
  }
  Approval {
    string payload_hash
    string decision
  }
```

**Local topology (AD-17):** this repo Compose = `control-api` · `worker` · `postgres` (host **5434**). Twenty CRM = **external** `~/twenty` stack, `twentycrm/twenty:v2.31.1` at `http://localhost:3000`. **Never touch Auda_Systems3 Docker** (`compliance-*`, `:5432`/`:5433`/`:6379`). Do not start a second Twenty. **Prod:** Cloud Run services for API/worker, Cloud SQL Postgres, Pub/Sub, Secret Manager; Twenty hosting remains separate.

## Capability → Architecture Map

| Capability / Area | Lives in | Governed by |
| --- | --- | --- |
| FR-1 Campaign YAML | `configs/campaigns/` + domain Campaign | AD-1, AD-10, AD-14 |
| FR-2 assess CLI/API | `apps/control-api` + `services/assessment` | AD-8, AD-15 |
| FR-3–5 Company twin + freshness | `packages/domain` | AD-2, AD-6, AD-8 |
| FR-6–8 research / Evidence / Signals | agents + domain | AD-5, AD-6 |
| FR-9 / FR-9b dual scores | `services/scoring` | AD-5 |
| FR-10 Qualification | scoring + Campaign rules | AD-5 |
| FR-11 CONTACT_RESEARCH | contact-research agent + SM | AD-3, AD-8, AD-16 |
| FR-12 Outreach draft (no send) | outreach agent | AD-6, AD-11 |
| FR-13 CRM sync | `services/crm-sync` + Twenty adapter → external `localhost:3000` | AD-4, AD-9, AD-17 |
| FR-14–15 Reviewer / Approval | `apps/reviewer-web` + ApprovalService | AD-3, AD-5, AD-13 |
| FR-16–18 Trace / retry / audit | ExecutionTrace + workers + AIGateway | AD-7, AD-9 |
| FR-19–20 policy / kill switch | `services/policy` | AD-12 |
| FR-24 discovery (hooks only in V0.1A) | DiscoveryJob + port stub | AD-10 |
| FR-25 reproducibility | Assessment metadata | AD-6 |

## Deferred

| Item | Why it can wait |
| --- | --- |
| Temporal (or other durable workflow product) | ADR-009 allows persisted SM until long-wait/follow-up needs |
| Redis/Streams as platform bus | Postgres outbox sufficient for single-operator V0.1A; revisit on fan-out |
| Exact Twenty object/stage field map | Owned by CRMAdapter (AD-9); ratify in CRM adapter epic — non-blocking for assess core |
| Reviewer UI auth model | After CLI/API acceptance |
| Evidence retention vs derived Observations | Before GCP production deploy |
| Chilean discovery source allowlist (2–3) | Hard gate before V0.1B epic |
| Confidence weight recalibration | After 10–20 Assessments; keep FR-9b factors |
| Email send / reply / follow-up (FR-21–23) | Interfaces only in V0.1 |
| Contact-level DNC vs company IRRELEVANT | Before send epic |
| Multi-tenant SaaS, K8s, graph DB, visual builder | Explicit non-goals |
| Agent/Connector SDK hardening | After ~10–20 successful Assessments |
| Law 21.719 primary citations in DOC-006 | Content follow-up; not Platform core |
| SM-1 / SM-6 numeric product targets | Product metrics; not architecture invariants |
| DOC-005 event catalog order (score before contact) | Superseded by PRD §5.2 / AD-3; update docs in a later doc sync |
| ContactEnrichmentProvider real vendors | Port required; concrete enrichers optional until CONTACT_RESEARCH needs them |
| Cloud SQL Postgres minor vs local 18.x on :5434 | Pin compatible minor at GCP deploy; local may track upstream faster |
| Full metrics/APM stack | Beyond AI cost attribution + structured logs until ops epic |
