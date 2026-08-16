# Reconcile: Architecture Spine ↔ Docs Pack (ADRs + DOC-002/005/009)

**Date:** 2026-08-15  
**Spine:** `ARCHITECTURE-SPINE.md` (acquisition-platform V0.1, draft)  
**Scope:** ADR-001, 008, 009, 010, 011, 012, 013, 016, 017, 019, 021, 022; skim DOC-002, DOC-005, DOC-009  
**Verdict:** **FAIL**

---

## Method

For each listed ADR/DOC constraint: mark **LANDED** (spine states equivalently), **PARTIAL** (port/concept present, normative detail missing), **MISSING** (accepted constraint absent), or **CONTRADICTS** (docs and spine conflict). Deferred V0.1 email/follow-up content is not scored as FAIL unless the spine omits the required seam.

---

## 1. ADR-by-ADR

| ADR | Decision (normative) | Spine landing | Notes |
| --- | --- | --- | --- |
| **ADR-001** | Vertical slice before generic platform | **LANDED** | AD-1: V0.1A `assess_company` before V0.1B connectors; SDK harden after ~10–20 Assessments. |
| **ADR-008** | Versioned domain events; prod Pub/Sub; at-least-once; idempotent consumers | **LANDED** | AD-7 + Consistency Conventions + Stack (local outbox / prod Pub/Sub). |
| **ADR-009** | Pub/Sub ≠ workflow; WorkflowEngine; V0.1 persisted SM; Temporal-compatible later | **LANDED** | AD-7 + Deferred Temporal + Stack. Opening paradigm states never collapse event vs workflow. |
| **ADR-010** | AI Gateway owns routing, structured output, retries, telemetry, prompt/model policy, cost tracking | **PARTIAL** | Port `AIGateway` + `packages/ai-gateway/` + “provider-independent” land. **Gateway ownership duties (structured output, retries, telemetry, prompt/model policy, cost tracking) are not stated.** |
| **ADR-011** | Agents implement `PlatformAgent`; framework is adapter detail | **LANDED** | Paradigm, AD-7, Structural Seed `agent-sdk`. |
| **ADR-012** | Twenty initial CRM via `CRMAdapter` | **LANDED** | AD-9, adapters diagram, Stack, Compose topology. |
| **ADR-013** | Gmail / Workspace via `EmailProvider` | **LANDED** | AD-11: interface + Gmail dry-run/no-send; send out of V0.1 (compatible with ADR provider choice). |
| **ADR-016** | Evidence + provenance for material AI observations; chain to scores/outreach | **LANDED** | AD-6 Evidence→Observation→Signal→… chain; reproducibility metadata. |
| **ADR-017** | Deterministic scoring arithmetic (not AI-hidden) | **LANDED** | AD-5 + ScoringService in-process, no LLM. |
| **ADR-019** | No Kubernetes in V0.1 | **LANDED** | Explicit non-goals + Cloud Run / Compose. |
| **ADR-021** | Dual metrics; UNKNOWN ≠ FALSE; Confidence not LLM-only | **LANDED** | AD-5 typed Signals + dual scores + formula v1 + UNKNOWN rule in AD-3. |
| **ADR-022** | Assessment complete independent of CRM sync; separate sync status/worker | **LANDED** | AD-4 + AD-9. |

### ADR constraints that did not fully land

1. **ADR-010** — AI Gateway must own: routing, structured output, retries, telemetry, prompt/model policy, **cost tracking**. Spine only asserts a provider-independent port/vendor-unpin.

---

## 2. DOC skim

### DOC-002 — System Architecture

| Constraint | Landing | Notes |
| --- | --- | --- |
| Event-driven control + execution + adapters | **LANDED** | Paradigm + diagram + AD-7. |
| Control plane: no provider SDKs | **LANDED** | AD-7. |
| Workers stateless; durable state in Postgres/workflow/events/object store | **PARTIAL / MISSING** | Persistence story lands; **“workers should be stateless” not stated.** |
| Required ports: AIGateway, CRMAdapter, EmailProvider, DiscoveryConnector, EventBus, WorkflowEngine, SecretProvider | **LANDED** (SecretProvider in AD-12) | Named in AD-7 / AD-10 / AD-11 / AD-12. |
| Required ports: **ContactEnrichmentProvider**, **ObjectStore** | **MISSING** | Not in ports diagram, Stack, Structural Seed, or Deferred. |
| Local Compose: API, worker, Postgres, Twenty, local event transport | **LANDED** | Matches spine topology. |
| Optional local object storage / prod Cloud Storage for snapshots | **MISSING** | Prod list: Cloud Run, Pub/Sub, Secret Manager, Cloud SQL — **no GCS / ObjectStore**. |
| Failure model (idempotency, DLQ, kill switch, policy block) | **PARTIAL** | AD-9 / AD-12 / conventions cover sync + kill switch; full DOC-002 failure matrix not restated. |
| Trust boundaries (untrusted web ≠ tools/secrets/prompts) | **LANDED** | AD-12. |
| Quality-attribute priority order (auditability → … → autonomy) | **MISSING** | Not in spine. |
| Named logical services (Identity Resolution, Company Intelligence, Contact, Communication, Approval, Provider Configuration) | **PARTIAL** | Collapsed into domain + agents + ApplicationService; DOC-002 §8 monorepo allows this — not scored as FAIL. |
| Reply Classifier / Follow-up in execution plane | **Deferred OK** | Email send deferred; interfaces only. |

### DOC-005 — Events & Workflows

| Constraint | Landing | Notes |
| --- | --- | --- |
| Event bus = what happened; WorkflowEngine = what next | **LANDED** | Paradigm + AD-7. |
| Event envelope fields | **LANDED by ref** | Consistency → `docs/schemas/domain-event.schema.json` (covers DOC-005 required set; optional causation/campaign/idempotency as nullable). |
| At-least-once + idempotent consumers | **LANDED** | AD-7. |
| Retry classification (transient / rate-limit / invalid / policy / DLQ) | **LANDED** (CRM path) | AD-9; generalizable. |
| Initial event catalog | **PARTIAL + CONTRADICTS (order)** | Spine adds `assessment.{state}` and keeps `company.*` / `crm.*`. Catalog coexistence is OK if additive. **Listed DOC-005 order places `company.score*` before `contact.discovery*`**; spine **AD-3 mandates CONTACT_RESEARCH before SCORING**. |
| Workflow persisted fields (id/type/version, wake-up, pending action, retry, policy snapshot, correlation, …) | **MISSING** | Spine assumes Postgres SM; does not enumerate DOC-005 §7 state shape. |
| Replay must not repeat external side effects | **MISSING** | AD-6 covers score/draft reconstructibility, not replay side-effect ban. |
| Follow-up wait workflow | **Deferred OK** | Explicit Deferred / no-send. |

### DOC-009 — API & Integration Contracts

| Constraint | Landing | Notes |
| --- | --- | --- |
| No provider SDKs in domain | **LANDED** | Dependency rule + AD-7. |
| Port existence (Discovery, CRM, Email, AI, EventBus, WorkflowEngine) | **LANDED** | AD-7 / AD-10 / AD-11. |
| Port **operation surfaces** (discover/fetch/health, CRM upserts, Email send/thread, AI generate_structured/classify/cost, EventBus ack/DLQ, WorkflowEngine start/signal/wake/cancel/retry) | **PARTIAL** | Existence only; **ops not restated** (acceptable at initiative altitude if DOC-009 remains normative companion — flag as incomplete landing). |
| Idempotency from stable business action id | **LANDED** | AD-4 / AD-9 / conventions. |
| Explicit API/event versioning + breaking-change rule | **PARTIAL** | `/api/v1`, `schema_version` via event schema; DOC-009 breaking-change migration rule not restated. |

### DOC constraints that did not land (summary)

1. **DOC-002** — `ContactEnrichmentProvider` port.  
2. **DOC-002** — `ObjectStore` port + local/prod object storage for source snapshots.  
3. **DOC-002** — Explicit stateless workers rule.  
4. **DOC-002** — Architecture quality-attribute priority order.  
5. **DOC-005** — WorkflowEngine persisted state field set (§7).  
6. **DOC-005** — Replay must never repeat external side effects unless authorized.  
7. **DOC-009 / ADR-010** — AI Gateway ops including cost estimate/record (and structured-output / policy ownership).  
8. **DOC-009** — Full adapter method contracts (unless spine explicitly defers to DOC-009 as binding).

---

## 3. Contradictions (docs ↔ spine)

| # | Docs say | Spine says | Severity |
| --- | --- | --- | --- |
| **C1** | DOC-005 §3 initial events list order: research → signals → **score** → … → **contact.discovery** | AD-3 / AD-8: **CONTACT_RESEARCH before SCORING** (contactability Signals feed Scoring Profile) | **Blocking** — pipeline semantics conflict unless DOC-005 is treated as unordered catalog and updated. |
| **C2** | DOC-005 catalog is `company.*`-centric for research/score/qualify | Spine AD-2/Consistency: Assessment is aggregate of record; lifecycle events are `assessment.{state}` (+ keep company/crm catalog) | **Material** — dual emission model unresolved (who owns research/score events: Company vs Assessment). Additive claim is stated but not mapped. |
| **C3** | DOC-002 §9 lists ObjectStore + ContactEnrichmentProvider as required interfaces | Spine ports omit both with no Deferred row | **Material omission** (treated as didn’t-land; becomes contradiction if DOC-002 “required” is binding for V0.1 build substrate). |

No contradiction found between spine and ADR-001/008/009/011/012/013/016/017/019/021/022 decisions as written. ADR-013 Gmail choice vs AD-11 no-send is **compatible** (provider reserved; send deferred).

---

## 4. What landed cleanly (for balance)

- Hexagonal ports/adapters; agents → PlatformAgent → ports only.  
- Event vs WorkflowEngine separation; local outbox / prod Pub/Sub.  
- Assessment aggregate + orthogonal `crm_sync_status` + CrmSyncWorker.  
- Evidence-first chain; deterministic Opportunity Score; dual Confidence formula v1.  
- V0.1A assess path; V0.1B discovery hooks/stubs only.  
- No K8s; Twenty via adapter; EmailProvider no-send; SecretProvider / kill switch / MANUAL autonomy.  
- Stack/topology aligned with DOC-002 local + GCP baseline (minus object storage).

---

## 5. Verdict

### FAIL

**Why:** Accepted docs-pack constraints are incomplete or conflicting for a build substrate:

1. **Blocking contradiction C1** — DOC-005 event/pipeline ordering vs AD-3 contact-before-score.  
2. **ADR-010 incomplete** — Gateway ownership (esp. cost, structured output, policy, telemetry) not in spine.  
3. **DOC-002 required ports** ObjectStore + ContactEnrichmentProvider absent (no deferral note).  
4. **Unresolved Assessment vs company.* event ownership (C2)** and missing DOC-005 workflow-state / replay rules.

### Resolve-to-PASS checklist

- [ ] Amend DOC-005 catalog (or spine) so contact precedes score; document Assessment vs `company.*` event map.  
- [ ] Land ADR-010 Gateway responsibilities (and DOC-009 AI ops, including cost) in AD-7 / Stack.  
- [ ] Add ObjectStore + ContactEnrichmentProvider to ports (or Deferred with rationale).  
- [ ] Add DOC-005 §7 workflow state minimums + replay side-effect rule to AD-7 / conventions.  
- [ ] Optionally: workers-stateless + DOC-002 quality-attribute order.

---

## Sources read

- `_bmad-output/planning-artifacts/architecture/architecture-acquisition-platform-2026-08-15/ARCHITECTURE-SPINE.md`  
- `docs/adr/ADR-001`, `008`, `009`, `010`, `011`, `012`, `013`, `016`, `017`, `019`, `021`, `022`  
- `docs/docs/DOC-002-system-architecture.md`, `DOC-005-events-workflows.md`, `DOC-009-api-contracts.md`  
- Cross-check: `docs/schemas/domain-event.schema.json` (envelope by-reference)
