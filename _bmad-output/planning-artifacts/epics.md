---
stepsCompleted:
  - step-01-validate-prerequisites
  - step-02-design-epics
  - step-03-create-stories
  - step-04-final-validation
inputDocuments:
  - _bmad-output/planning-artifacts/prds/prd-acquisition-platform-2026-08-15/prd.md
  - _bmad-output/planning-artifacts/prds/prd-acquisition-platform-2026-08-15/addendum.md
  - _bmad-output/planning-artifacts/architecture/architecture-acquisition-platform-2026-08-15/ARCHITECTURE-SPINE.md
  - _bmad-output/planning-artifacts/architecture/architecture-acquisition-platform-2026-08-15/.memlog.md
  - _bmad-output/planning-artifacts/ux-designs/ux-acquisition-platform-2026-08-15/DESIGN.md
  - _bmad-output/planning-artifacts/ux-designs/ux-acquisition-platform-2026-08-15/EXPERIENCE.md
bindingOverrides:
  - AD-17/ADR-023 local Docker: reuse Twenty v2.31.1 at localhost:3000; this repo may create only acquisition-platform/infra/docker (api, worker, Postgres host 5434); never touch Auda_Systems3 / compliance-* / ports 5432, 5433, 6379
  - UX override of EXPERIENCE.md [ASSUMPTION] line 70: do not implement a confidence alert at 70; "Needs more research" only if Campaign minimum_assessment_confidence is set, or from PARTIAL/UNKNOWN gaps; confidence is display/log only when the Campaign minimum is unset
  - If a re-run FAILS, keep Assessment Detail visible with FAILED + ExecutionTrace; no Failed inbox; do not drop the case
---

# acquisition-platform - Epic Breakdown

## Overview

This document provides the complete epic and story breakdown for acquisition-platform, decomposing the requirements from the PRD, UX Design if it exists, and Architecture requirements into implementable stories.

## Requirements Inventory

### Functional Requirements

FR-1: Campaign Administrator can create and version a Campaign in YAML with product/offer, geography, languages, ICP/exclusions, industries/size bands, personas, discovery sources, Scoring Profile, qualification threshold (and optional minimum Assessment Confidence), outreach templates/policies, follow-up policy, Autonomy Mode / action policies, daily/weekly limits, and status. V0.1A acceptance YAML subset: `id` + version; geography; language; Autonomy Mode = MANUAL; Scoring Profile id/version (or inline); qualification threshold; target personas; outreach language + messaging-policy reference (no-unsupported-legal-claims); optional `minimum_assessment_confidence` (unset = display/log only). Discovery source list required for V0.1B, optional empty in V0.1A. Assessment records Campaign id and config version used. Changing weights/personas/thresholds requires a new config version visible on subsequent Assessments. Out of V0.1: Campaign Admin UI; multi-tenant campaign isolation beyond single-operator files. (AD-14)

FR-2: Operator can start an Assessment for a company domain under a Campaign via CLI `acquisition assess --domain <domain> --campaign <id>` and API `POST /api/v1/assessments`, served by the same ApplicationService. Lifecycle states from PRD §5.2 / AD-3 are recorded. Completed intelligence package includes Company, Evidence, Observations, typed Signals, Opportunity Score + explanation, Assessment Confidence, Qualification, Contact Candidates (if any), Outreach Draft, Execution Trace, and decision-reproducibility metadata. Unreachable/invalid primary site must not invent a high-confidence qualified score from empty evidence. (AD-8)

FR-3: Platform accepts manual seed / domain input and creates or matches a Company. V0.1A acceptance does not require automated connectors. (AD-8)

FR-4: Platform normalizes and deduplicates Companies using deterministic identifiers first (normalized domain, known registration ids), then confidence-based matching. Re-assessing the same domain updates the same Digital Twin. Default confidence-match threshold 0.92 until calibrated (architecture assumption). (AD-8)

FR-5: Platform maintains an evolving Company Digital Twin across Assessments. Evidence, Observations, Contact Candidates, and derived Signals retain `observed_at` (required in V0.1); `last_verified_at` and/or `stale_after` (or Campaign-defined freshness policy) must be representable so stale intelligence can be detected and refreshed.

FR-6: Platform analyzes websites and authorized public information to produce structured Observations (business model, data intensity, geography, technologies, customer interaction, privacy/compliance signals, organizational characteristics). Assessment includes a company profile suitable for Sales Reviewer display. Research uses only public/authorized/user-provided/contractual sources.

FR-7: Every materially important Observation stores Evidence: source, timestamps (per FR-5), extractor/version, confidence, and content fingerprint or stable source reference. Materially important = supports a Scoring Profile Signal, supports a claim used in the Outreach Draft, or is shown on the Sales Reviewer company profile as a decision-relevant fact. 100% of materially important Observations have Evidence. Reviewer can navigate Score → Signal → Observation → Evidence → Source. (AD-6)

FR-8: Platform converts Observations into normalized Signals with typed value exactly `TRUE | FALSE | UNKNOWN | LIKELY | UNLIKELY` plus optional numeric `signal_confidence` ∈ [0,1] that does not replace the enum. Absence of evidence → UNKNOWN, never coerced to FALSE. Signals list value + confidence and supporting Observations/Evidence. Scoring Profile defines how UNKNOWN/LIKELY/UNLIKELY affect Opportunity Score and Assessment Confidence. (AD-5)

FR-9: Platform computes Opportunity Score (prospect attractiveness, 0–100 unless Campaign defines otherwise) via Scoring Profile over Signals; AI does not perform hidden score arithmetic. 100% of Opportunity Scores identify contributing Signals and Scoring Profile version. Thin evidence must not automatically force a low Opportunity Score solely because crawlers found little. (AD-5)

FR-9b: Platform computes and stores Assessment Confidence as a separate 0–100 dimension from Opportunity Score, using formula `assessment_confidence_v1` (AD-5): `AC = 100 × (0.40·Coverage + 0.25·Certainty + 0.25·EvidenceStrength + 0.10·Freshness)`, clamped to [0, 100], versioned with Scoring Profile / Campaign. v1 excludes LLM self-report. Re-running with identical Evidence/Signals/config yields the same Assessment Confidence. Reviewer UI and CLI summary show both scores. (AD-5)

FR-10: Platform marks Qualification using Campaign rules over Opportunity Score (`qualification_threshold`) and optionally `minimum_assessment_confidence`. If the Campaign minimum is unset, confidence is display/log only and does not block Qualification. Threshold/config changes alter Qualification on re-run without code change. (AD-5)

FR-11: Platform identifies likely buyer personas and, where legitimate sources allow, named decision makers / business contact points with source and verification state. Runs in CONTACT_RESEARCH before SCORING. Missing named contacts does not force FAILED; Signals reflect UNKNOWN/absence; Outreach Draft may be persona-level. V0.1 write model is Assessment-scoped ContactCandidate (AD-16).

FR-12: Platform produces a structured, evidence-backed personalized Outreach Draft in the Campaign language (Spanish for Auda Chile reference). Personalization references observable Signals/Evidence; unsupported legal/compliance conclusions prohibited. Distinguishes evidence-backed fact vs inference vs recommendation where claims policy applies. Not sent in V0.1. (AD-11)

FR-13: Platform synchronizes Company, people/Contact Candidates, activities, and opportunity/assessment state through a CRM adapter. Failure to synchronize must not invalidate an otherwise completed Assessment. CRM Sync Status (`CRM_SYNC_PENDING` | `CRM_SYNC_SUCCEEDED` | `CRM_SYNC_FAILED`) is independent and retryable without re-running research. Assessment may be READY_FOR_REVIEW with CRM_SYNC_FAILED or CRM_SYNC_PENDING. (AD-4, AD-9, AD-17)

FR-14: Sales Reviewer can view Company, profile, Opportunity Score, Assessment Confidence, explanations, typed Signals, Evidence, Contact Candidates, Outreach Draft, Lifecycle State, CRM Sync Status, and useful Execution Trace fields for Assessments in READY_FOR_REVIEW and PARTIAL, plus review terminals APPROVED / REJECTED / IRRELEVANT. Binding override: a re-run that FAILS keeps Assessment Detail visible with FAILED + ExecutionTrace (no Failed inbox; do not drop the case).

FR-15: Sales Reviewer can edit draft, approve, reject, mark company irrelevant, and re-run Assessment. Approval records the decision against the exact payload; V0.1 does not send email. Approval store includes requested action, payload/hash, reviewer, decision, edits, timestamp, policy/campaign version, agent/version, evidence references. Material post-approval payload change invalidates prior Approval. (AD-13, AD-11)

FR-16: Platform records Execution Trace for every agent run: agent version, model/provider, prompt/config version, correlation ID, status, estimated AI usage/cost; cost attribution by campaign/company/agent/model. 100% of agent executions carry these fields. (AD-7)

FR-17: Platform applies basic error/retry for recoverable failures without corrupting Company identity or inventing scores; exhausted retries → FAILED (or PARTIAL when partial package is trustworthy). Failed steps visible in Execution Trace; lifecycle state explicit.

FR-18: Platform records who/what caused each externally consequential action, model/tool use, policy result, Approval, event chain, and outcome. CRM Sync and future sends attributable via correlation ID. Duplicate external actions: 0 for idempotent externally consequential operations.

FR-19: Platform supports MANUAL | ASSISTED | AUTONOMOUS, action-specific policies, and emergency STOP AUTOMATED EXTERNAL ACTIONS. V0.1 operates in MANUAL; autonomous external actions disabled by default. Kill switch is testable even if ASSISTED/AUTONOMOUS unused. (AD-12)

FR-20: Most restrictive policy wins across Global → Tenant → Campaign → Action → Execution context. Untrusted external content cannot modify instructions, enable autonomy, select credentials, expand tools, bypass policy, or write externally. Secrets never in prompts, ordinary logs, or source control. (AD-12)

FR-24: After V0.1A acceptance (hard gate), V0.1 includes at least 2–3 authorized Chilean discovery connectors that automatically seed Companies into the Assessment pipeline for a Campaign. Discovery run produces Company seeds and enqueued Assessments without per-company manual domain entry. Connectors are allowlisted; terms/authorization verified before coding. Same assess pipeline as V0.1A. (AD-10)

FR-25: Each Assessment records sufficient version information and source references to reconstruct how Signals, Opportunity Score, Assessment Confidence, Qualification, and Outreach Draft were produced (Campaign/config version, Scoring Profile version, agent/prompt/model versions, Evidence references, confidence formula version). Not byte-identical LLM reproduction. (AD-6)

FR-21: Send approved email via provider abstraction — **DEFERRED** (model / EmailProvider port only; no send). (AD-11)

FR-22: Reply ingest/classify/escalate — **DEFERRED**.

FR-23: Durable follow-up execution — **DEFERRED** (config may exist).

FR-26: Large-scale continuous market crawling / hundreds of connectors / always-on coverage — **DEFERRED** past V0.1.

### NonFunctional Requirements

NFR-1: Evidence-first explainability — typed UNKNOWN-capable Signals; Score → Signal → Observation → Evidence → Source is navigable.

NFR-2: Dual scoring dimensions — Opportunity Score and Assessment Confidence are always stored and displayed separately; never collapsed into one number.

NFR-3: Decision reproducibility (FR-25) in addition to Execution Trace on 100% of completed Assessments (SM-4b).

NFR-4: Idempotent externally consequential actions; duplicate external actions = 0 (SM-5).

NFR-5: Replaceable providers behind platform interfaces (AI Gateway, CRM, Email, Discovery); agents never call provider SDKs directly.

NFR-6: Durable Assessment lifecycle state is distinct from CRM Sync Status; CRM failure must not transition lifecycle to FAILED.

NFR-7: Intelligence freshness — UTC ISO-8601 timestamps (`observed_at`, `last_verified_at`) on material twin data; Campaign `stale_after` representable.

NFR-8: Internationalization-ready Campaign language; Spanish first for Auda Chile Outreach Draft; Reviewer chrome is English.

NFR-9: Single-operator simplicity in V0.1; keep `tenant_id` on rows for future multi-tenant boundaries without building SaaS now.

NFR-10: Conservative AI and connector rate/cost controls via AIGateway + worker policies (beyond CRM retry-after).

NFR-11: Human-in-the-loop default; no unrestricted autonomous sales; Autonomy Mode = MANUAL in V0.1.

NFR-12: No unsupported legal/compliance conclusions in Outreach Drafts; unsupported material claims < 2% under human review (SM-6, assumption).

NFR-13: No dependence on unauthorized scraping of restricted platforms; discovery connectors allowlisted (ADR-018).

NFR-14: No agent→agent direct provider spaghetti with hidden LLM state. Path: Agent → Platform interfaces → Domain services / Events / Policies → Provider adapters.

NFR-15: Vertical slice (V0.1A) before platform abstraction and before V0.1B discovery; harden SDKs after ~10–20 materially different Chilean Assessments (assumption, not SLA).

NFR-16: ≥ 95% of Assessments for reachable, valid company websites reach READY_FOR_REVIEW or intentional PARTIAL — not FAILED (SM-1, assumption).

NFR-17: Evidence coverage 100% of materially important Observations (SM-2).

NFR-18: 100% of Opportunity Scores identify contributing Signals + Scoring Profile version (SM-3).

NFR-19: 100% of completed Assessments expose Assessment Confidence alongside Opportunity Score (SM-3b).

NFR-20: Traceability 100% of agent executions (SM-4).

NFR-21: Structured logs + trace ids correlated to `assessment_id` / `correlation_id`; full metrics/APM deferred beyond AI cost attribution.

NFR-22: WCAG 2.2 AA on the desktop Reviewer web surface; load-bearing contrast pairs and text-not-color-alone for Signal enums (see UX-DRs).

NFR-23: Domain events conform to `docs/schemas/domain-event.schema.json` with `additionalProperties: false`.

NFR-24: IDs prefer UUID v7 via `uuid6`/`uuid7` library on Python 3.13; opaque string IDs on API. Time is UTC ISO-8601.

NFR-25: Explicit V0.1 non-goals: Kubernetes, graph DB, Temporal product (port reserved), multi-tenant SaaS UX, visual workflow/agent designer, Campaign Admin UI, email send/replies/follow-up execution, large-scale continuous discovery.

### Additional Requirements

**Starter / greenfield seed (Epic 1 Story 1 impact):** Architecture specifies a custom monorepo structural seed (not a named third-party starter template). Create the repo layout from AD Structural Seed: `apps/control-api`, `apps/reviewer-web` (later), `agents/*`, `services/*`, `connectors/*`, `packages/*`, `configs/campaigns/`, `infra/docker/`, `tests/`. Separate Git monorepo from Auda product repos (AD-15 / ADR-002). Cursor CLI is the preferred operator/dev interface (ADR-020).

**Binding local Docker (AD-17 / ADR-023) — do not reopen:**
- Reuse already-running Twenty CRM `twentycrm/twenty:v2.31.1` at `http://localhost:3000`. Pin client/docs/adapter tests to v2.31.1; never float `latest`.
- This repo may create and manage only `acquisition-platform/infra/docker` services: `control-api`, `worker`, platform Postgres host port **5434:5432**.
- Never start a second Twenty, Twenty’s Postgres, or Twenty’s Redis in this repo’s Compose. Do not `docker compose` against `~/twenty` unless the operator explicitly asks.
- **Auda_Systems3 is off-limits.** Never start, stop, restart, exec, compose, migrate, or bind to Auda_Systems3 / `compliance-*` (`compliance-db-local`, `compliance-pgbouncer-local`, `compliance-redis-local`, host ports **5432 / 5433 / 6379**, or `Documents/Auda_Systems3/docker-compose.local.yml`).
- No platform Redis. Local EventBus = Postgres outbox + `FOR UPDATE SKIP LOCKED` (AD-7).
- `CRM_BASE_URL=http://localhost:3000`. Twenty is an external dependency.

**Paradigm and dependency rule (AD-1, AD-7):** Event-driven hexagonal (ports & adapters). `apps/agents → packages/agent-sdk → packages/domain|events`; `services/* → packages/domain + ports`; `connectors|adapters → ports implementations`. Never `agents → connectors` or `domain → provider SDKs`.

**Assessment aggregate (AD-2):** Persist Assessment with at least: `id`, `tenant_id`, `company_id`, `campaign_id` + `campaign_version`, `lifecycle_state`, `crm_sync_status`, `opportunity_score`, `assessment_confidence`, `confidence_formula_version`, `qualification`, `scoring_profile_id/version`, reproducibility metadata, and links to Evidence/Observations/Signals/Contacts/Draft/ExecutionTrace.

**Lifecycle state machine (AD-3):** Only WorkflowEngine / AssessmentStateMachine may mutate `lifecycle_state`. Canonical path: CREATED → RESEARCHING → RESEARCHED → CONTACT_RESEARCH → SCORING → SCORED → DRAFTING → READY_FOR_REVIEW → APPROVED | REJECTED | IRRELEVANT. Exception states: PARTIAL | FAILED | CANCELLED. CONTACT_RESEARCH before SCORING is mandatory. PARTIAL and READY_FOR_REVIEW both appear in the Sales Reviewer queue. Partial/failure outcomes follow PRD §5.2 table. Absence of evidence → Signal UNKNOWN.

**CRM sync orthogonal (AD-4, AD-9):** Completing intelligence may set sync to PENDING and emit `crm.sync.requested` only when lifecycle reaches READY_FOR_REVIEW or PARTIAL — not on FAILED/CANCELLED. CrmSyncWorker alone advances sync status. Retry uses stable business idempotency keys (`assessment_id` + sync operation). Transient failures: exponential backoff. Rate limits: honor retry-after. Invalid/policy errors: no blind retry. Exhausted/unknown: dead-letter + manual retry endpoint that does not re-run research. CRMAdapter owns the provisional Twenty object/field/stage map (versioned in `connectors/crm/twenty/`).

**Confidence formula v1 (AD-5):** Locked factor set and v1 weights 40/25/25/10 (weights remain assumption until Campaign Owner accepts before Scoring Profile freeze). If Campaign `minimum_assessment_confidence` is unset, confidence is display/log only.

**Evidence chain + run-scoped provenance (AD-6):** Source → Evidence → Observation → Signal → OpportunityScore → Qualification → OutreachDraft. Evidence/Observation/Signal rows used for a score are linked to `assessment_id`. Twin projections must not be scored independently of the Assessment’s run-scoped set.

**Execution planes (AD-7):** Control plane (Control API + CLI sharing one ApplicationService): authz, Campaign load, enqueue Assessment, query status, Approvals — no provider SDKs. WorkflowEngine V0.1 = persisted Postgres state machine. EventBus local = Postgres outbox + SKIP LOCKED; prod = GCP Pub/Sub. Workers mutate intelligence fields only through Assessment aggregate / domain service APIs. ScoringService is in-process, deterministic, no LLM. AIGateway is the sole LLM entry (structured-output validation, provider retries, model/prompt policy hooks, usage/cost telemetry). Required ports: AIGateway, CRMAdapter, EmailProvider, DiscoveryConnector, ContactEnrichmentProvider, EventBus, WorkflowEngine, SecretProvider, ObjectStore (local filesystem V0.1).

**V0.1B hooks without expanding V0.1A (AD-10):** In V0.1A shape only: Campaign `discovery_sources: []` allowed; DiscoveryJob entity + statuses; DiscoveryConnector port; reserved events `company.discovered`, `company.identity_resolved`; DiscoveryWorker no-op stub; repo dirs `services/discovery/`, `connectors/chile/` may exist empty. No connector implementations until V0.1A acceptance.

**Email (AD-11):** Implement EmailProvider interface; Gmail adapter may exist as dry-run/no-op. Domain models Communication/Draft. Sending is out of V0.1.

**Policy / secrets (AD-12):** Persist autonomy switch fields on Tenant/Campaign policy (all false / MANUAL in V0.1A except where CRM sync is explicitly attempted). Secrets via SecretProvider only.

**Approval (AD-13):** ApprovalService writes Approval rows only; WorkflowEngine alone transitions READY_FOR_REVIEW|PARTIAL → APPROVED|REJECTED|IRRELEVANT. Material payload change invalidates Approval (`valid=false`) and, if lifecycle was APPROVED, transitions back to READY_FOR_REVIEW. CRM sync of the intelligence package does not require Approval.

**Contact model (AD-16):** ContactCandidate is the V0.1 write model (source + verification_state required). Optional link to twin Person/ContactPoint when identity resolves. CRM sync and Approval payload hashes read ContactCandidates for the Assessment.

**Stack pins:** Python 3.13; PostgreSQL 18.x in `infra/docker/` host 5434:5432; Docker Compose CLI plugin; Twenty `v2.31.1` external; prod target GCP Cloud Run / Pub/Sub / Secret Manager / Cloud SQL (later). Naming: Python packages `snake_case`; events `dot.case`; ports `PascalCase` protocols. Lifecycle events `assessment.<lifecycle_phase>` plus `company.*` / `crm.*`. Contact events before score events for Assessment runs.

**Auda Chile reference Campaign (config layer, not platform core):** `configs/campaigns/auda-chile-21719.yaml` (or `configs/campaigns/auda-chile/`). Geography Chile; language Spanish; Autonomy MANUAL; provisional Opportunity Score threshold 75/100 (hypothesis). Outreach: readiness/diagnostic conversation — not legal accusation.

**Hard sequencing (approved):** Epic 1 isolated local platform + Campaign YAML → Epic 2 V0.1A assess slice → Epic 3 Reviewer UI → Epic 4 V0.1B discovery (gated on V0.1A acceptance) → later email/reply. Do not reopen settled PRD/architecture decisions.

### UX Design Requirements

UX-DR1: Implement design tokens from DESIGN.md in `apps/reviewer-web/` (system fonts; no named UI kit required): surfaces (`surface-base` #F4F5F7, `surface-raised` #FFFFFF, `surface-sunken` #ECEEF1), ink (`ink-primary` #1B1F24, `ink-secondary` #5C6570, `ink-disabled` #8B939C), border #D8DDE3, action #1F4B8F / action-foreground #FFFFFF / action-muted #E8EEF7, danger / warning / success / unknown / false / likely palettes, focus-ring #1F4B8F; typography roles title/body/label/meta/mono; spacing 4/8/12/16/24/32 plus gutter, page-margin, score-gap; rounded sm/md/lg/full.

UX-DR2: AppShell — 48px header showing product name “Reviewer”, read-only Campaign id, and local operator string. No nav to Campaign Admin. No Send. Background `{colors.surface-base}`. No login screen (shared local / single-user auth; reviewer identity = workstation operator string).

UX-DR3: Review Queue is the app-open surface. Default filter **Reviewable** = READY_FOR_REVIEW + PARTIAL only. Filter **Decided** = APPROVED / REJECTED / IRRELEVANT. Failed, cancelled, and in-progress Assessments are not in Reviewable. No other routes besides Review Queue, Assessment Detail, and ConfirmDialog overlay. Default sort: newest ready first.

UX-DR4: QueueRow — one Assessment: Company name (body semibold), domain (meta), compact DualScorePair, StatusPair, and either a PARTIAL gap one-liner or the first draft line. Entire row is the hit target. Click / Enter opens Assessment Detail.

UX-DR5: DualScorePair — two equal sibling columns for Opportunity Score and Assessment Confidence. Numerals in mono + ink-primary; labels in label + ink-secondary. Optional muted track uses surface-sunken fill only — no semantic bar color. Always render both; never collapse. Compact (queue) hides ScoreExplanation; full (detail) shows it. Scores use ink, never green/red “go/no-go” coloring.

UX-DR6: ScoreExplanation — contributing Signals + Scoring Profile version under DualScorePair on Assessment Detail. Does not re-rank or hide UNKNOWN contributors. Clicking a contributing Signal scrolls to that SignalRow.

UX-DR7: SignalRow — name, typed value chip (enum string required), optional `signal_confidence`. Chip colors: TRUE → success/success-muted; FALSE → false/false-muted; UNKNOWN → unknown/unknown-muted; LIKELY → likely/likely-muted; UNLIKELY → warning-foreground/warning-muted. UNKNOWN copy: “no evidence, not false.” Must not style UNKNOWN like FALSE or use danger/red X. Click expands EvidenceChain for that Signal.

UX-DR8: EvidenceChain — nested navigation Score → Signal → Observation → Evidence → Source. Source is an action-colored text link that opens in a new tab; if the source cannot be opened, stay on Detail with meta “Source could not be opened” and keep Evidence text. Show `observed_at` / `last_verified_at`. Stale vs Campaign `stale_after` gets a warning-muted marker, not a red badge or deletion.

UX-DR9: CompanyProfile — Company name as title; domain and identifiers in meta; decision-relevant FR-6 facts as a body definition list. Facts shown here are materially important Observations and must be expandable to Evidence.

UX-DR10: ContactCandidateRow — persona and/or named person, `source`, `verification_state` in meta. Empty named-person is valid (not an error color). No contact-level suppress / do-not-contact verb in V0.1. Empty state copy: “No named Contact Candidates. Draft may be persona-level.”

UX-DR11: OutreachDraftEditor — bordered textarea; header “Outreach Draft” + “Not sent”; Campaign-language body (Spanish for `auda-chile-21719`) stays body typeface. Always editable on READY_FOR_REVIEW, PARTIAL, and after Approval invalidation. No send icon. Dirty state enables Approve against the edited payload. Empty/persona placeholder: “Persona-level draft — edit before approve.” UI does not auto-rewrite legal/compliance claims.

UX-DR12: StatusPair — two independent badges using stored enum strings: `lifecycle_state` and `crm_sync_status`. Lifecycle colors: READY_FOR_REVIEW → success-muted; PARTIAL → warning-muted; APPROVED → action-muted; REJECTED / IRRELEVANT → surface-sunken; in-progress → surface-sunken. CRM colors: CRM_SYNC_SUCCEEDED → success-muted; CRM_SYNC_PENDING → surface-sunken; CRM_SYNC_FAILED → warning-muted (warning, not danger). CRM_SYNC_FAILED must not restyle the Assessment as FAILED.

UX-DR13: ActionBar — sticky footer of Assessment Detail. Visible: Edit draft, Approve (action fill; no ConfirmDialog), Reject, Mark company irrelevant (danger text), Re-run Assessment. Secondary: Retry CRM sync only when CRM_SYNC_FAILED (outline, ink-primary). Hidden: Send. Disabled while lifecycle is in-progress after re-run (except a link back to Review Queue). Approve disabled when draft is empty. Reject / Irrelevant / Re-run require ConfirmDialog.

UX-DR14: ConfirmDialog — title + one consequence sentence + confirm/cancel. One level deep. Esc / Cancel dismisses and returns focus to the invoking ActionBar control. `role="dialog"`. Raised bordered surface with 40% ink scrim; no glow/shadow card.

UX-DR15: AssessmentAlert — full-width warning-muted callout; never danger. Shows: (a) “Needs more research” only when Campaign `minimum_assessment_confidence` is set and Opportunity Score ≥ `qualification_threshold` while Assessment Confidence < that minimum — **do not implement a hardcoded alert at 70** (binding override of EXPERIENCE.md line-70 assumption); (b) PARTIAL explicit gap list; (c) invalidated Approval (“prior Approval is no longer valid”); (d) CRM sync failed (“CRM sync failed. Assessment is still reviewable.”). When Campaign minimum is unset, confidence is display/log only (DualScorePair + ExecutionTrace); PARTIAL/UNKNOWN gaps may still produce “Needs more research” from those gaps, not from a 70 threshold.

UX-DR16: ExecutionTrace — collapsed by default. Useful fields only: agent version, model/provider, prompt/config version, correlation ID, status, estimated AI usage/cost, Campaign id/version, Scoring Profile version, `confidence_formula_version`, Qualification. Failed steps listed when present. Not a raw event dump. Mono for IDs and versions.

UX-DR17: Assessment Detail 2-column layout on ≥1280px (left: Company + scores + Signals + Evidence; right: contacts + Outreach Draft + ActionBar). 768–1279px: columns stack; ActionBar sticky to viewport bottom; DualScorePair stays side-by-side. <768px usable but not a design target. Max content width 1280px, centered. No drop shadows as hierarchy; raised surfaces = surface-raised + 1px border.

UX-DR18: Queue/detail state patterns: cold-load skeleton QueueRows (6); empty Reviewable “No Assessments ready for review” (optional one-line that assessments are created from CLI/API; no Campaign Admin CTA); empty Decided “No decided Assessments”; Control API unreachable banner “Cannot reach the API” (last known rows if cached; otherwise empty + retry; no invented Assessments); Approval write failure toast/banner “Could not record Approval” with editor contents retained; re-run enqueue failure stays on Detail with existing package and banner “Could not re-run.”

UX-DR19: Review terminals and invalidation: APPROVED / REJECTED / IRRELEVANT reachable via Decided; ActionBar Re-run available; Approve/Reject/Irrelevant disabled unless a material edit invalidates Approval. Material draft edit after APPROVED returns lifecycle to READY_FOR_REVIEW, sets Approval `valid=false`, shows AssessmentAlert, re-enables ActionBar. Still no send.

UX-DR20: Re-run in progress shows RESEARCHING (or later in-progress state) on Detail; ActionBar disabled except back-to-queue; no fabricated scores. **Binding override:** if the re-run FAILS, keep Assessment Detail visible with FAILED + ExecutionTrace. No Failed inbox. Do not drop the case from the operator’s view.

UX-DR21: Keyboard: `j`/`k` move selection in Review Queue; `/` focuses queue filter; `e` focuses OutreachDraftEditor; Esc closes ConfirmDialog, or from Detail with no dialog returns to Review Queue. ActionBar buttons always visible at ≥1280px (sticky). No hover-only actions. Banned: Send / share-to-email, Campaign Admin entry points, drag-and-drop ranking, infinite scroll (page the queue), collapsing DualScorePair, treating UNKNOWN as toggleable FALSE, contact-level DNC.

UX-DR22: Accessibility floor — WCAG 2.2 AA desktop web. Contrast pairs: ink-primary on surface-raised; action-foreground on action; warning-foreground on warning-muted; unknown vs false distinguishable by enum text, not color alone. QueueRow and ActionBar are named buttons/links, not clickable divs. DualScorePair announces “Opportunity Score {n}. Assessment Confidence {n}.” StatusPair announces both dimensions. SignalRow announces name, enum, confidence if present. Focus ring `{colors.focus-ring}` on all interactive elements. Tab order: header → filter → queue/detail content → ActionBar. Reduce Motion: skip expand animations; EvidenceChain and ExecutionTrace toggle instantly. Target size ≥ 24px on dense rows; ActionBar buttons ≥ 32px.

UX-DR23: Voice/microcopy (English chrome): “Review queue”; “Needs more research” (not “Low score” when confidence is the weak dimension); “Approve records the decision. Email is not sent.”; “PARTIAL — useful intelligence, material gaps.”; “UNKNOWN — no evidence, not false.”; “CRM sync failed. Assessment is still reviewable.”; “Retry CRM sync” (not “Re-run assessment to fix CRM”). Lifecycle and CRM enums as stored. Qualification is shown inside ExecutionTrace only — not a third score.

UX-DR24: Visual don’ts: no gradients, brand illustrations, marketing hero, Campaign Admin chrome, Send button/paper-plane, coloring Opportunity Score green/red, treating CRM_SYNC_FAILED as Assessment FAILED, decorative pills on scores.

### FR Coverage Map

FR-1: Epic 1 — Versioned Campaign YAML (V0.1A acceptance subset; AD-14)
FR-19: Epic 1 — Autonomy modes + kill switch modeled; MANUAL default
FR-20: Epic 1 — Policy hierarchy + secrets never in prompts/logs/source
FR-2: Epic 2 — CLI/API `assess_company` on one ApplicationService
FR-3: Epic 2 — Manual domain seed creates/matches Company
FR-4: Epic 2 — Identity resolution; same Digital Twin on re-assess
FR-5: Epic 2 — Digital Twin freshness timestamps
FR-6: Epic 2 — Company intelligence from authorized public sources
FR-7: Epic 2 — Evidence on 100% of materially important Observations
FR-8: Epic 2 — Typed Signals; UNKNOWN ≠ FALSE
FR-9: Epic 2 — Deterministic Opportunity Score + explanation
FR-9b: Epic 2 — Assessment Confidence v1 (AD-5); display/log if Campaign minimum unset
FR-10: Epic 2 — Qualification from Campaign rules
FR-11: Epic 2 — CONTACT_RESEARCH before SCORING; ContactCandidate write model
FR-12: Epic 2 — Evidence-backed Outreach Draft; no send
FR-13: Epic 2 — Retryable CRM sync orthogonal to lifecycle
FR-16: Epic 2 — Execution Trace + AI cost on 100% of agent runs
FR-17: Epic 2 — Retry; exhausted → FAILED or trustworthy PARTIAL
FR-18: Epic 2 — Audit of consequential actions; 0 duplicate externals
FR-25: Epic 2 — Decision-path reproducibility metadata
FR-14: Epic 3 — Sales Reviewer views Assessment package
FR-15: Epic 3 — Approve / Reject / Irrelevant / Re-run; no send
FR-24: Epic 4 — 2–3 authorized Chilean discovery connectors (hard gate after V0.1A)
FR-21: Deferred — email send (EmailProvider port only)
FR-22: Deferred — reply ingest/classify/escalate
FR-23: Deferred — durable follow-up execution
FR-26: Deferred — large-scale continuous discovery

## Epic List

### Epic 1: Run a versioned Campaign on an isolated local platform
Elena can encode Auda Chile policy in versioned YAML. Camila can run this repo’s local stack (Control API, worker, Postgres on host 5434) against external Twenty v2.31.1 at localhost:3000 — without touching Auda_Systems3 / compliance-* / ports 5432, 5433, 6379.
**FRs covered:** FR-1, FR-19, FR-20

### Epic 2: Assess a company and produce a reviewable intelligence package (V0.1A)
Camila can run `acquisition assess --domain … --campaign …` (and the same via `POST /api/v1/assessments`) and get a persisted Assessment she can explain: evidence → typed Signals → Opportunity Score and Assessment Confidence → draft. CRM sync is attempted and retryable; failure does not invalidate the Assessment. No email send.
**FRs covered:** FR-2, FR-3, FR-4, FR-5, FR-6, FR-7, FR-8, FR-9, FR-9b, FR-10, FR-11, FR-12, FR-13, FR-16, FR-17, FR-18, FR-25

### Epic 3: Review and decide on Assessments without sending email (V0.1A UI)
Rodrigo works Reviewable (READY_FOR_REVIEW + PARTIAL), inspects the package, and records Approve / Reject / Irrelevant / Re-run. Approve does not send. If a re-run FAILS, Assessment Detail stays visible with FAILED + ExecutionTrace (no Failed inbox).
**FRs covered:** FR-14, FR-15

### Epic 4: Discover Chilean companies and seed the assessment queue (V0.1B)
After V0.1A acceptance, Camila runs 2–3 authorized Chilean connectors and new Companies appear as Assessments on the same Epic 2 path — no per-company domain typing.
**FRs covered:** FR-24

## Epic 1: Run a versioned Campaign on an isolated local platform

Elena can encode Auda Chile policy in versioned YAML. Camila can run this repo’s local stack (Control API, worker, Postgres on host 5434) against external Twenty v2.31.1 at localhost:3000 — without touching Auda_Systems3 / compliance-* / ports 5432, 5433, 6379.

### Story 1.1: Start the isolated local platform

As a Platform Engineer,
I want this repository’s Compose stack to run only Control API, worker, and Postgres on host port 5434, using the already-running Twenty at localhost:3000,
So that I can operate the platform on this workstation without touching Auda product Docker or starting a second CRM.

**Acceptance Criteria:**

**Given** a checkout of this repository
**When** I start Compose from `acquisition-platform/infra/docker/`
**Then** only `control-api`, `worker`, and `postgres` are defined and started
**And** platform Postgres is reachable on `localhost:5434`, which maps to container port `5432` (Compose `5434:5432`)
**And** the Compose file does not define `twenty`, Twenty’s Postgres, Twenty’s Redis, or any platform Redis
**And** `CRM_BASE_URL` defaults to `http://localhost:3000`
**And** docs/adapter notes pin Twenty to `twentycrm/twenty:v2.31.1` and never `latest` (AD-17, ADR-023)
**And** `control-api` and `worker` may be stubs in this story, but each exposes a health endpoint so “started” is testable
**And** this story does not implement assess, CRM writes, or a Campaign loader

**Given** this repository’s Compose and scripts
**When** I inspect published host ports and service names
**Then** they do not bind or use host ports `5432`, `5433`, or `6379`
**And** no script starts, stops, restarts, execs, composes, or migrates Auda_Systems3 / `compliance-*` / `Documents/Auda_Systems3/docker-compose.local.yml`
**And** this repo does not `docker compose` against `~/twenty` unless the operator explicitly asks (AD-17)

### Story 1.2: Seed the monorepo and CI baseline

As a Platform Engineer,
I want the approved monorepo layout, package boundaries, and a CI check that enforces Docker isolation,
So that later assessment work lands in the right packages and cannot couple to Auda product infrastructure.

**Acceptance Criteria:**

**Given** Story 1.1’s `infra/docker/`
**When** I inspect the repository root
**Then** the architecture structural seed exists: `apps/control-api/`, `apps/reviewer-web/` (placeholder), `agents/`, `services/assessment/`, `services/scoring/`, `services/crm-sync/`, `services/discovery/`, `services/policy/`, `connectors/chile/`, `connectors/web/`, `connectors/crm/twenty/`, `connectors/email/gmail/`, `packages/agent-sdk/`, `packages/domain/`, `packages/events/`, `packages/ai-gateway/`, `packages/observability/`, `configs/campaigns/`, `tests/` (AD-15)
**And** empty package directories are enough — this story does not create Assessment or Company schema
**And** `services/discovery/` and `connectors/chile/` may be empty stubs (AD-10) — no Chilean connector implementations
**And** Python baseline is 3.13
**And** `acquisition --help` runs and is CLI-only for this story (no assess subcommand yet) (ADR-020)

**Given** a pull request
**When** CI runs
**Then** a baseline job succeeds (install + unit-test placeholder)
**And** a guard fails the build if Compose or infra scripts reference Auda_Systems3, `compliance-*`, host ports `5432`/`5433`/`6379`, or start Twenty/Redis in this repo (AD-17)
**And** documented dependency rule is present: never `agents → connectors` or `domain → provider SDKs` (AD-7)

### Story 1.3: Version a Campaign in YAML

As a Campaign Administrator,
I want to create and version a Campaign in YAML with the V0.1A required subset,
So that later assessments record which config version produced their scores and I can change policy without a Campaign Admin UI.

**Acceptance Criteria:**

**Given** Story 1.2’s `configs/campaigns/`
**When** I load `auda-chile-21719` (path under `configs/campaigns/`)
**Then** the file includes: `id` + version; geography; language; Autonomy Mode = `MANUAL`; Scoring Profile id/version (or inline); qualification threshold; target personas; outreach language + messaging-policy reference (no-unsupported-legal-claims) (FR-1, AD-14)
**And** `minimum_assessment_confidence` is optional; if unset, the loaded model treats confidence as display/log only (FR-10, AD-5)
**And** `discovery_sources` may be empty (AD-10)
**And** extra unknown fields are ignored safely
**And** there is no Campaign Admin UI

**Given** a Campaign YAML missing a required V0.1A field
**When** the Campaign loader validates it
**Then** load fails with a field-level error
**And** no Assessment is created (Assessment pipeline is out of this story)

**Given** a valid Campaign at version `N`
**When** I change weights, personas, or thresholds
**Then** a new config `version` is required (loader rejects an in-place semantic change that keeps the same version)
**And** the loaded Campaign exposes `id` + `version` for later Assessment attribution (FR-1)

### Story 1.4: Enforce MANUAL policy, kill switch, and secrets

As a Platform Engineer,
I want MANUAL autonomy, a testable kill switch, most-restrictive policy wins, and secrets only via SecretProvider,
So that V0.1 cannot send email or leak credentials, and untrusted web content cannot enable autonomy.

**Acceptance Criteria:**

**Given** the Auda Chile Campaign from Story 1.3
**When** I inspect autonomy and action policy
**Then** Autonomy Mode is `MANUAL`
**And** `auto_send_email`, `auto_follow_up`, `auto_advance_pipeline` are false
**And** `global_autonomy_enabled` and `campaign_autonomy_enabled` are false
**And** CRM sync may still be attempted later as an explicit side effect (FR-19, AD-12)
**And** kill switch **STOP AUTOMATED EXTERNAL ACTIONS** is testable and, when engaged, blocks automated external actions (FR-19)

**Given** conflicting policy at Global, Tenant, Campaign, Action, and Execution context
**When** PolicyEngine evaluates an action
**Then** the most restrictive result wins (FR-20, AD-12)
**And** Tenant is reserved; V0.1 uses a single logical `tenant_id` (NFR-9)

**Given** a secret stored via SecretProvider
**When** a prompt/log fixture runs
**Then** the secret does not appear in prompts, ordinary logs, or source control (FR-20)
**And** agents/control plane do not read env secrets except through SecretProvider

**Given** untrusted website-like content that tries to change instructions, enable autonomy, select credentials, expand tools, or write externally
**When** PolicyEngine / prompt-injection boundary is exercised
**Then** no External Action is authorized and autonomy flags do not change (FR-20)
**And** no email send path exists (AD-11; FR-21 remains deferred)

## Epic 2: Assess a company and produce a reviewable intelligence package (V0.1A)

Camila can run `acquisition assess --domain … --campaign …` (and the same via `POST /api/v1/assessments`) and get a persisted Assessment she can explain: evidence → typed Signals → Opportunity Score and Assessment Confidence → draft. CRM sync is attempted and retryable; failure does not invalidate the Assessment. No email send.

### Story 2.1: Start an Assessment from a domain

As a Platform Engineer,
I want to start an Assessment for a company domain under a Campaign from the CLI and the Control API,
So that the same ApplicationService creates or matches a Company and records a durable Assessment.

**Acceptance Criteria:**

**Given** Campaign `auda-chile-21719` from Story 1.3 and the local stack from Story 1.1
**When** I run `acquisition assess --domain example.cl --campaign auda-chile-21719`
**Then** a Company is created or matched from the domain (FR-3)
**And** an Assessment is persisted at `CREATED` with `campaign_id` + `campaign_version`, `tenant_id`, and `company_id` (FR-2, AD-2)
**And** the CLI prints `assessment_id` and `lifecycle_state`
**And** this story does not run research, scoring, draft, or CRM writes

**Given** the same ApplicationService
**When** I `POST /api/v1/assessments` with the same domain and campaign
**Then** the result is the same create/match behavior as the CLI (FR-2, AD-8)

**Given** an existing Company for a normalized domain
**When** I assess that domain again
**Then** a new Assessment attaches to the same Company Digital Twin (FR-4)
**And** identity uses deterministic identifiers first (normalized domain, known registration ids), then confidence-based matching (default threshold 0.92 until calibrated)

### Story 2.2: Drive lifecycle, events, and traces

As a Platform Engineer,
I want only the WorkflowEngine to advance Assessment lifecycle, with events and an ExecutionTrace skeleton,
So that workers cannot ad-hoc update state and later stages have a place to record what ran.

**Acceptance Criteria:**

**Given** an Assessment in `CREATED` from Story 2.1
**When** the ApplicationService requests the next step
**Then** only WorkflowEngine / AssessmentStateMachine mutates `lifecycle_state` (AD-3)
**And** this story implements the state machine through `READY_FOR_REVIEW | PARTIAL | FAILED | CANCELLED`
**And** the implemented happy path is `CREATED → RESEARCHING → RESEARCHED → CONTACT_RESEARCH → SCORING → SCORED → DRAFTING → READY_FOR_REVIEW`
**And** exception states `PARTIAL | FAILED | CANCELLED` are implemented
**And** `CONTACT_RESEARCH` is defined before `SCORING`
**And** `APPROVED | REJECTED | IRRELEVANT` are reserved for Epic 3 — this story does not build ApprovalService or review transitions
**And** workers and ApplicationServices request transitions; they never `UPDATE assessments SET lifecycle_state` directly

**Given** a lifecycle transition
**When** it is accepted
**Then** a domain event conforming to `docs/schemas/domain-event.schema.json` is written via Postgres outbox
**And** workers claim jobs with `FOR UPDATE SKIP LOCKED` (AD-7)
**And** an ExecutionTrace skeleton row is created for the attempt (agent/version, status, correlation ID at minimum) (FR-16)
**And** `crm.sync.requested` is not emitted in this story
**And** DiscoveryWorker remains a no-op stub (AD-10)

### Story 2.3: Research with Evidence and freshness

As a Platform Engineer,
I want research to produce structured Observations backed by Evidence with freshness timestamps,
So that later scores and the Reviewer can navigate claim → source without invented facts.

**Acceptance Criteria:**

**Given** an Assessment in `RESEARCHING`
**When** the research worker runs against authorized public / user-provided sources
**Then** Observations suitable for a company profile are stored (business model, data intensity, geography, technologies, customer interaction, privacy/compliance, organizational characteristics as available) (FR-6)
**And** every materially important Observation has Evidence: source, `observed_at`, extractor/version, confidence, fingerprint or stable reference (FR-7, AD-6)
**And** `last_verified_at` and Campaign `stale_after` are representable (FR-5)
**And** Evidence/Observations are linked to `assessment_id` (run-scoped)
**And** the agent run writes ExecutionTrace fields including estimated AI usage/cost when an LLM is used (FR-16)
**And** research uses AIGateway only — no provider SDK from the agent (AD-7)

**Given** an unreachable or invalid primary website
**When** research completes
**Then** the worker does not invent company facts to fill gaps
**And** the Assessment may request `PARTIAL` or continue using other authorized sources
**And** this story does not own the full PRD §5.2 table, retry exhaustion, or `FAILED` rules (Story 2.8)
**And** CRM unavailability must not be implemented as Assessment `FAILED` (FR-13)

### Story 2.4: Extract typed Signals

As a Platform Engineer,
I want Observations converted to typed research Signals,
So that scoring can later treat missing evidence as UNKNOWN rather than FALSE.

**Acceptance Criteria:**

**Given** run-scoped Observations from Story 2.3
**When** signal extraction runs
**Then** each research Signal has value exactly `TRUE | FALSE | UNKNOWN | LIKELY | UNLIKELY` plus optional `signal_confidence` ∈ [0,1] that does not replace the enum (FR-8, AD-5)
**And** absence of evidence yields `UNKNOWN`, never coerced to `FALSE`
**And** each Signal links to supporting Observations/Evidence and `assessment_id`
**And** Scoring Profile–required research Signals that lack evidence are present as `UNKNOWN`
**And** this story does not compute Opportunity Score, Assessment Confidence, or Qualification
**And** this story does not produce contactability Signals (Story 2.5)
**And** ExecutionTrace is written for the agent run (FR-16)

### Story 2.5: Research contacts before scoring

As a Platform Engineer,
I want CONTACT_RESEARCH to produce Contact Candidates and contactability Signals before scoring,
So that the Scoring Profile can use persona/contactability without inventing named people.

**Acceptance Criteria:**

**Given** an Assessment that has reached `RESEARCHED`
**When** the contact-research worker runs
**Then** WorkflowEngine is in `CONTACT_RESEARCH` before any `SCORING` transition (FR-11, AD-3)
**And** Assessment-scoped `ContactCandidate` rows include `source` and `verification_state` (AD-16)
**And** persona hypotheses without a named person are valid
**And** missing named contacts do not force `FAILED`; contactability may be `UNKNOWN`
**And** this story may add or update contactability Signals on the same run-scoped set
**And** this story does not compute Opportunity Score, Assessment Confidence, or Qualification
**And** ExecutionTrace is written (FR-16)

### Story 2.6: Compute dual scores and Qualification

As a Platform Engineer,
I want deterministic Opportunity Score and Assessment Confidence, then Qualification,
So that Camila can see attractiveness and evidence sufficiency as separate numbers.

**Acceptance Criteria:**

**Given** the combined run-scoped Signal set after CONTACT_RESEARCH (research Signals from Story 2.4 plus contactability Signals from Story 2.5) and the Campaign Scoring Profile
**When** ScoringService computes scores
**Then** scoring runs only after CONTACT_RESEARCH
**And** Opportunity Score is 0–100, deterministic, with contributing Signals and Scoring Profile version — AI does not hide arithmetic (FR-9, AD-5)
**And** Assessment Confidence uses `assessment_confidence_v1`: `100 × (0.40·Coverage + 0.25·Certainty + 0.25·EvidenceStrength + 0.10·Freshness)`, clamped `[0,100]`, stored with `confidence_formula_version` (FR-9b)
**And** v1 does not use LLM self-report
**And** thin evidence does not automatically force a low Opportunity Score solely because little was found
**And** re-running with identical Evidence/Signals/config yields the same Assessment Confidence

**Given** Campaign `qualification_threshold` and optional `minimum_assessment_confidence`
**When** Qualification is marked
**Then** threshold/config changes alter Qualification on re-run without code change (FR-10)
**And** if `minimum_assessment_confidence` is unset, confidence is display/log only and does not block Qualification (AD-5; binding override)
**And** ScoringService is in-process domain code with no LLM (AD-7)

### Story 2.7: Draft outreach without sending

As a Platform Engineer,
I want an evidence-backed Outreach Draft in the Campaign language, plus a wait/poll assess result,
So that a human can review a message that was not sent and Camila can see dual scores when intelligence completes.

**Acceptance Criteria:**

**Given** an Assessment that has reached `SCORED` (or `PARTIAL` with enough package to draft)
**When** the outreach worker runs
**Then** an Outreach Draft is stored in the Campaign language (Spanish for `auda-chile-21719`) (FR-12)
**And** personalization references observable Signals/Evidence
**And** unsupported legal/compliance conclusions are prohibited; fact vs inference vs recommendation is distinguished where claims policy applies
**And** `EmailProvider` may exist as dry-run/no-op; no provider send occurs (AD-11, FR-21 deferred)
**And** WorkflowEngine may transition to `READY_FOR_REVIEW` or remain `PARTIAL` with explicit gaps
**And** the Assessment records Campaign/config version, Scoring Profile version, agent/prompt/model versions, Evidence refs, and `confidence_formula_version` (FR-25, AD-6)
**And** ExecutionTrace is written including estimated AI usage/cost (FR-16)

**Given** an in-flight Assessment
**When** I run `acquisition assess` (or `GET /api/v1/assessments/{id}`)
**Then** the client can wait/poll until `READY_FOR_REVIEW | PARTIAL | FAILED`
**And** it then prints Opportunity Score, Assessment Confidence, `lifecycle_state`, and `crm_sync_status` (FR-9b)
**And** `POST /api/v1/assessments` may return `202` + `assessment_id` without waiting for completion

### Story 2.8: Retry, PARTIAL, and FAILED

As a Platform Engineer,
I want recoverable failures retried and terminal intelligence to be PARTIAL or FAILED by the PRD rules,
So that empty evidence cannot become a fake qualified score and operators can see what broke.

**Acceptance Criteria:**

**Given** a recoverable LLM/tool failure
**When** the worker retries per policy
**Then** Company identity is not corrupted and no score is invented (FR-17)
**And** exhausted retries request `FAILED` (or `PARTIAL` when a trustworthy partial package exists)
**And** failed steps are visible on ExecutionTrace; `lifecycle_state` is explicit

**Given** the PRD §5.2 situations (this story owns the full table)
**When** each occurs
**Then** website unavailable with other reliable sources may continue as `PARTIAL`; web-only facts are `UNKNOWN`
**And** insufficient evidence for major Signals → `PARTIAL`; major Signals `UNKNOWN`; not FALSE
**And** contact not found may still reach `READY_FOR_REVIEW` with persona-level draft
**And** an unreachable/invalid site never yields a high-confidence qualified score from empty evidence (FR-2)
**And** CRM unavailability must not be implemented as Assessment `FAILED` (owned by Story 2.9)

### Story 2.9: Sync CRM independently and retry

As a Platform Engineer,
I want CRM sync attempted after reviewable intelligence, retryable without re-research,
So that Twenty can be down without invalidating the Assessment.

**Acceptance Criteria:**

**Given** an Assessment that reached `READY_FOR_REVIEW` or `PARTIAL`
**When** WorkflowEngine accepts that transition
**Then** `crm_sync_status` is set `CRM_SYNC_PENDING` and `crm.sync.requested` is emitted (FR-13, AD-4)
**And** `FAILED` or `CANCELLED` does not enqueue CRM sync (AD-8)

**Given** `crm.sync.requested`
**When** CrmSyncWorker runs
**Then** it calls `CRMAdapter` at `CRM_BASE_URL` (`http://localhost:3000`, Twenty `v2.31.1`) (AD-9, AD-17)
**And** only CrmSyncWorker advances `crm_sync_status` to `CRM_SYNC_SUCCEEDED` or `CRM_SYNC_FAILED`
**And** transient failures use exponential backoff; retry-after is honored; invalid/policy errors are not blindly retried
**And** idempotency key is `assessment_id` + sync operation (not a retry UUID) (FR-18)
**And** CRMAdapter owns the Twenty object/field/stage map under `connectors/crm/twenty/`
**And** CRM failure does not transition `lifecycle_state` to `FAILED` and does not re-run research
**And** no writes target Auda_Systems3 / `compliance-*` / host ports `5432`, `5433`, or `6379` (AD-17)

**Given** `CRM_SYNC_FAILED`
**When** I call the manual retry endpoint
**Then** sync is re-attempted without a new Assessment or research run (FR-13)
**And** the adapter talks only to Twenty at `http://localhost:3000`

## Epic 3: Review and decide on Assessments without sending email (V0.1A UI)

Rodrigo works Reviewable (READY_FOR_REVIEW + PARTIAL), inspects the package, and records Approve / Reject / Irrelevant / Re-run. Approve does not send. If a re-run FAILS, Assessment Detail stays visible with FAILED + ExecutionTrace (no Failed inbox).

### Story 3.1: Open Reviewer with tokens and shell

As a Sales Reviewer,
I want to open a desktop Reviewer app with the visual contract and a single-operator shell,
So that I can work Assessments without a login screen, Campaign Admin, or Send.

**Acceptance Criteria:**

**Given** Epic 2 Control API is reachable
**When** I open `apps/reviewer-web/`
**Then** DESIGN.md tokens are applied (surfaces, ink, action/danger/warning/success/unknown/false/likely, typography, spacing, radii) (UX-DR1)
**And** AppShell header is 48px and shows “Reviewer”, read-only Campaign id, and the local operator string (UX-DR2)
**And** there is no login screen; reviewer identity is the workstation operator string
**And** there is no Campaign Admin nav and no Send control
**And** chrome language is English
**And** the only routes are Review Queue, Assessment Detail, and ConfirmDialog overlay (UX-DR3)

### Story 3.2: Work the Review Queue

As a Sales Reviewer,
I want a Reviewable queue of READY_FOR_REVIEW and PARTIAL Assessments, plus a Decided filter,
So that I can pick the next case without seeing in-progress, cancelled, or a Failed inbox.

**Acceptance Criteria:**

**Given** persisted Assessments from Epic 2
**When** I open Reviewer
**Then** default filter is **Reviewable** = `READY_FOR_REVIEW` + `PARTIAL` only (UX-DR3)
**And** **Decided** shows `APPROVED | REJECTED | IRRELEVANT`
**And** failed, cancelled, and in-progress Assessments are not in Reviewable
**And** there is no Failed inbox
**And** default sort is newest ready first
**And** “not in Reviewable” does not forbid opening Assessment Detail via deep-link or an in-progress re-run that ends `FAILED` (Story 3.6)

**Given** a Reviewable row
**When** I view it
**Then** QueueRow shows Company name, domain, compact DualScorePair (both scores, ink numerals, never collapsed), StatusPair (lifecycle + CRM enums as stored), and a PARTIAL gap one-liner or first draft line (UX-DR4, UX-DR5, UX-DR12)
**And** the entire row is the hit target; Click / Enter opens Assessment Detail

**Given** queue load states
**When** they occur
**Then** cold load shows 6 skeleton QueueRows
**And** empty Reviewable: “No Assessments ready for review” (optional one-line that assessments come from CLI/API; no Campaign Admin CTA)
**And** empty Decided: “No decided Assessments”
**And** API unreachable: “Cannot reach the API”; last known rows if cached; otherwise empty + retry; no invented Assessments (UX-DR18)

### Story 3.3: Inspect Assessment Detail

As a Sales Reviewer,
I want the full inspectable package on Assessment Detail,
So that I can see why the scores are what they are before I decide.

**Acceptance Criteria:**

**Given** a Reviewable Assessment
**When** I open Assessment Detail
**Then** I can view Company profile, Opportunity Score, Assessment Confidence, ScoreExplanation, typed Signals, Evidence chain, Contact Candidates, Outreach Draft, lifecycle, CRM sync status, and useful ExecutionTrace fields (FR-14)
**And** DualScorePair is two equal siblings; full ScoreExplanation lists contributing Signals + Scoring Profile version; clicking a contributor scrolls to that SignalRow; UNKNOWN contributors are not hidden (UX-DR5, UX-DR6)
**And** SignalRow shows enum chip + optional `signal_confidence`; UNKNOWN copy is “no evidence, not false”; UNKNOWN is not styled as FALSE (UX-DR7)
**And** EvidenceChain is Score → Signal → Observation → Evidence → Source; source opens in a new tab; failed source stays on Detail with “Source could not be opened”; stale vs `stale_after` is a warning marker, not deletion (UX-DR8)
**And** CompanyProfile facts are expandable to Evidence (UX-DR9)
**And** ContactCandidateRow shows persona/name, source, `verification_state`; empty named-person is valid; empty copy: “No named Contact Candidates. Draft may be persona-level.” (UX-DR10)
**And** OutreachDraftEditor header is “Outreach Draft” + “Not sent”; body is Campaign language (Spanish for `auda-chile-21719`); no send icon (UX-DR11)
**And** ExecutionTrace is collapsed; useful fields only (FR-16 + Campaign/Scoring Profile/`confidence_formula_version`/Qualification); Qualification is not a third score (UX-DR16, UX-DR23)
**And** ≥1280px is 2-column (left: company/scores/signals/evidence; right: contacts/draft/ActionBar); 768–1279 stacks with DualScorePair still side-by-side (UX-DR17)
**And** this story is inspect-only: ActionBar may be visible as chrome, but Approve / Reject / Irrelevant / Re-run / Retry CRM are not wired (Stories 3.5–3.8)
**And** no Send control exists

### Story 3.4: Show AssessmentAlert by binding rules

As a Sales Reviewer,
I want alerts that distinguish thin evidence from a weak opportunity,
So that I do not treat a high Opportunity Score as automatic pursuit.

**Acceptance Criteria:**

**Given** Campaign `minimum_assessment_confidence` **is set** and Opportunity Score ≥ `qualification_threshold` and Assessment Confidence < that minimum
**When** I view Assessment Detail
**Then** AssessmentAlert shows “Needs more research” on the warning surface, never danger (UX-DR15)

**Given** Campaign `minimum_assessment_confidence` **is unset**
**When** I view Assessment Detail
**Then** no hardcoded alert at 70 is implemented (binding override of EXPERIENCE.md line-70 assumption)
**And** confidence remains display/log only (DualScorePair + ExecutionTrace)
**And** “Needs more research” may still appear from PARTIAL explicit gaps or UNKNOWN coverage gaps — not from a 70 threshold

**Given** `PARTIAL`
**When** I view Detail
**Then** AssessmentAlert lists explicit gaps and copy “PARTIAL — useful intelligence, material gaps.” (UX-DR23)

**Given** `CRM_SYNC_FAILED`
**When** I view Detail
**Then** AssessmentAlert says “CRM sync failed. Assessment is still reviewable.”
**And** the Assessment is not restyled as lifecycle `FAILED` (UX-DR12)

### Story 3.5: Edit draft and Approve without sending

As a Sales Reviewer,
I want to edit the Outreach Draft and record Approve against that exact payload,
So that the decision is stored and no email is sent.

**Acceptance Criteria:**

**Given** an Assessment in `READY_FOR_REVIEW` or `PARTIAL`
**When** I edit the draft
**Then** the editor is writable; dirty state targets Approve at the edited payload (UX-DR11)
**And** Approve is disabled when the draft is empty
**And** placeholder for empty/persona draft: “Persona-level draft — edit before approve.”

**Given** a non-empty draft
**When** I press Approve
**Then** no ConfirmDialog is shown
**And** ApprovalService writes an Approval (requested action, payload hash, reviewer = local operator, decision, edits, timestamp, policy/campaign version, agent/version, evidence refs) (FR-15, AD-13)
**And** only WorkflowEngine transitions `READY_FOR_REVIEW|PARTIAL → APPROVED`
**And** no email send occurs; copy states “Approve records the decision. Email is not sent.” (UX-DR13, UX-DR23)
**And** the item leaves Reviewable and appears under Decided

**Given** the Approval write fails
**When** the API errors
**Then** banner “Could not record Approval”; editor contents are retained; Approve can retry; still no send (UX-DR18)

### Story 3.6: Reject, mark irrelevant, and re-run

As a Sales Reviewer,
I want to reject, mark the company irrelevant, or re-run — and keep a FAILED re-run on screen,
So that I can discard or enrich without losing the case.

**Acceptance Criteria:**

**Given** Assessment Detail
**When** I choose Reject, Mark company irrelevant, or Re-run Assessment
**Then** ConfirmDialog is required (title + one consequence sentence + confirm/cancel; one level deep; Esc/Cancel returns focus to the invoking control; `role="dialog"`) (UX-DR14)
**And** Approve still skips confirm
**And** ActionBar has no Send control
**And** Reject / Irrelevant use danger text, not a full-row danger restyle (UX-DR13)

**Given** a confirmed Reject or Mark company irrelevant
**When** ApprovalService records the decision
**Then** WorkflowEngine transitions to `REJECTED` or `IRRELEVANT`
**And** the item appears under Decided
**And** no email is sent

**Given** a confirmed Re-run
**When** a new Assessment run is enqueued for the same Company
**Then** Detail shows an in-progress lifecycle (`RESEARCHING` or later); ActionBar is disabled except a link back to Review Queue; no fabricated scores (UX-DR20)
**And** if enqueue fails, stay on Detail with the existing package and banner “Could not re-run.”

**Given** the re-run reaches `FAILED`
**When** I am on Assessment Detail (including via deep-link)
**Then** Detail stays visible with `FAILED` + ExecutionTrace (binding override)
**And** the prior intelligence package remains readable
**And** no fabricated new scores are shown
**And** Re-run remains available
**And** there is no Failed inbox
**And** the case is not dropped from the operator’s view
**And** `FAILED` still does not appear in Reviewable (Story 3.2)

### Story 3.7: Invalidate Approval after a material edit

As a Sales Reviewer,
I want a material draft change after APPROVED to invalidate the prior Approval,
So that a later send (future epic) cannot use a stale payload.

**Acceptance Criteria:**

**Given** a Decided Assessment in `APPROVED`
**When** I make a material edit to the Outreach Draft
**Then** the prior Approval is `valid=false`
**And** WorkflowEngine returns lifecycle to `READY_FOR_REVIEW` (AD-13)
**And** AssessmentAlert states the prior Approval is no longer valid (UX-DR15, UX-DR19)
**And** ActionBar re-enables Approve / Reject / Irrelevant
**And** no email is sent

**Given** `REJECTED` or `IRRELEVANT` with no material invalidating edit
**When** I view Detail
**Then** Approve/Reject/Irrelevant stay disabled; Re-run remains available
**And** a banner states the recorded decision

### Story 3.8: Retry CRM sync from Detail

As a Sales Reviewer,
I want Retry CRM sync only when CRM_SYNC_FAILED,
So that I do not re-run research to fix a CRM outage.

**Acceptance Criteria:**

**Given** `CRM_SYNC_FAILED` on a reviewable or decided Assessment
**When** I view ActionBar
**Then** “Retry CRM sync” is visible (outline, ink-primary) (UX-DR13)
**And** it calls the Story 2.9 retry endpoint
**And** research is not re-run
**And** StatusPair CRM badge may move to `CRM_SYNC_PENDING` then `SUCCEEDED` or remain `FAILED`
**And** lifecycle is unchanged by the retry itself

**Given** CRM is not `CRM_SYNC_FAILED`
**When** I view ActionBar
**Then** Retry CRM sync is hidden
**And** copy never says “Re-run assessment to fix CRM” (UX-DR23)

### Story 3.9: Keyboard, accessibility, and responsive polish

As a Sales Reviewer,
I want keyboard, screen-reader, and layout behavior that match the UX contract,
So that the queue is usable as a dense workstation tool.

**Acceptance Criteria:**

**Given** Review Queue
**When** I use the keyboard
**Then** `j`/`k` move selection; `/` focuses Reviewable/Decided filter; `e` on Detail focuses the draft editor; Esc closes ConfirmDialog or returns to the queue (UX-DR21)
**And** ActionBar buttons are always visible at ≥1280px (sticky); no hover-only actions
**And** banned: Send/share-to-email, Campaign Admin entry, drag-and-drop ranking, infinite scroll (page the queue), collapsing DualScorePair, treating UNKNOWN as toggleable FALSE, contact-level DNC

**Given** the desktop web surface
**When** I audit accessibility
**Then** WCAG 2.2 AA load-bearing contrast pairs hold (UX-DR22)
**And** UNKNOWN vs FALSE is distinguishable by enum text, not color alone
**And** QueueRow and ActionBar are named buttons/links
**And** DualScorePair announces “Opportunity Score {n}. Assessment Confidence {n}.”
**And** StatusPair announces both dimensions
**And** SignalRow announces name, enum, confidence if present
**And** focus ring uses `{colors.focus-ring}`; tab order is header → filter → content → ActionBar
**And** Reduce Motion skips expand animations
**And** dense-row targets ≥ 24px; ActionBar buttons ≥ 32px

**Given** the visual contract
**When** I inspect the UI
**Then** there are no gradients, marketing hero, Campaign Admin chrome, Send/paper-plane, green/red Opportunity Score coloring, or decorative pills on scores (UX-DR24)

## Epic 4: Discover Chilean companies and seed the assessment queue (V0.1B)

After V0.1A acceptance, Camila runs 2–3 authorized Chilean connectors and new Companies appear as Assessments on the same Epic 2 path — no per-company domain typing.

### Story 4.1: Clear the V0.1A gate and allowlist sources

As a Platform Engineer,
I want V0.1A accepted and 2–3 Chilean discovery sources terms-cleared before any connector is coded,
So that we do not scrape restricted platforms or start V0.1B in parallel with the slice.

**Acceptance Criteria:**

**Given** Epics 2 and 3
**When** this story starts
**Then** V0.1A acceptance is recorded (assess slice + Reviewer) as the hard gate (FR-24, AD-1)
**And** this story produces a written allowlist with source name, authorization/terms citation, and date for 2–3 Chilean sources (PRD OQ1)
**And** Campaign `discovery_sources` is updated only from that written allowlist
**And** no connector implementation lands in `connectors/chile/` in this story
**And** Stories 4.3 and 4.4 must not start until that written allowlist exists
**And** restricted-platform scraping remains forbidden (ADR-018)
**And** FR-26 large-scale / always-on crawl is not in scope

### Story 4.2: Run a DiscoveryJob onto the existing assess path

As a Platform Engineer,
I want a DiscoveryJob that seeds Companies and enqueues Assessments through the Story 2.1 ApplicationService,
So that discovery cannot fork a second assess pipeline.

**Acceptance Criteria:**

**Given** Story 4.1 allowlist (may still be empty of real adapters) and Epic 1 DiscoveryJob / port stubs
**When** Camila starts discovery for Campaign `auda-chile-21719`
**Then** a `DiscoveryJob` is persisted with an explicit status
**And** `DiscoveryWorker` is no longer a no-op: it emits `company.discovered` / `company.identity_resolved` as reserved (AD-10)
**And** each seed must have a resolvable domain or deterministic identifier; otherwise the seed is rejected and no Assessment is created with an invented domain
**And** accepted seeds create or match a Company via FR-4 and start an Assessment only via the Story 2.1 ApplicationService (`acquisition assess` / `POST /api/v1/assessments`) (AD-8)
**And** a fixture/test-double connector is test-only — not a production Chilean source
**And** operators do not type a domain per seeded company (FR-24)
**And** seeds enqueued per DiscoveryJob are capped by Campaign daily/weekly limits (FR-1); enqueue is not unbounded
**And** AD-17 holds: no Auda_Systems3 / host ports `5432`, `5433`, `6379`; Twenty remains `localhost:3000`

### Story 4.3: Implement the first authorized Chilean connector

As a Platform Engineer,
I want the first allowlisted Chilean source implemented as a `DiscoveryConnector`,
So that a real authorized source can seed the queue.

**Acceptance Criteria:**

**Given** Story 4.1’s written allowlist exists and names this first cleared source, and Story 4.2’s job path
**When** a DiscoveryJob includes that source
**Then** `connectors/chile/` contains one adapter that implements `DiscoveryConnector` only (agents do not call it)
**And** discovered records map to Company seeds and enqueue Assessments on the Epic 2 path
**And** the connector does not compute Opportunity Score, Assessment Confidence, or drafts
**And** terms/authorization for this source match the Story 4.1 allowlist citation
**And** no email is sent

### Story 4.4: Implement the remaining 1–2 authorized connectors

As a Platform Engineer,
I want the remaining allowlisted Chilean sources on the same port,
So that V0.1B meets the 2–3 connector bar without a new pipeline.

**Acceptance Criteria:**

**Given** Story 4.1’s written allowlist exists and Story 4.3’s first connector
**When** the remaining 1–2 cleared sources are implemented
**Then** V0.1B has at least 2 and at most 3 authorized Chilean connectors (FR-24)
**And** each implements `DiscoveryConnector` and enqueues via Story 4.2
**And** Campaign `discovery_sources` selects which connectors run
**And** if two connectors discover the same organization, identity resolution attaches both seeds to one Company (FR-4) and does not create duplicate Digital Twins
**And** adding a connector does not change Assessment lifecycle, scoring, or Reviewer contracts
**And** no FR-26 continuous scheduler is introduced

### Story 4.5: Fail discovery safely; do not crawl continuously

As a Platform Engineer,
I want discovery jobs to fail or partial without breaking assess, and without restricted scraping,
So that a bad source cannot invent companies or become always-on market crawl.

**Acceptance Criteria:**

**Given** a connector terms/access failure
**When** the DiscoveryJob runs
**Then** the job is `FAILED` or `PARTIAL` with an explicit reason (UJ-1b)
**And** no scrape of restricted / non-allowlisted platforms occurs
**And** already-seeded Companies/Assessments from successful connectors remain valid
**And** assess workers are not rewritten
**And** seeds enqueued per DiscoveryJob remain capped by Campaign daily/weekly limits (FR-1); enqueue is not unbounded

**Given** V0.1B
**When** I inspect schedulers and connectors
**Then** there is no large-scale continuous crawl (FR-26 deferred)
**And** no Send path and no Campaign Admin UI are added
**And** AD-17 isolation still holds

