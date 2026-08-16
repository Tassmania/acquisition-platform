# PRD Quality Review — Auda AI Customer Acquisition Platform

**Reviewed:** `prd.md` + `addendum.md` (2026-08-15 draft)  
**Rubric:** `.agents/skills/bmad-prd/assets/prd-validation-checklist.md`  
**Lens:** Decision-readiness for architecture next (not polish)

## Overall verdict

**CONCERNS** — The PRD is strategically sharp and unusually honest about scope, trade-offs, and deferred work; V0.1A is clear enough to start architecture. What holds it back from PASS is a small set of product-bound gaps architecture should not invent alone: what “materially important” evidence means, how Assessment Confidence is constrained as product policy (not only an Open Question), and the minimum Campaign config surface required for the V0.1A acceptance gate. Fix those (or explicitly own them as architecture proposals with PM ratification) before locking domain models and scoring services.

## Decision-readiness — adequate

Trade-offs are stated as decisions, not smoothed: CONTACT_RESEARCH before SCORING (§5.2), dual Opportunity Score vs Assessment Confidence (FR-9 / FR-9b, ADR-021), CRM sync orthogonal to Assessment completion (FR-13, ADR-022), V0.1B gated on V0.1A (§9.2), no send in V0.1. Addendum §8 documents rejected options with rationale. Open Questions (§13) are mostly real (connectors, auth, CRM mapping, confidence formula, retention, DOC-006 citations)—not rhetorical.

Architecture can start the V0.1A vertical slice from lifecycle semantics, FR-2 package contents, dual-score separation, and adapter boundaries. Risk: Open Q6 (“Exact formula/inputs for Assessment Confidence (architecture proposal required)”) correctly assigns mechanism to architecture but leaves almost no product acceptance bounds beyond glossary `[ASSUMPTION]` (coverage, freshness, source quality, UNKNOWN rates). Combined with undefined “materially important” Observations (FR-7 / SM-2), architects may invent product policy under the guise of a formula. CRM stage mapping (Open Q3) and discovery sources (Open Q1) block later slices, not V0.1A kickoff—if architecture sequences that way.

### Findings
- **high** Assessment Confidence lacks product-bound inputs for “done” (§13 Q6; Glossary Assessment Confidence; FR-9b) — Architecture is asked to propose the formula, but the PRD does not state must-include inputs, forbidden inputs (e.g. LLM self-score alone is already banned), or example calibration cases architecture must satisfy. *Fix:* Add 3–5 normative constraints + 2–3 worked examples (high score / low confidence; thin evidence; UNKNOWN-heavy), still leave exact weights to architecture.
- **medium** CRM lifecycle→object mapping unresolved (§13 Q3; FR-13) — Blocks CRM adapter design and Twenty field mapping (intentionally in addendum), not core assess pipeline. *Fix:* Either mark “architecture proposes; PM ratifies before Epic CRM” or add a one-row mapping draft for READY_FOR_REVIEW / APPROVED / REJECTED / IRRELEVANT / sync failure.
- **medium** V0.1B connector sources uncleared (§13 Q1; FR-24) — Acceptable if V0.1B stays hard-gated; becomes high if discovery architecture is started in parallel. *Fix:* Keep gate; optionally list candidate allowlist under evaluation so discovery job design can proceed abstractly.

## Substance over theater — strong

Vision is category-specific: evidence-first, explainable qualification; not lead volume or agent theater (§1). Differentiation is earned from Chile compliance / legal-brand risk (§2), not template novelty. Personas (Camila, Rodrigo, Elena) each drive a UJ and at least one FR path; Non-Users (§3.2) cut fake stakeholders. NFRs (§6) are product-shaped (typed UNKNOWN, dual scores, idempotent external actions, lifecycle ≠ CRM sync)—not “must be scalable/secure.” Success metrics are engineering/quality gates appropriate to a pre-send MVP, with counter-metrics (SM-C1–C3) that defend the thesis.

### Findings
- None material. Secondary metrics (§10) are intentionally untargetted; that is honesty, not theater.

## Strategic coherence — strong

Thesis is coherent: product-independent acquisition engine + Auda Chile reference configuration; prove inspectable assess slice (V0.1A), then basic automated discovery (V0.1B), defer send/scale/SaaS. Feature ordering follows that thesis (vertical slice → Reviewer → discovery → email later). Deferred FR-21–23 / FR-26 and Non-Goals (§8) prevent backlog-as-PRD. SM-1–SM-7 validate evidence, explainability, reliability, and discovery purpose—not vanity activity. Counter-metrics explicitly reject score theater and volume proxies.

### Findings
- None that threaten architecture sequencing. Hardening trigger “10–20 Assessments” (§7) is assumption-tagged and sufficient as a planning heuristic.

## Done-ness clarity — thin → adequate

Many FRs carry testable consequences and the V0.1A acceptance gate (§9.1) is one of the strongest sections. Lifecycle / PARTIAL / FAILED / CRM orthogonality tables (§5.2) give engineers concrete “done” for state machines. Weak spots are adjective or set-undefined requirements that will break story AC and NFR tests.

### Findings
- **high** “Materially important” Observations undefined (FR-7 consequences; SM-2 “100%”) — Coverage of an unbounded set is untestable; architecture cannot define Evidence schema completeness without a product rule for what must be evidenced. *Fix:* Define a V0.1A closed list (e.g. industry/geo, data-intensity proxy, privacy/compliance-related signals used in Scoring Profile, contactability) or “every Observation that contributes to a Signal used in Opportunity Score / Qualification.”
- **medium** FR-1 Campaign surface lists full commercial Campaign fields without V0.1A required subset (§5.1; §9.1 “Campaign YAML”) — Architects need a minimum schema for acceptance, not the full future Campaign. *Fix:* Mark required vs optional/deferred for V0.1A YAML (ICP, scoring profile, threshold, language, autonomy MANUAL, discovery sources stub, etc.).
- **medium** Soft “suitable for Sales Reviewer display” on company profile (FR-6) — UX and domain model need a field set. *Fix:* Reference Reviewer minimum fields already implied by FR-14, or list profile sections required in V0.1A.
- **low** FR-17 retry policy has no bounds (counts/backoff) — Acceptable to push to architecture if stated; today “basic error/retry” is vague for reliability stories. *Fix:* One sentence: “Architecture defines retry/backoff; product requires exhausted retries → FAILED/PARTIAL per §5.2.”

## Scope honesty — strong

Non-Goals (§8), deferred FR table (§5.12), V0.1 out-of-scope (§9.3), and explicit `[ASSUMPTION]` + §14 index are load-bearing. Risks (§12) name the real failure modes (hallucinated claims, discovery deferred forever, CRM-driven re-research, premature abstraction). Open-items density (~7 OQs + ~12 assumptions) fits a draft that feeds architecture—not a silent green-light-to-build. Commercialization, multi-tenant SaaS, send, and large-scale crawl are not smuggled into MVP.

### Findings
- **low** Open Q2 (auth) and Q5 (retention) should stay open but get owners/timing — Architecture needs retention hints for Evidence storage design sooner than commercialization. *Fix:* Tag “decide in architecture spike / before production data volume.”

## Downstream usability — adequate

Glossary (§4) is strong and used consistently across FRs/UJs/SMs (Assessment, Signal, Opportunity Score, Assessment Confidence, CRM Sync Status, Digital Twin). UJs have named protagonists. Addendum maps DOC-001 → PRD FRs, locks ADRs, and hands off cleanly to UX / architecture / epics. Chain-top shape is correct for BMAD next steps.

Friction for extractors: FR ID order is non-contiguous (FR-9b; FR-24/25/26 interleaved with deferred FR-21–23); FR-25 appears in §5.2 before FR-24 in §5.3. CRM Sync Status naming drifts slightly (glossary PENDING/SUCCEEDED/FAILED vs `CRM_SYNC_*` in §5.2). Assumptions Index paraphrases some inline tags rather than quoting them 1:1—mostly roundtrips, not broken.

### Findings
- **low** FR ID / naming continuity (FR-9b, FR-21–26 ordering; CRM_SYNC_* vs glossary) — Will confuse epic tracing if not normalized. *Fix:* Freeze ID list in addendum mapping table as canonical; align enum names in one pass.
- **low** Assumptions Index vs inline wording — e.g. persona names assumption in §14 without matching inline tag form everywhere. *Fix:* Mechanical roundtrip pass before story creation.

## Shape fit — strong

Internal/reference-customer B2B platform with a meaningful Reviewer UX: UJs + capability FRs + lifecycle semantics are the right shape—not consumer UJ theater and not a pure ops runbook. Brownfield docs/ADR pack is referenced accurately via addendum rather than dumping stack into the PRD body. Chain-top (UX → architecture → stories) justifies the formality present; Campaign Admin UI correctly deferred so UX stays minimal Reviewer-focused.

### Findings
- None. Do not add more personas or a visual-builder journey.

## Mechanical notes

- **Glossary:** Generally consistent; watch “CRM Sync Status” vs `CRM_SYNC_*` enum prefixes; “Qualification” pass/fail vs band left intentionally flexible.
- **IDs:** FR-1…FR-20 core; FR-9b extension; FR-21–23 deferred; FR-24 V0.1B; FR-25 reproducibility; FR-26 large-scale deferred. Contiguous uniqueness OK; document order ≠ numeric order.
- **Cross-refs:** ADR-021/022, DOC-006, addendum vendors—resolve. Source FR-01–16 mapping in addendum §1 is useful.
- **Assumptions Index:** Present (§14); mostly matches inline; tighten exact string roundtrip.
- **UJ protagonists:** Camila (UJ-1, UJ-1b), Rodrigo (UJ-2), Elena (UJ-3)—all named with context.
- **Required sections for stakes:** Vision, users/UJs, glossary, FRs with consequences, NFRs, constraints, non-goals, MVP gates, SMs + counters, risks, open questions, assumptions—present and appropriate for architecture handoff.

---

## Architecture go / no-go summary

| Slice | Ready? | Blockers / conditions |
|---|---|---|
| V0.1A assess pipeline + lifecycle + dual scores + evidence model | **Go with conditions** | Define “materially important”; bound Assessment Confidence inputs/examples; freeze V0.1A Campaign YAML required fields |
| Sales Reviewer (minimal) | **Go** | Auth can remain local/shared assumption; profile fields via FR-14 |
| CRM adapter | **Conditional** | Open Q3 mapping before implementation stories |
| V0.1B discovery | **Hold** | Open Q1 source clearance; keep hard gate |

**Recommended overall next step:** Proceed to `bmad-architecture` for V0.1A, with a short PRD patch (or architecture spike + PM ratification) on materiality, confidence bounds, and Campaign YAML minimum—then treat CRM mapping and connectors as gated follow-ons.
