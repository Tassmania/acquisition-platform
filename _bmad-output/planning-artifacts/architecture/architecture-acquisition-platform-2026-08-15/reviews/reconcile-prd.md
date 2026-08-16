# Reconcile: Architecture Spine ↔ PRD / Addendum

**Date:** 2026-08-15  
**Spine:** `ARCHITECTURE-SPINE.md` (draft)  
**Inputs:** `prd.md` (final), `addendum.md` (final)  
**Purpose:** Quiet PRD requirements missing from spine; contradictions; finalize verdict.

---

## Method

Compared PRD §§4–11 + success metrics + open questions, and addendum §§2–7/9, against spine invariants AD-1–12, conventions, stack, seed, capability map, and deferred table. “Quiet” = load-bearing product intent present in PRD/addendum but not expressed as a spine rule, entity, convention, or explicit deferral. Surface FR IDs in `binds` alone do not count as landed.

---

## 1. Quiet requirements (PRD → spine miss)

### Load-bearing (block finalize)

| ID | Quiet requirement | Where in PRD/addendum | Spine status |
|---|---|---|---|
| **FR-15** | Approval is a durable record: requested action, payload/hash, reviewer, decision, edits, timestamp, policy/campaign version, agent/version, evidence refs; **material post-approval payload change invalidates prior Approval** | PRD §5.9 FR-15 consequences | AD-11 says domain *may* model Approval; control diagram has no Approval; ER has OutreachDraft but **no Approval** entity/rule |
| **FR-16** | Execution Trace must include **estimated AI usage/cost** and support **cost attribution by campaign/company/agent/model** (100% of agent runs — SM-4) | PRD §5.10 FR-16; SM-4 | Trace mentioned (AD-2, conventions, capability map) but **cost fields/attribution never specified** |
| **FR-4** | Identity resolution: **deterministic identifiers first, confidence-based matching second**; re-assess same domain → same Digital Twin | PRD §5.3 FR-4 | AD-8 “resolve/create Company” only; capability map points FR-3–5 at AD-2/AD-6 which do **not** state matching policy |
| **FR-1** | V0.1A **required YAML acceptance subset**: `id`+version, geography, language, Autonomy=MANUAL, Scoring Profile id/version, qualification threshold, personas, outreach language + messaging-policy ref (no-unsupported-legal-claims), optional `minimum_assessment_confidence`; discovery list optional empty | PRD §5.1 FR-1 | Config path + versioning only; **subset contract not enumerated** (acceptance-gate dependency) |
| **Addendum §6** | Autonomy **data-model switches**: `global_autonomy_enabled`, `campaign_autonomy_enabled`, `auto_send_email`, `auto_follow_up`, `auto_create_crm_records`, `auto_advance_pipeline`, `minimum_opportunity_score`, `minimum_confidence`, daily/hours limits, `require_verified_contact`, `require_no_risk_flags`, kill switch | Addendum §6; FR-19 | AD-12: MANUAL + kill switch + hierarchy only — **switch field set not landed** |

### Secondary quiet (should land or explicit-defer before build)

| ID | Quiet requirement | Notes |
|---|---|---|
| **FR-10** | Qualification may apply **optional minimum Assessment Confidence** (display/log until Campaign sets it) | AD-2 stores `qualification`; AD-5 never defines Qualification rule or min-confidence hook |
| **FR-12 / glossary** | Observations distinguish **fact vs inference vs recommendation** where claims policy applies; unsupported legal/compliance claims prohibited | Outreach agent + AD-6 chain only; no claims-policy / fact-vs-inference invariant |
| **FR-11** | Contact Candidates carry **source + verification state**; missing named contacts ≠ FAILED | Lifecycle OK; verification-state field not called out on ContactCandidate |
| **NFR §6** | **Conservative rate/cost controls** (beyond CRM retry-after) | Only CRM rate-limit in AD-9 |
| **Addendum §2 / ADR-002** | **Separate Git monorepo** from Auda product repos | Structural seed implies monorepo; **boundary vs Auda product repos** unstated |
| **Addendum §2 / ADR-020** | **Cursor CLI** preferred operator/dev interface | CLI present; Cursor preference absent (may defer) |
| **PRD §5.2** | Persona *hypotheses* may appear in research; **named** enrichment in CONTACT_RESEARCH | CONTACT_RESEARCH-before-SCORING present; research-vs-contact split for personas not stated |
| **SM-1 / SM-6** | Reliability / claims quality targets (95%, &lt;2%) | Architecture need not own numbers; worth explicit “product metric, not spine invariant” deferral — currently silent |

### Explicitly covered (not quiet)

Lifecycle + PARTIAL queue semantics (AD-3); CRM sync orthogonal + worker (AD-4/9); typed Signals + dual scores + Confidence v1 bounds (AD-5); Evidence chain + FR-25 (AD-6); assess CLI/API path (AD-8); V0.1B discovery hooks only (AD-10); no email send (AD-11); MANUAL + policy hierarchy + secrets (AD-12); FR-26 deferred; stack/ADR locks largely ratified.

---

## 2. Contradictions

### Hard contradictions

**None.** Spine does not invert PRD lifecycle order, dual-score separation, CRM independence, V0.1A-before-V0.1B, or no-send.

### Soft tensions (not hard fails; fix or clarify)

| # | Tension | Detail |
|---|---|---|
| T1 | **Stricter than PRD on LLM confidence** | PRD FR-9b allows LLM self-report as a *mapped* formula input; AD-5 v1 **excludes** it entirely. Compatible subset — label as intentional v1 tightening, not drift. |
| T2 | **CRM sync after FAILED** | AD-8 sequence emits `crm.sync.requested` after READY_FOR_REVIEW **or PARTIAL or FAILED**. PRD emphasizes sync for completed intelligence packages; FAILED is “not reviewable as a scored package.” Clarify whether FAILED still syncs (status-only) or only PARTIAL/READY+. |
| T3 | **State-diagram coverage vs §5.2** | Diagram omits exception exits from `RESEARCHED` / `SCORED` (PRD: exception states from in-progress). Happy path + major exceptions OK; incomplete vs normative “may enter from in-progress.” |
| T4 | **Addendum control plane vs spine diagram** | Addendum lists **Approval** beside Campaign/Policy/Registry; spine control subgraph omits Approval (same root as quiet FR-15). |
| T5 | **FR-24 naming** | Spine binds `FR-24-hooks` while PRD FR-24 is V0.1B connectors. Intent (AD-10) aligns; rename/annotate to avoid epic confusion. |

---

## 3. Verdict

### **FAIL** (not ready to finalize)

**Why:** No hard PRD contradictions, but **five load-bearing quiet gaps** remain unbound in the spine: **Approval record + invalidation (FR-15)**, **AI cost on Execution Trace (FR-16)**, **identity-resolution policy (FR-4)**, **V0.1A Campaign YAML acceptance subset (FR-1)**, and **autonomy switch field model (addendum §6 / FR-19)**. These are build-substrate decisions (entities, control-plane shape, acceptance contracts), not companion-doc polish.

### Fix bar for PASS

1. Add **AD (or AD-2/AD-11 extension)** for Approval durability + invalidation; put Approval on control diagram + ER.  
2. Specify Execution Trace **cost/usage fields + attribution dimensions** (FR-16) under conventions or AD-7.  
3. State **FR-4** matching rule on Company resolve path (AD-8 or AD-2).  
4. Enumerate **FR-1 V0.1A YAML subset** under Config conventions (or AD-10/Campaign).  
5. Land addendum §6 **autonomy switch fields** under AD-12 (even if all false/MANUAL in V0.1A).  
6. Optionally clarify T1–T3 in one sentence each.

---

## Traceability snapshot

| PRD area | Spine landing |
|---|---|
| FR-1 Campaign | Partial — versioning yes; acceptance subset **no** |
| FR-2 / UJ-1 assess | AD-8 |
| FR-3 manual seed | AD-8 / AD-10 |
| FR-4 identity | **Quiet miss** |
| FR-5 twin freshness | Conventions + AD-5 Freshness |
| FR-6–8 research/Evidence/Signals | AD-5, AD-6 |
| FR-9 / FR-9b | AD-5 |
| FR-10 Qualification | Field only; min-confidence **quiet** |
| FR-11–12 contacts/draft | AD-3, AD-8, AD-11; claims/fact-vs-inference weak |
| FR-13 CRM | AD-4, AD-9 |
| FR-14 Reviewer view | Deferred after gate (OK) |
| FR-15 Approval | **Quiet miss** |
| FR-16 Trace + cost | Trace yes; **cost quiet** |
| FR-17–18 retry/audit | AD-3, AD-7, AD-9, idempotency |
| FR-19–20 autonomy/policy | AD-12 partial vs addendum §6 |
| FR-21–23 / FR-26 deferred | AD-11, AD-10, Deferred table |
| FR-24 V0.1B | AD-10 hooks |
| FR-25 reproducibility | AD-6 |
| Addendum stack/ADRs | Stack + paradigm largely aligned |

---

*End of reconcile notes.*
