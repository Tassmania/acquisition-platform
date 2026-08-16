# Rubric Review — Architecture Spine (Initiative)

**Date:** 2026-08-15  
**Subject:** `_bmad-output/planning-artifacts/architecture/architecture-acquisition-platform-2026-08-15/ARCHITECTURE-SPINE.md`  
**Altitude:** initiative · **Paradigm:** event-driven hexagonal (ports & adapters)  
**Checklist:** good-spine (divergence coverage · enforceable Rules · safe Deferred · version pins · dimension closure · no placeholders/valid mermaid · lean invariants/seed)  
**Scope of review:** spine document only (not PRD/docs reconcile)

---

## Verdict: **FAIL**

The spine is strong as a V0.1A substrate: lifecycle vs CRM orthogonality, dual scores + Confidence v1, Evidence chain, control/worker/adapter boundaries, V0.1A-before-V0.1B hooks, and no-send are landed with real anti-divergence intent. It fails the good-spine bar because (1) several AD Rules are not fully enforceable or conflict with each other, (2) at least one Deferred item can let CRM-facing units diverge dangerously, and (3) named tech is not version-pinned where the Stack claims pinning.

---

## Checklist scorecard

| Criterion | Result | Notes |
| --- | --- | --- |
| Fixes real divergence points; misses none that matter at initiative altitude | **PARTIAL** | Core assess/CRM/policy divergences covered; identity confidence threshold, observability backend, and CRM field-map ownership gate underspecified |
| Every AD Rule enforceable and prevents stated divergence | **FAIL** | AD-3↔AD-8 mutation ownership; AD-8↔AD-13 “consequential action”; AD-5 alternate Signal shape; AD-15 “preferred” |
| Nothing under Deferred lets two units diverge dangerously | **FAIL** | Exact Twenty object/stage map deferred without a single-owner / ratification gate while FR-13 sync is in V0.1A |
| Named tech version-pinned where claimed | **FAIL** | Twenty “TAG pinned at lock time” is a promise, not a pin; Compose `v2` is major-only |
| Every owned dimension decided, deferred, or open (esp. ops/env envelope) | **PARTIAL** | Local Compose + prod GCP envelope largely set; observability stack, V0.1 tenancy semantics, and confidence-match threshold neither decided nor explicitly Open |
| No template comments/placeholders; valid mermaid | **PASS** | No TODO/TBD/placeholder scaffolding; four diagrams parse as valid Mermaid |
| Invariants lean; seed minimal | **PASS** (borderline) | 15 ADs are dense but mostly load-bearing; seed matches AD-10 stubs without excess platforms |

---

## Findings (ordered by severity)

### F1 — AD-8 vs AD-13: CRM sync vs “Approval before consequential action” `[critical]`

- **Where:** AD-8 Rule + sequence (`crm.sync.requested` on `READY_FOR_REVIEW` \| `PARTIAL`); AD-13 Rule (“new decision required before any future consequential external action”).
- **Why it fails:** AD-8 requires pre-Approval CRM sync as part of the assess path. AD-13’s Rule, read literally, forbids consequential externals until Approval. CRM upsert is externally consequential. Two units (CrmSyncWorker vs ApprovalService/Policy) can both claim spine compliance and ship opposite gates.
- **Prevents?** AD-13’s stated divergence (“untracked reviewer decisions; stale Approvals after payload edits”) is only partly addressed; the Rule overreaches and creates a new divergence.
- **Fix bar:** Carve CRM sync (and any other V0.1A side effects) out of Approval-gating explicitly, **or** require Approval before first CRM write — and align AD-8 sequence + AD-12 `auto_create_crm_records` with that choice. Define “consequential external action” with an enumerated V0.1 set (e.g. email send later; CRM create/update; future follow-ups).

### F2 — AD-3 vs AD-8: who may advance `lifecycle_state` `[high]`

- **Where:** AD-3 Rule (“Only `WorkflowEngine` / `AssessmentStateMachine` may mutate `lifecycle_state`”); AD-8 sequence (`Bus->>W: RESEARCHING…RESEARCHED`, workers driving stages, then `W->>WF: READY_FOR_REVIEW…`).
- **Why it fails:** The Rule is clear; the normative sequence narrates bus/worker-driven phase transitions. Assessment-worker authors vs WorkflowEngine authors will disagree on whether workers write `lifecycle_state`, emit events that imply state, or only request transitions.
- **Prevents?** AD-3’s “dual owners of Assessment mutation” risk (also named in AD-7) is not closed while AD-8 reads as dual ownership.
- **Fix bar:** One sentence in AD-3 or AD-8: workers never write `lifecycle_state`; they complete stage work and request transitions; only WF persists transitions and emits lifecycle events. Adjust the sequence diagram arrows to match.

### F3 — Deferred Twenty object/stage map without divergence brake `[high]`

- **Where:** Deferred table — “Exact Twenty object/stage field map … non-blocking for assess core.”
- **Why it fails:** CRM sync is in-scope for V0.1A (AD-4, AD-9, capability map FR-13). Deferring field detail is fine for Assessment intelligence, but without an initiative rule such as “mapping lives only in `CRMAdapter`; one ratified map artifact before CrmSyncWorker merge,” two CRM-facing units (adapter, acceptance fixtures, later Reviewer CRM status expectations) can invent incompatible stage/object maps while both satisfying AD-9 idempotency wording.
- **Fix bar:** Keep fields Deferred, but add an enforceable ownership/ratification Rule (AD-9 extension or Deferred “must not start until…” gate). Optionally land a minimal status→intent table (`READY_FOR_REVIEW` / `PARTIAL` / terminals / sync failure) without Twenty column names.

### F4 — Stack claims pins it does not make `[high]`

- **Where:** Stack — Twenty CRM “Compose `TAG` pinned at lock time”; Docker Compose “v2”.
- **Why it fails:** Good-spine requires named tech **version-pinned where claimed**. Twenty asserts a pin strategy with no tag/digest. Compose major `v2` is not a reproducible pin. Python `3.13` and PostgreSQL `18.x` / `18.6` are adequate baseline pins; AI vendor correctly marked unpinned.
- **Fix bar:** Pin `twentycrm/twenty:<tag-or-digest>` (or mark Twenty image version **Open** until lock). Prefer Compose plugin version or document “Compose Spec v2 + Docker Engine ≥ x.”

### F5 — AD-5 Signal shape allows two models `[medium]`

- **Where:** AD-5 Rule item 1 — enum `TRUE|FALSE|UNKNOWN|LIKELY|UNLIKELY` **“(or typed value + confidence)”**.
- **Why it fails:** The Rule prevents boolean-only Signals but does not prevent two teams from shipping incompatible Signal representations (enum vs value+confidence), which breaks Scoring Profile mapping and Reviewer display contracts.
- **Fix bar:** Pick one V0.1 representation; defer the alternate explicitly.

### F6 — Operational / environmental dimensions not closed `[medium]`

- **Where:** Stack + Conventions + seed `packages/observability/`; AD-2 `tenant_id`; AD-8 “confidence-based matching.”
- **Gaps at initiative altitude:**
  - **Observability:** package seeded; no decided/deferred/open choice for logs/metrics/traces backend (local vs GCP).
  - **Tenancy:** `tenant_id` required on Assessment while Auth assumes single-operator local and multi-tenant SaaS is a non-goal — single-tenant-with-column vs real isolation is neither decided nor Open.
  - **FR-4 match threshold:** deterministic-first is decided; confidence-based merge threshold/behavior on ambiguity is not decided, deferred, or marked Open — Company-twin units can diverge on merge vs create.
- **Fix bar:** Add three explicit rows (Decide / Deferred / Open) for observability, V0.1 tenancy semantics, and identity ambiguity policy.

### F7 — Soft / process Rules weaken enforceability `[medium]`

- **Where:** AD-1 (“~10–20 successful Chilean Assessments”); AD-15 (“Cursor CLI is the **preferred** operator/dev interface”); AD-12 (“all false / MANUAL … **except where CRM sync is explicitly attempted**”).
- **Why it matters:** AD-1’s sequencing gate (V0.1A before V0.1B coding) is enforceable; the SDK-hardening count is not. AD-15’s “preferred” does not prevent burying a non-CLI operator path. AD-12’s CRM exception is ambiguous relative to `auto_create_crm_records` and F1.
- **Fix bar:** Split AD-1 into hard sequence gate vs advisory calibration trigger; make AD-15 “CLI + Control API are the only V0.1A operator surfaces” (UI after gate); bind CRM writes to an explicit policy flag value for V0.1A.

### F8 — Port diagram incompleteness vs AD-7 list `[low]`

- **Where:** Opening flowchart ports omit `SecretProvider`, `WorkflowEngine` (as port), `EventBus` (shown under exec), and `ContactEnrichmentProvider` is under ports but Enrich edge only from AW; Email port unused in flow.
- **Why low:** AD-7 Required ports list is complete and enforceable; diagram is illustrative. Still a mild substrate inconsistency for readers treating the diagram as normative.
- **Fix bar:** Align diagram ports with AD-7 list or label diagram “subset.”

### F9 — Invariants density / seed scope `[low]`

- **Where:** AD-5 formula, AD-12 field laundry list, AD-14 YAML subset; seed includes `admin-web/`, empty `connectors/chile/`, `services/discovery/` stub.
- **Assessment:** Dense but justified at initiative altitude (these are the classic divergence magnets). Seed stubs match AD-10 and are minimal enough. Not a fail; resist adding more ADs before fixing F1–F4.

---

## What already meets the bar (do not regress)

- **Paradigm + dependency rule** — agents → SDK → domain; never agents → connectors / domain → provider SDKs.
- **AD-2 Assessment aggregate of record** — durable row + dual scores + reproducibility metadata.
- **AD-3 / AD-4 lifecycle vs CRM orthogonality** — state machine + PARTIAL in review queue + UNKNOWN≠FALSE; sync status independent (content sound; see F2 for mutation ownership).
- **AD-5 Confidence v1** — deterministic formula, versioned, LLM self-report excluded with explicit note vs FR-9b.
- **AD-6 Evidence chain** — materially important Observation definition + non-byte-identical LLM caveat.
- **AD-7 control / WF / bus / workers / AIGateway** — Pub/Sub≠workflow; outbox assumption; ScoringService no LLM.
- **AD-9 / AD-10 / AD-11** — CRM worker idempotency; V0.1B hooks without connector code; no send.
- **AD-14 Campaign YAML acceptance subset** — closes FR-1 drift for V0.1A.
- **Conventions** — event schema ref; lifecycle event naming superseding DOC-005 order; cost attribution on Execution Trace; idempotency; auth assumption labeled.
- **Mermaid** — flowchart, stateDiagram-v2, sequenceDiagram, erDiagram: valid; no template placeholders.
- **Deferred** — Temporal, Redis bus, email send, discovery allowlist, SDK hardening: appropriately parked **except** Twenty map (F3).

---

## Dimension closure matrix (initiative-owned)

| Dimension | Status in spine | Rubric call |
| --- | --- | --- |
| Execution paradigm (hexagonal / events vs workflow) | Decided | OK |
| Assessment aggregate + lifecycle SM | Decided | OK (clarify mutator — F2) |
| CRM sync orthogonality + worker | Decided | OK (Approval interaction — F1) |
| Scoring / Confidence | Decided (weights ASSUMPTION) | OK (Signal shape — F5) |
| Evidence / reproducibility | Decided | OK |
| Ports set | Decided | OK |
| Local runtime (Compose services) | Decided | OK |
| Prod target (Cloud Run, Pub/Sub, Cloud SQL, SM) | Decided | OK |
| Local bus / WF implementation | ASSUMPTION | OK (labeled) |
| Auth V0.1 | ASSUMPTION (single-operator) | OK |
| Email send | Deferred | OK |
| Temporal / Redis bus / K8s / graph | Deferred / non-goal | OK |
| Twenty field map | Deferred | **Unsafe without gate (F3)** |
| AI vendor | Explicitly unpinned | OK |
| Observability backend | Implicit seed only | **Open unmarked (F6)** |
| Tenancy semantics | `tenant_id` without policy | **Open unmarked (F6)** |
| Identity ambiguity threshold | Partial (order only) | **Open unmarked (F6)** |
| Twenty image version | “Pin at lock time” | **Claimed pin missing (F4)** |

---

## Fix bar for PASS

1. **Resolve AD-8 ↔ AD-13** on whether CRM sync may run before Approval; enumerate V0.1 consequential externals.  
2. **Make lifecycle mutation single-owner** in Rule + AD-8 sequence.  
3. **Add Deferred brake** for Twenty mapping (owner + ratification before CrmSyncWorker implementation).  
4. **Pin or Open** Twenty image (and tighten Compose pin language).  
5. **Close or mark Open:** observability, V0.1 tenancy, identity ambiguity; **collapse AD-5** to one Signal representation.

Optional (not required for PASS if above land): harden AD-1/AD-15 wording; sync ports diagram to AD-7.

---

## Mermaid / placeholder audit

| Diagram | Valid | Notes |
| --- | --- | --- |
| Design paradigm flowchart | Yes | Subgraphs and edges well-formed |
| AD-3 stateDiagram-v2 | Yes | Exception exits present on in-progress states; review terminals from PARTIAL included |
| AD-8 sequenceDiagram | Yes | Simplified bus hops; normative conflict with AD-3 is content (F2), not syntax |
| Structural seed erDiagram | Yes | Attribute blocks on ContactCandidate / Assessment / Approval OK |

Placeholders: none (`[ASSUMPTION]` / `[ADOPTED]` markers are intentional status tags, not template holes).

---

## Summary

**FAIL** — initiative spine is close and mostly load-bearing, but AD Rule conflicts (Approval vs CRM sync; lifecycle mutator), an unsafe Deferred CRM map, and an unpinned Twenty image claim block good-spine PASS.
