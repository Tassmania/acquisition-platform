# Source-pack reconcile vs amended PRD + addendum

**Date:** 2026-08-15  
**Targets:** `prd.md`, `addendum.md`  
**Sources:** DOC-001, docs/README, DOC-006, DOC-007 + user amendments (V0.1A/B, lifecycle, UNKNOWN, dual scores, freshness, CRM independence, reproducibility, ADR-021/022)

Verdict: **Sources are reconciled.** User amendments and V0.1 cuts are intentional. Remaining issues are open questions / small UX–domain ambiguities, not missing product intent.

---

## 1. Intentional deltas from DOC-001 (OK — keep)

| Delta | DOC-001 / pack | Amended PRD stance | Why OK |
|---|---|---|---|
| Discovery phasing | FR-01 single capability; V0.1 = domain in → prospect out | **FR-3** seed (V0.1A) + **FR-24** 2–3 connectors (V0.1B) + **FR-26** large-scale deferred | Preserves product purpose without blocking the vertical slice |
| Workflow order | Research → score → **contact** → draft | Canonical path: **CONTACT_RESEARCH before SCORING** | Contactability is in Auda Scoring Profile (DOC-006) |
| Signals | Example booleans / medium bands | Typed values + **UNKNOWN ≠ FALSE** (FR-8, ADR-021) | Fixes false negatives from thin evidence |
| Scoring | Single opportunity score | **Opportunity Score + Assessment Confidence** (FR-9 / FR-9b) | Separates attractiveness from evidence sufficiency |
| CRM | Sync as part of outcome; README “stores in CRM” | **CRM Sync Status orthogonal**; failure does not invalidate Assessment (FR-13, ADR-022) | Demo path still attempts sync; outage ≠ re-research |
| Send | “Sending optional until V0.3” | **No send in V0.1**; FR-21–23 deferred | Tighter, safer MVP |
| Approval verbs | pause / suppress / block company | Approve / reject / **Irrelevant** / re-run / edit draft | Enough for no-send Reviewer; suppression loops belong with email |
| Success metrics | Business funnel (reply, demo, MRR) primary | Engineering quality metrics primary; funnel **secondary/deferred** | No send ⇒ reply/MRR not V0.1 gates |
| Lifecycle / partials | Implied durable workflow only | Explicit states + PARTIAL/FAILED rules + CLI/API (FR-2) | Makes “what done means” testable |
| Freshness / reproducibility | Twin + audit only | **observed_at / freshness** (FR-5); **FR-25** decision-path versions | Amendments; addendum maps ADR-021/022 |
| Tech / Auda reference | Mixed into product narrative | Stack + Auda Chile in **addendum** / DOC-006 | Keeps PRD product-level |

Addendum §1 FR mapping and §2 ADR locks correctly absorb README baseline tech and DOC-007 autonomy switches without bloating the PRD body.

---

## 2. Real gaps (≤5) that could block UX / architecture

Only items that would force inventing product semantics without a PRD answer:

1. **Assessment Confidence formula undefined**  
   PRD Open Q6 / `[ASSUMPTION]` on inputs. UX can show dual numbers; architecture cannot implement Qualification gates or NFR “evidence-derived confidence” without inventing the formula. **Blocks:** scoring service + Reviewer interpretation copy.

2. **PARTIAL vs Sales Reviewer queue**  
   Acceptance treats PARTIAL as a valid completed outcome; FR-14 consequences only name READY_FOR_REVIEW + review terminals. Unclear whether PARTIAL enters Rodrigo’s queue and which actions apply. **Blocks:** Reviewer UX + lifecycle→UI mapping.

3. **CRM lifecycle ↔ CRM object/stage map**  
   Open Q3. Intelligence completion is defined; adapter still needs product-approved stage mapping for READY_FOR_REVIEW / APPROVED / REJECTED / IRRELEVANT / sync failure. **Blocks:** CRM adapter design (not Assessment completion).

4. **V0.1B connector allowlist uncleared**  
   Open Q1; DOC-006 candidate classes only. **Blocks:** V0.1B epic / discovery job model — **not** V0.1A slice. Gate already stated.

5. **Contact-level do-not-contact / suppress (DOC-007 §9) vs company IRRELEVANT**  
   No send in V0.1 softens urgency, but domain model / Reviewer actions lack contact-level suppression if twin must anticipate later send. **Soft block** for domain + Reviewer action set if architecture wants send-ready entities now.

Non-gaps (do not treat as PRD holes): DOC-006 provisional weights/signals (config); Law 21.719 citation TODO (DOC-006 + Open Q7); Platform Admin as SaaS persona (local/config-first intentional); README “must store in CRM” (superseded by ADR-022).

---

## 3. Qualitative ideas dropped or deferred (not required in PRD body)

| Idea (source) | Disposition |
|---|---|
| Full Email → Reply → Follow-up as V0.1 core path (README / DOC-001) | Deferred FR-21–23; model-only |
| Pause contact / suppress contact / block company (DOC-001 FR-10) | Collapsed to Irrelevant + reject + re-run |
| Unsubscribe / pending-follow-up cancel loop (DOC-007 §9) | Deferred with send/reply |
| Calibration through reply→won→revenue (DOC-006 §10) | Deferred post-email; secondary metrics listed |
| Business KPIs as V0.1 primary success (DOC-001 §10) | Deferred; engineering metrics gate V0.1 |
| Platform Administrator UX (DOC-001 §4) | Operator/engineer + YAML; no admin UI |
| “Future commercial discovery providers” (FR-01) | With FR-26 large-scale discovery |
| Stateless workers / full event-envelope / Cloud Run sizing (DOC-001 NFR / DOC-002) | Architecture/addendum, not PRD FRs |
| Provisional score weights as immutable law (DOC-006) | Explicitly rejected for PRD body (addendum §10) |

---

## 4. Source coverage checklist

| Source | Coverage in PRD/addendum |
|---|---|
| DOC-001 FRs 01–16 | Mapped (addendum §1); V0.1 subsets + amendments applied |
| docs/README vision, tech, first milestone | Vision/NFRs + addendum §2; CRM success softened per ADR-022 |
| DOC-006 Auda Chile | Addendum §5; citations stay in DOC-006 |
| DOC-007 governance | FR-19, FR-20, FR-15, FR-18; switch list in addendum §6 |
| User amendments | Present throughout PRD §§1,4–10 + ADR-021/022 in addendum |

---

## 5. Recommended next resolves (outside this reconcile)

1. Architecture proposal for Assessment Confidence inputs/formula → close Open Q6.  
2. UX: PARTIAL in/out of Reviewer queue and allowed actions.  
3. Product+CRM: stage map for lifecycle + sync failure (Open Q3).  
4. Before V0.1B: terms-clear 2–3 Chilean sources (Open Q1).  
5. Optional domain note: contact-level DNC stub vs company IRRELEVANT only for V0.1.
