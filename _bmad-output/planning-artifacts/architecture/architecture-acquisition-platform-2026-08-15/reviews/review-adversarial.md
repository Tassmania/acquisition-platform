# Adversarial Architecture Review — Architecture Spine

**Date:** 2026-08-15  
**Spine:** `ARCHITECTURE-SPINE.md` (draft, altitude: initiative)  
**Lens:** Adversarial — construct two one-level-down units that each obey every AD to the letter yet still build incompatibly  
**Method:** For each hole, name Unit A and Unit B (feature/epic), cite the ADs both satisfy, show the clash (shared-data shape, dual owner, or conflicting mutation path), and propose an AD tightening that closes the pair.

---

## Verdict

### **FAIL**

Critical holes remain. Multiple AD-compliant epic pairs can ship incompatible shared-data shapes, dual owners of one entity, or conflicting mutation paths. The spine is strong on lifecycle order, CRM orthogonality, dual-score *intent*, and control-vs-adapter boundaries — but underspecifies **who owns which rows/fields**, **run-vs-twin scoping**, and **mandatory contracts** for Signals, Contacts, events, and Approval↔lifecycle coupling.

---

## Incompatible pairs (holes)

### Pair 1 — Evidence / Observation / Signal: Assessment-run vs Company-twin scope

| | Unit A — Twin-scoped research epic | Unit B — Run-scoped scoring epic |
|---|---|---|
| **Obeys** | AD-2 (“DOC-003 entities remain”; Assessment “links to” Evidence/Observations/Signals), AD-6 chain, AD-8 Digital Twin, Consistency Time/`stale_after` | AD-2 (Assessment authoritative for a run; stores links + scores), AD-5 Coverage/Certainty over Signals feeding *this* Assessment, AD-6 reproducibility on Assessment |
| **Builds** | `Evidence` / `Observation` / `Signal` rows keyed by `company_id` (+ optional `campaign_id`); Assessment holds opaque ID refs only. Re-assess *supersedes* prior twin Signals via `supersedes_id`. | `Evidence` / `Observation` / `Signal` rows require `assessment_id`; ScoringService reads only rows for the current Assessment; twin projections are optional side tables. |

**Clash (shared-data shape + dual owner):** Same nouns, different FKs and lifetime. Unit A’s Coverage includes prior-run Signals still “current” on the twin; Unit B’s Confidence ignores twin history and cannot refresh FR-5 twin freshness from Assessment-only rows. Two writers claim “canonical Signal for company+campaign.”

**Suggested AD tightening:**  
Extend **AD-2** (or new **AD-2b Provenance scoping**):

- Every `Evidence`, `Observation`, and `Signal` row **MUST** carry `assessment_id` (run ownership) **and** `company_id` (twin identity).
- **Scoring and Confidence v1** read **only** Signals where `assessment_id = current Assessment`.
- Twin “current” views are **projections** (e.g. `company.researched` / `company.scored`) — never a second write path into ScoringService.
- Forbid Assessment-only or company-only Signal stores for V0.1A scoring inputs.

---

### Pair 2 — Signal value space: enum vs typed-value+confidence

| | Unit A — Enum Signal epic | Unit B — Scalar Signal epic |
|---|---|---|
| **Obeys** | AD-5 rule (1): “`TRUE \| FALSE \| UNKNOWN \| LIKELY \| UNLIKELY` **(or typed value + confidence)**” | Same clause — chooses the parenthetical alternative |
| **Builds** | `signal.value ∈ enum`; Scoring Profile maps discrete cells → Opportunity points | `signal.value_json = { "magnitude": 0.73, "unit": "…" }` + `confidence`; Profile maps continuous bands |

**Clash (shared-data shape):** One Campaign YAML / Scoring Profile cannot drive both. AIGateway structured-output schemas diverge; Certainty’s `|material LIKELY∪UNLIKELY|` is undefined for Unit B; UNKNOWN coercion rules diverge.

**Suggested AD tightening:**  
Amend **AD-5** — remove the OR. Normative V0.1A Signal shape:

- `value_enum ∈ {TRUE, FALSE, UNKNOWN, LIKELY, UNLIKELY}` **required** for every Scoring Profile–referenced Signal.
- Optional `value_payload` (typed JSON) **non-scoring** annotation only until a later formula version.
- Scoring Profile inputs reference **only** `value_enum` (+ Campaign source-class multipliers on EvidenceStrength).

---

### Pair 3 — Dual writers of Assessment score / package fields

| | Unit A — Workflow-centric assessment epic | Unit B — Worker-direct mutation epic |
|---|---|---|
| **Obeys** | AD-3 (“Only WorkflowEngine / AssessmentStateMachine may mutate `lifecycle_state`”), AD-7 (WF = durable Assessment state + what next), AD-5 ScoringService deterministic | AD-3 (workers never touch `lifecycle_state` — only call/emit for WF), AD-7 (workers produce research/contact/signals/score/draft), AD-8 sequence (`W->>Score`, `W->>WF`) |
| **Builds** | Workers emit `assessment.scoring.completed` with score payload; **only WF** persists `opportunity_score`, `assessment_confidence`, `qualification`, draft FK, evidence refs onto Assessment when transitioning `SCORING→SCORED` / `DRAFTING→READY_FOR_REVIEW` | Workers / ScoringService **UPDATE Assessment row columns** in-process; WF only flips `lifecycle_state` |

**Clash (conflicting state-mutation paths):** At-least-once delivery → Unit B can persist scores before `SCORED`, or leave scores on `FAILED`/`PARTIAL` inconsistently with Unit A’s transition-gated writes. No sole writer for non-lifecycle Assessment fields → races and irreproducible “when did score become durable.”

**Suggested AD tightening:**  
Extend **AD-3** + **AD-7** with an explicit **Assessment field ownership table**:

| Field group | Sole writer |
|---|---|
| `lifecycle_state` | WorkflowEngine only |
| `opportunity_score`, `assessment_confidence`, `confidence_formula_version`, `qualification`, `scoring_profile_id/version` | ScoringService **via** WorkflowEngine transition into `SCORED` / `PARTIAL` (single transactional write with state change) |
| Evidence/Observation/Signal/ContactCandidate/OutreachDraft rows | Named stage workers, keyed by `assessment_id`; Assessment stores FKs/refs updated only on allowed transitions |
| `crm_sync_status` | See Pair 5 |

Workers must not UPDATE score/qualification columns directly.

---

### Pair 4 — Contact identity: ContactCandidate vs DOC-003 Person graph

| | Unit A — Assessment ContactCandidate epic | Unit B — Twin Person/ContactPoint epic |
|---|---|---|
| **Obeys** | AD-2 (links to Contacts), AD-8 (named Contact Candidates + source + verification_state), ER `ContactCandidate` | AD-2 (“DOC-003 entities remain”), AD-6 Evidence chain for contact claims, AD-9 CRM upsert of people/contacts |
| **Builds** | `ContactCandidate` rows owned by Assessment only; no `Person` / `ContactPoint` tables in V0.1A | Full `Person` + `PersonCompanyRole` + `ContactPoint`; Assessment holds FKs; CRM maps Person graph |

**Clash (shared-data shape + dual owner):** Approval payload hash (AD-13), OutreachDraft personalization, and CRM idempotency keys disagree on “what is a contact.” Re-assess cannot attach contacts to the same twin under Unit A; Unit B’s CRM keys collide with Unit A’s `assessment_id`-scoped candidate IDs.

**Suggested AD tightening:**  
New **AD-2c Contact model (V0.1A)**:

- Canonical store: `ContactCandidate` with `assessment_id`, `company_id`, `source`, `verification_state`, optional `person_key` (stable hash of normalized identity).
- `Person` / `ContactPoint` **may** be twin projections populated from ContactCandidates — **not** a second authoring path for CONTACT_RESEARCH.
- CRM sync idempotency key includes `company_id` + `person_key` + sync operation (not only Assessment-local candidate UUID).
- DOC-003 Person graph = future/enrichment; V0.1A agents write ContactCandidates only.

---

### Pair 5 — `crm_sync_status` PENDING: who may write?

| | Unit A — Completing-intelligence sets PENDING | Unit B — CrmSyncWorker sole writer of all sync statuses |
|---|---|---|
| **Obeys** | AD-4: “Completing intelligence **may set** sync to `PENDING` and emit `crm.sync.requested`”; AD-8 emit rules | AD-4: “`CrmSyncWorker` **alone advances** sync status”; AD-9 worker consumes event and sets SUCCEEDED/FAILED |
| **Builds** | WF/AssessmentWorker writes `CRM_SYNC_PENDING` then emits event | Only CrmSyncWorker UPDATEs `crm_sync_status` (including PENDING on claim); emitters send event with null/omitted status |

**Clash (conflicting mutation path):** Literal reading of AD-4 authorizes both. Unit A + Unit B together → lost updates or events without PENDING; Reviewer UI and retry endpoint disagree on “sync in flight.”

**Suggested AD tightening:**  
Rewrite **AD-4** sole-writer rule:

- **Emit path:** WorkflowEngine, on enter `READY_FOR_REVIEW` or `PARTIAL` only, sets `crm_sync_status = CRM_SYNC_PENDING` **in the same transaction** as the lifecycle transition, then outbox-emits `crm.sync.requested`.
- **Advance path:** `CrmSyncWorker` is the **only** component that may set `CRM_SYNC_SUCCEEDED` or `CRM_SYNC_FAILED` (and re-PENDING on manual retry accept).
- No Assessment stage worker may write `crm_sync_status`.

---

### Pair 6 — Approval record vs lifecycle `APPROVED` / invalidation

| | Unit A — ApprovalService owns decision | Unit B — Lifecycle-first reviewer epic |
|---|---|---|
| **Obeys** | AD-13 (durable Approval + invalidation), AD-7 (ApprovalService on control plane), AD-12 MANUAL | AD-3 (only WF mutates `lifecycle_state`; `READY_FOR_REVIEW → APPROVED`), AD-8 Reviewer after CLI path |
| **Builds** | `POST /approvals` writes Approval; optionally notifies WF; invalidation clears Approval row but **leaves** `lifecycle_state=APPROVED` | Reviewer calls WF.transition(APPROVED); Approval row is an event projection; “invalidation” = new transition back to READY_FOR_REVIEW |

**Clash (dual owner + conflicting mutation):** Can have Approval without APPROVED, or APPROVED without Approval. Material draft edit invalidates Approval (AD-13) but AD-3 has no `APPROVED → READY_FOR_REVIEW` edge — Unit A and Unit B implement opposite recovery paths.

**Suggested AD tightening:**  
Extend **AD-3** + **AD-13**:

- Sole path to `APPROVED` / `REJECTED` / `IRRELEVANT`: `ApprovalService` records durable Approval **then** requests WF transition in one control-plane transaction (WF remains sole writer of `lifecycle_state`).
- Payload hash covers draft + contact package + score package (enumerate fields).
- Material invalidation **requires** WF transition `APPROVED → READY_FOR_REVIEW` (add edge) and marks prior Approval `INVALIDATED`; consequential external actions remain blocked until new Approval.
- Forbid WF transitions to APPROVED without a non-invalidated Approval row.

---

### Pair 7 — WorkflowExecution table vs `Assessment.lifecycle_state` as source of truth

| | Unit A — Assessment-row SM epic | Unit B — Separate WorkflowExecution epic |
|---|---|---|
| **Obeys** | AD-7 “durable Assessment state”; AD-2 `lifecycle_state` on Assessment; AD-3 SM | AD-7 “persisted Postgres state machine”; DOC-005 §7 WorkflowExecution fields; ADR-008/009 spirit |
| **Builds** | `Assessment.lifecycle_state` **is** the SM; WorkflowEngine is a domain service over that column + outbox | `workflow_executions` table is authoritative “where we are”; Assessment.lifecycle_state is an async projection |

**Clash (dual owner of one entity concept):** Replay, CLI status, and PARTIAL queue query different stores. Projection lag → Reviewer queue and CrmSync emit gates disagree.

**Suggested AD tightening:**  
Pin in **AD-7**:

- V0.1A: **`Assessment.lifecycle_state` is the sole source of truth** for Assessment progress.
- `WorkflowEngine` persists transitions on that column (+ transition audit/outbox). A separate `WorkflowExecution` row is **optional telemetry**, not authoritative, until Temporal port.
- Status APIs and queue filters **MUST** read Assessment, not a projection table.

---

### Pair 8 — Missing required Signal vs UNKNOWN (Confidence denominator)

| | Unit A — Implicit UNKNOWN materialization | Unit B — Sparse Signal store |
|---|---|---|
| **Obeys** | AD-5 Coverage formula; AD-3/PRD “absence → UNKNOWN, never FALSE”; AD-6 | AD-5 formula as written; AD-7 workers emit only found Signals |
| **Builds** | At score time, ScoringService inserts required Signals as `UNKNOWN` if absent | Coverage denominator = Profile required count, but numerator only counts rows present ≠ UNKNOWN; **absent row ≠ UNKNOWN** → higher Coverage |

**Clash (shared-data shape / semantic fork):** Same Evidence package yields different `assessment_confidence` and possibly different PARTIAL vs READY gating.

**Suggested AD tightening:**  
Amend **AD-5**:

- Before Opportunity Score / Confidence computation, ScoringService **MUST** ensure one Signal row per Scoring Profile required `signal_type` for this `assessment_id`.
- Absent producer output → persist `value_enum=UNKNOWN` (explicit), never omit the row.
- Coverage uses only these rows; “missing” is not a third state.

---

### Pair 9 — Observation ↔ Evidence cardinality

| | Unit A — DOC-003 singular FK | Unit B — Spine ER many Evidence |
|---|---|---|
| **Obeys** | AD-2 DOC-003 remains; AD-6 “stores Evidence” | AD-6 chain; ER `Observation \|\|--o{ Evidence`; FR-7 multi-source support |
| **Builds** | `Observation.evidence_id` (1:1) | Join table / `Evidence.observation_id` N:1; EvidenceStrength counts differently |

**Clash (shared-data shape):** EvidenceStrength numerator/denominator and Approval evidence refs disagree; migration between epics breaks SM-2.

**Suggested AD tightening:**  
Amend **AD-6**:

- Cardinality: **Observation 1 — * Evidence** (minimum one Evidence for every materially important Observation).
- Persist via `observation_evidence(observation_id, evidence_id)` (or equivalent); deprecate singular-only `evidence_id` as the sole link.
- EvidenceStrength counts Observations with **≥1** Evidence row.

---

### Pair 10 — Event catalog: `assessment.*` vs `company.*` consumers

| | Unit A — Assessment-lifecycle bus epic | Unit B — Twin-projection bus epic |
|---|---|---|
| **Obeys** | Consistency Conventions: `assessment.<phase>` authoritative; AD-3 order (contact before score) | Consistency: `company.researched` / `company.scored` **may still emit**; DOC-005 catalog still listed |
| **Builds** | CrmSyncWorker / stage workers subscribe only to `assessment.*` + `crm.*` | Stage triggers and CRM package builders subscribe to `company.scored` / `company.signals_extracted` (DOC-005 order) |

**Clash (conflicting mutation / trigger paths):** Unit B can score before contact events (DOC-005 order) while still “emitting” assessment events as optional — violates AD-3 intent without violating the written “may still emit” loophole if consumers key off company.*.

**Suggested AD tightening:**  
Amend Consistency **Events** / **AD-8**:

- **Mandatory** drivers of Assessment stage work and CRM sync: `assessment.*` and `crm.*` only.
- `company.*` twin projections are **fan-out only** — **no** Assessment worker or CrmSyncWorker may use them as transition triggers in V0.1A.
- Publish a frozen V0.1A event list (names + required payload fields: `assessment_id`, `company_id`, `campaign_id`+version, `lifecycle_state` where applicable).

---

### Pair 11 — Concurrent Assessments on one Company (twin write contention)

| | Unit A — Last-writer-wins twin epic | Unit B — Assessment-isolated twin epic |
|---|---|---|
| **Obeys** | AD-8 same Digital Twin on re-assess; AD-2 company_id; Freshness on twin fields | AD-2 Assessment authoritative for a run; AD-6 run reproducibility |
| **Builds** | Research workers UPDATE shared Company profile fields / “current” Observations in place | Twin immutable during run; only Assessment-scoped rows change until APPROVED then publish |

**Clash (dual owner):** Two in-flight Assessments on the same `company_id` corrupt each other’s “current” profile or block CRM package assembly.

**Suggested AD tightening:**  
Extend **AD-8**:

- Allow concurrent Assessments per `company_id` only if twin **profile mutations** are Assessment-scoped until a defined publish rule (e.g. on `READY_FOR_REVIEW` / `APPROVED`).
- Or: enforce at most one non-terminal Assessment per `(company_id, campaign_id)` via ApplicationService.
- State the chosen rule; forbid silent last-writer-wins on shared Company columns from stage workers.

---

### Pair 12 — Policy `auto_create_crm_records` vs mandatory CRM sync attempt

| | Unit A — CRM sync is platform infra | Unit B — Autonomy gate on CRM writes |
|---|---|---|
| **Obeys** | AD-4/AD-8/AD-9 (sync on READY/PARTIAL; FR-13); AD-12 MANUAL overall | AD-12 field `auto_create_crm_records` persisted and most-restrictive-wins; MANUAL ⇒ flags false |
| **Builds** | Always emit `crm.sync.requested` regardless of autonomy flags | `auto_create_crm_records=false` → CrmSyncWorker no-ops / PolicyEngine denies |

**Clash (conflicting mutation path):** FR-13 acceptance (sync attempted) vs literal autonomy flags. Both claim AD-12 compliance.

**Suggested AD tightening:**  
Amend **AD-12** + **AD-9**:

- V0.1A: CRM sync attempt on `READY_FOR_REVIEW`/`PARTIAL` is a **platform control-plane action**, not governed by `auto_create_crm_records` (reserve that flag for post-V0.1 auto paths).
- Or: require Campaign YAML to set `auto_create_crm_records=true` for V0.1A acceptance Campaigns and document that PolicyEngine must allow CrmSyncWorker.
- Pick one; document kill-switch interaction explicitly.

---

## Secondary tensions (non-critical alone, amplify pairs above)

| # | Tension | Why it matters |
|---|---|---|
| S1 | `assessment_confidence` typed `float` in ER vs 0–100 int formula | API/storage drift between epics |
| S2 | PARTIAL → APPROVED allowed without requiring score package completeness | Pair 3/8 decide what PARTIAL must persist |
| S3 | AIGateway “structured-output validation” without locked Signal/Draft schemas | Amplifies Pair 2 |
| S4 | Deferred “Exact Twenty object/stage field map” | Amplifies Pair 4 CRM keys |
| S5 | ExecutionTrace cost attribution dimensions named but no row ownership (API vs worker vs AIGateway) | Mild dual-writer risk on trace |

---

## Priority close list (fix bar)

Close these before treating the spine as build-substrate for parallel epics:

1. **AD-2 / AD-2b** — Provenance scoping (`assessment_id` + `company_id`); scoring reads run-scoped only (Pair 1, 11).  
2. **AD-5** — Single Signal shape; mandatory UNKNOWN materialization (Pairs 2, 8).  
3. **AD-3 / AD-7** — Field ownership table; Assessment.lifecycle_state sole SoT (Pairs 3, 7).  
4. **AD-2c + AD-4** — ContactCandidate canonical; crm_sync_status write split (Pairs 4, 5).  
5. **AD-3 / AD-13** — Approval↔lifecycle single path + invalidation edge (Pair 6).  
6. **Events convention** — assessment.*-only triggers (Pair 10).  
7. **AD-12 / AD-9** — CRM sync vs autonomy flags (Pair 12).  
8. **AD-6** — Observation–Evidence cardinality (Pair 9).

---

## Out of scope / not holes

- V0.1A-before-V0.1B (AD-1/AD-10) — sequencing is clear.  
- No email send (AD-11) — hard fence.  
- Opportunity Score ≠ Assessment Confidence intent (AD-5) — intent clear; **shape/ownership** underspecified (above).  
- Stack pins and monorepo boundary (AD-15) — not epic-fork risks for shared domain.

---

## Summary

The spine prevents many product-level failures (CONTACT before SCORING, CRM≠lifecycle, UNKNOWN≠FALSE, no agent→provider SDKs). It does **not** yet prevent two correct-looking epics from forking **run vs twin data**, **Signal schemas**, **Assessment field writers**, **contact entities**, **Approval vs state**, or **CRM/autonomy triggers**. Those pairs are holes to close via AD tightenings above before parallel feature work.
