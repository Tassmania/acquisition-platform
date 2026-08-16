# Epic 2 Context: Assess a company and produce a reviewable intelligence package (V0.1A)

<!-- Compiled from planning artifacts. Edit freely. Regenerate with compile-epic-context if planning docs change. -->

## Goal

Camila can start an Assessment from a company domain under a Campaign via `acquisition assess --domain … --campaign …` and the same path through `POST /api/v1/assessments`, then receive a persisted package she can explain: Evidence → typed Signals → Opportunity Score and Assessment Confidence → Outreach Draft. CRM sync is attempted and retryable; failure does not invalidate the Assessment. No email is sent.

## Stories

- Story 2.1: Start an Assessment from a domain
- Story 2.2: Drive lifecycle, events, and traces
- Story 2.3: Research with Evidence and freshness
- Story 2.4: Extract typed Signals
- Story 2.5: Research contacts before scoring
- Story 2.6: Compute dual scores and Qualification
- Story 2.7: Draft outreach without sending
- Story 2.8: Retry, PARTIAL, and FAILED
- Story 2.9: Sync CRM independently and retry

## Requirements & Constraints

Start from a domain plus Campaign. Create or match a Company, persist an Assessment at `CREATED` with `campaign_id` + `campaign_version`, `tenant_id`, and `company_id`, and return `assessment_id` plus `lifecycle_state`. CLI and Control API share one ApplicationService. Clients may wait or poll until `READY_FOR_REVIEW | PARTIAL | FAILED`; create may return `202`. When intelligence completes, surface Opportunity Score, Assessment Confidence, `lifecycle_state`, and `crm_sync_status`.

Identity uses deterministic identifiers first (normalized domain, known registration ids), then confidence-based matching (default 0.92 until calibrated). Re-assessing a domain attaches a new Assessment to the same Company Digital Twin. Material Evidence, Observations, and Signals carry `observed_at`; `last_verified_at` and Campaign `stale_after` must be representable.

A completed package includes Company, Evidence, Observations, typed Signals, Opportunity Score plus contributing-Signal explanation, Assessment Confidence, Qualification, Contact Candidates if any, Outreach Draft, Execution Trace, and reproducibility metadata (Campaign/config and Scoring Profile versions, agent/prompt/model versions, Evidence refs, `confidence_formula_version`). Research uses only authorized public or user-provided sources. Do not invent company facts or a high-confidence qualified score from empty evidence.

Every Observation that supports a Scoring Profile Signal, an Outreach claim, or a Reviewer decision-relevant profile fact stores Evidence (source, timestamps, extractor/version, confidence, fingerprint or stable reference). Score the Assessment’s run-scoped set, not an independent twin projection.

Signals use exactly `TRUE | FALSE | UNKNOWN | LIKELY | UNLIKELY` plus optional `signal_confidence` ∈ [0,1] that does not replace the enum. Absence of evidence is `UNKNOWN`, never `FALSE`. Required research Signals without evidence still exist as `UNKNOWN`. Opportunity Score is 0–100, deterministic from the Scoring Profile; AI must not hide arithmetic. Thin evidence does not automatically force a low Opportunity Score — insufficiency is Assessment Confidence. Confidence v1 is `100 × (0.40·Coverage + 0.25·Certainty + 0.25·EvidenceStrength + 0.10·Freshness)`, clamped `[0,100]`. Coverage = required Signals ≠ UNKNOWN. Certainty = `1 − (material LIKELY∪UNLIKELY / material Signals)` (empty → 0). EvidenceStrength = material Observations with Evidence. Freshness = `1 − (stale material items / material items)` (no freshness policy → 1.0). v1 excludes LLM self-report. Identical inputs must reproduce the same Confidence. Qualification uses Campaign `qualification_threshold` and optional `minimum_assessment_confidence`; if unset, confidence is display/log only and does not block Qualification.

CONTACT_RESEARCH runs before SCORING. Contact Candidates require `source` and `verification_state`. Persona hypotheses without a named person are valid. Missing named contacts do not force `FAILED`; contactability may be `UNKNOWN`. Outreach Draft is stored in the Campaign language (Spanish for `auda-chile-21719`), personalized from observable Signals/Evidence, distinguishing fact vs inference vs recommendation where claims policy applies. Unsupported legal/compliance conclusions are prohibited. No send.

PARTIAL is useful intelligence with explicit gaps — never treat missing evidence as negative. FAILED is unrecoverable after retries and is not a scored package. Website unavailable with other reliable sources may continue as PARTIAL; web-only facts stay UNKNOWN. Insufficient evidence for major Signals → PARTIAL, those Signals UNKNOWN. Contact not found may still reach READY_FOR_REVIEW with a persona-level draft. Recoverable LLM/tool failures retry without corrupting Company identity or inventing scores; exhausted retries → FAILED, or PARTIAL when a trustworthy partial package exists.

CRM unavailability must not mark the Assessment FAILED and must not re-run research. After READY_FOR_REVIEW or PARTIAL, set `crm_sync_status` to `CRM_SYNC_PENDING` and request sync. FAILED or CANCELLED does not enqueue sync. Manual retry re-attempts sync without a new Assessment. Duplicate externally consequential actions must be zero. Every agent run writes Execution Trace (agent/version, model/provider, prompt/config version, correlation ID, status, estimated AI usage/cost when an LLM is used).

No Reviewer decision transitions. DiscoveryWorker stays a no-op stub. No email send.

## Technical Decisions

Assessment is the aggregate of record. Persist at least: `id`, `tenant_id`, `company_id`, `campaign_id` + `campaign_version`, `lifecycle_state`, `crm_sync_status`, `opportunity_score`, `assessment_confidence`, `confidence_formula_version`, `qualification`, `scoring_profile_id/version`, reproducibility metadata, and links to Evidence, Observations, Signals, Contact Candidates, Outreach Draft, and ExecutionTrace.

Only WorkflowEngine / AssessmentStateMachine mutates `lifecycle_state`. Workers and ApplicationServices request transitions. Workers mutate intelligence fields only through Assessment aggregate APIs. Happy path: `CREATED → RESEARCHING → RESEARCHED → CONTACT_RESEARCH → SCORING → SCORED → DRAFTING → READY_FOR_REVIEW`. Exception states: `PARTIAL | FAILED | CANCELLED`. `APPROVED | REJECTED | IRRELEVANT` are reserved for Epic 3. Accepted transitions emit domain events (`docs/schemas/domain-event.schema.json`) via Postgres outbox. Workers claim jobs with `FOR UPDATE SKIP LOCKED`. Contact-phase events precede score-phase events. `crm.sync.requested` only on READY_FOR_REVIEW or PARTIAL.

`crm_sync_status ∈ {CRM_SYNC_PENDING, CRM_SYNC_SUCCEEDED, CRM_SYNC_FAILED}` is orthogonal to lifecycle. Only CrmSyncWorker advances it, via CRMAdapter at `CRM_BASE_URL` (`http://localhost:3000`, Twenty `v2.31.1`). Transient failures use exponential backoff and honor retry-after; invalid/policy errors are not blindly retried. Idempotency key is `assessment_id` + sync operation, not a retry UUID. CRMAdapter owns the Twenty object/field/stage map — do not fork a second map. No writes to Auda product infra or host ports `5432`, `5433`, or `6379`.

Control plane (CLI + Control API, one ApplicationService) loads Campaigns, enqueues Assessments, and queries status — no provider SDKs. ScoringService is in-process domain code with no LLM. Agents call AIGateway only. Evidence chain: Source → Evidence → Observation → Signal → Opportunity Score → Qualification → Outreach Draft. ContactCandidate is the V0.1 write model; CRM sync reads those rows. Single logical `tenant_id`. Secrets only via SecretProvider. Autonomy remains MANUAL.

## UX & Interaction Patterns

CLI and Control API are the operator surface; Reviewer UI is Epic 3. Persist a package that stays inspectable: dual scores always paired; UNKNOWN means no evidence, not false; PARTIAL is reviewable with READY_FOR_REVIEW; FAILED is not a scored package; CRM_SYNC_FAILED does not mean Assessment FAILED. CLI completion prints both scores, lifecycle, and CRM sync status. Qualification is metadata, not a third hero score.

## Cross-Story Dependencies

Depends on Epic 1: isolated stack, Campaign `auda-chile-21719` (`id`/`version`, MANUAL), SecretProvider, and no send path. Pipeline: create/match → state machine + outbox + trace → research Evidence → typed Signals → CONTACT_RESEARCH → dual scores/Qualification → draft + wait/poll → PARTIAL/FAILED rules → independent CRM sync. Epic 3 reviews READY_FOR_REVIEW and PARTIAL — no ApprovalService here. Epic 4 will enqueue onto this same assess path; keep DiscoveryWorker a stub. Twenty at localhost:3000 is an external workstation dependency.
