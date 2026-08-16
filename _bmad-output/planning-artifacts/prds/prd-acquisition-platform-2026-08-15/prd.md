---
title: "Auda AI Customer Acquisition Platform"
status: final
created: "2026-08-15"
updated: "2026-08-15"
---

# PRD: Auda AI Customer Acquisition Platform

*Working title confirmed against docs pack v0.1, Fast-path clarifications, and amendment review (2026-08-15).*

## 0. Document Purpose

This PRD defines **what** the acquisition platform must do for V0.1 (split as **V0.1A** / **V0.1B**) and which product boundaries must stay clean for later commercialization. It is the planning spine for UX (minimal Sales Reviewer), architecture, epics, and stories.

Source inputs live in `docs/` (DOC-001–010, ADRs, examples). **Tech stack, adapters, and ADR decisions** are captured in `addendum.md` — not duplicated here as requirements. Capability IDs (FR-*) are stable references for downstream work.

Assumptions are tagged `[ASSUMPTION]` inline and indexed in §14.

## 1. Vision

Build an AI-native B2B **customer acquisition platform** that **finds and converts** a configured market into **qualified sales opportunities** — not raw lead volume, not agent theater, and not ungoverned outbound spam.

Auda Systems is the **first reference customer**, using the Platform to identify Chilean organizations for Auda’s Law 21.719 compliance offering. Auda-specific ICP, signals, scoring, personas, and Spanish messaging live in **campaign configuration and reference modules**. The platform core — discovery, research, evidence, signals, deterministic scoring, contacts, drafts, CRM, workflow, and autonomy — stays **product-independent** so commercialization later does not require a rewrite.

**V0.1A** proves the inspectable assessment vertical slice (manually seeded domain → evidence-backed Assessment ready for review, with CRM sync attempted). **V0.1B**, gated on V0.1A acceptance, adds basic automated discovery so the product purpose — automatically finding prospective customers — is not deferred into “someday.” Large-scale continuous market crawling remains later. Humans stay in control; **no email send** in V0.1.

## 2. Why Now

Auda’s reference market is driven by Chile’s evolving data-protection regime (Law 21.719) and the resulting compliance-readiness buying window. Precise statutory dates, agency powers, and fine schedules belong in the **Auda Chile reference documentation** (`docs/docs/DOC-006-auda-chile-reference.md`) and must be cited from authoritative Chilean sources—not treated as generic Platform requirements. Generic “AI SDR” tools that invent compliance claims create legal and brand risk; this product’s differentiator is **evidence-first, explainable qualification** with human approval before any external action.

## 3. Target User

### 3.1 Jobs To Be Done

- **As Auda sales leadership:** continuously convert a Chilean ICP into reviewable, scored opportunities with less analyst grind per company — including automated discovery of candidates, not only scoring of known domains.
- **As Sales Reviewer:** decide quickly whether a company is worth pursuing — seeing *why* (evidence → signals → scores → draft), not a black-box rank — and seeing when evidence is thin vs when the opportunity itself is weak.
- **As Campaign Administrator (config-first in V0.1):** encode ICP, scoring, and messaging policy once so assessments stay consistent.
- **As Platform Engineer:** ship `assess_company(domain, campaign)` end-to-end before abstracting a generic agent marketplace; then add discovery connectors without rewriting the slice.
- **As future platform customer (non-goal for V0.1 UX):** reuse the same engine for other products/markets without forking the core. `[ASSUMPTION: commercialization is post–V0.1; no external-customer UX in MVP.]`

### 3.2 Non-Users (v1)

- External SaaS tenants / multi-org self-serve buyers.
- Fully autonomous SDRs that send without review.
- Legal counsel expecting automated “you are violating Law 21.719” determinations.
- Teams needing a visual workflow/agent designer.

### 3.3 Key User Journeys

Working personas retained: **Camila** (GTM Engineer / Operator), **Rodrigo** (Sales Reviewer), **Elena** (Campaign Owner).

- **UJ-1. Camila assesses one Chilean domain from the CLI.**
  - **Persona + context:** Camila validates the V0.1A vertical slice.
  - **Entry state:** Local stack up; campaign `auda-chile-21719` configured in YAML.
  - **Path:** Runs `acquisition assess --domain example.cl --campaign auda-chile-21719` → waits for Assessment to reach a terminal intelligence state → inspects Opportunity Score, Assessment Confidence, Signals (including UNKNOWN), draft excerpt → confirms Assessment persisted; CRM sync may still be pending/retrying.
  - **Climax:** She can answer “why this score?” and “how sure are we?” separately.
  - **Resolution:** Ready for human review. **Edge:** unreachable site → PARTIAL or FAILED per §5.2 rules — never a fabricated qualified score from empty evidence.

- **UJ-1b. Camila runs discovery that seeds the assessment queue. (V0.1B)**
  - **Persona + context:** After V0.1A acceptance, Camila enables 2–3 authorized Chilean discovery connectors.
  - **Path:** Runs discovery for Campaign → Companies seeded → Assessments enqueued → same assess pipeline as UJ-1.
  - **Climax:** New prospects appear without manual domain typing for every company.
  - **Edge:** Connector terms/access failure → discovery job FAILED/PARTIAL; no scrape of restricted platforms.

- **UJ-2. Rodrigo reviews a scored prospect in the Sales Reviewer UI.**
  - **Persona + context:** Rodrigo works the review queue after CLI/API slice works.
  - **Entry state:** Authenticated to Reviewer UI `[ASSUMPTION: single-user / shared local auth acceptable for V0.1]`.
  - **Path:** Reads company profile → Opportunity Score + Assessment Confidence + explanations → Signals (typed values) → Evidence → contacts → edits Spanish draft → Approve / Reject / mark Irrelevant / re-run.
  - **Climax:** Approval recorded against exact draft payload; **no email sent**.
  - **Resolution:** Review decision persisted; CRM sync updated when available. **Edge:** high Opportunity Score + low Assessment Confidence → treat as “needs more research,” not automatic pursuit.

- **UJ-3. Elena encodes Auda Chile campaign policy in config.**
  - **Persona + context:** Campaign owner tuning ICP/scoring without Campaign Admin UI.
  - **Path:** Edits versioned YAML → Camila re-runs fixed domain set → compares score/confidence/draft deltas.
  - **Climax:** Config version attributable on each Assessment.
  - **Resolution:** Calibration via config, not buried agent code.

## 4. Glossary

- **Platform** — Product-independent acquisition engine (discovery, research, evidence, signals, scoring, agents, CRM/comms adapters, policy).
- **Reference implementation** — Auda Chile / Law 21.719 configuration and modules layered on the Platform.
- **Campaign** — Versioned market configuration: product/offer, geography, languages, ICP/exclusions, industries/size bands, personas, discovery sources, scoring profile, qualification threshold, outreach/follow-up/autonomy policies, limits, status.
- **Company** — Canonical organization identity; evolves as a **Digital Twin**, not a flat per-run lead.
- **Assessment** — One execution of research→contacts→score→draft (and later send) for a Company under a Campaign, with an explicit lifecycle (§5.2).
- **Assessment Lifecycle State** — Business state of intelligence generation and review (distinct from CRM Sync Status).
- **CRM Sync Status** — Independent side-effect status of pushing Assessment outcomes to CRM. Canonical enum: `CRM_SYNC_PENDING` | `CRM_SYNC_SUCCEEDED` | `CRM_SYNC_FAILED`. Does not redefine Assessment completion.
- **Evidence** — Stored provenance for a material claim: source, observation/verification timestamps, extractor/version, confidence, fingerprint or stable reference.
- **Observation** — Structured finding derived from Evidence (fact vs inference distinguished where claims policy requires).
- **Signal** — Normalized attribute with a **typed value** and confidence (not a silent boolean). Absence of evidence yields **UNKNOWN**, not FALSE.
- **Scoring Profile** — Versioned, deterministic rules mapping Signals → Opportunity Score and contributing to Assessment Confidence policy (AI may propose Signals; AI does not hide score arithmetic).
- **Opportunity Score** — How attractive the Company is as a prospect under the Campaign (0–100 unless Campaign defines otherwise), plus explanation of contributing Signals and Scoring Profile version.
- **Assessment Confidence** — How sufficient and reliable the Evidence is to support the Opportunity Score and material Signals — independent of attractiveness. Computed per FR-9b bounds (coverage, uncertainty mix, evidence strength, freshness); not LLM self-report alone.
- **Qualification** — Pass/fail (or band) vs Campaign rules; may incorporate Opportunity Score threshold and minimum Assessment Confidence.
- **Contact Candidate** — Persona and/or named person/contact point with source and verification state.
- **Outreach Draft** — Structured, evidence-backed personalized message in Campaign language; not sent until a later milestone.
- **Approval** — Recorded human decision on a specific draft/action payload.
- **Sales Reviewer** — Human who reviews Assessments and records Approvals.
- **Autonomy Mode** — MANUAL | ASSISTED | AUTONOMOUS policy posture for external actions.
- **External Action** — Side effect leaving the platform boundary.
- **CRM Sync** — Adapter-mediated persistence of companies, people, activities, opportunity state; retryable independently of Assessment intelligence completion.
- **Execution Trace** — Runtime attribution: agent/version, model/provider, prompt/config version, correlation ID, status, estimated AI usage/cost.
- **Decision Reproducibility** — Assessment retains enough versions and source references to reconstruct the decision path for Signals, scores, Qualification, and Outreach Draft (not byte-identical LLM replay).

## 5. Features

### 5.1 Campaign Configuration

**Description:** Operators define how a market is discovered, researched, scored, and messaged. Realizes UJ-3. V0.1 uses versioned YAML/files; Campaign Admin UI is out of MVP.

**Functional Requirements:**

#### FR-1: Campaign configuration surface

Campaign Administrator can create and version a Campaign with: product/offer, geography, languages, ICP/exclusions, industries/size bands, personas, discovery sources, Scoring Profile, qualification threshold (and optional minimum Assessment Confidence), outreach templates/policies, follow-up policy, Autonomy Mode / action policies, daily/weekly limits, status. Realizes UJ-3.

**V0.1A required YAML subset (acceptance):** Campaign `id` + version; geography; language; Autonomy Mode = MANUAL; Scoring Profile id/version (or inline profile); qualification threshold; target personas list; outreach language + messaging policy reference (no-unsupported-legal-claims); optional `minimum_assessment_confidence` (may be unset = display-only). Discovery source list required for V0.1B, optional empty in V0.1A.

**Consequences (testable):**
- Assessment records the Campaign id and config version used.
- Changing weights/personas/thresholds requires a new config version visible on subsequent Assessments.
- V0.1A acceptance Campaign file contains the required subset above.

**Out of Scope (V0.1):** Campaign Admin UI; multi-tenant campaign isolation beyond single-operator files.

### 5.2 Assessment Lifecycle, Partials, and Entry (CLI + API)

**Description:** Product-level state machine and entry points. Realizes UJ-1. Architecture implements transitions; it does not invent these semantics.

#### Assessment Lifecycle States (business meaning)

Happy path (canonical order):

```text
CREATED
  → RESEARCHING
  → RESEARCHED
  → CONTACT_RESEARCH
  → SCORING
  → SCORED
  → DRAFTING
  → READY_FOR_REVIEW
  → APPROVED | REJECTED | IRRELEVANT
```

**Challenge accepted vs earlier draft order:** CONTACT_RESEARCH runs **before** SCORING in the canonical path because Auda’s Scoring Profile includes contactability/persona availability. Named Contact Candidates (or explicit UNKNOWN contactability) must be available as Signals before deterministic scoring. Persona *hypotheses* without named people may still be produced during research; named enrichment occurs in CONTACT_RESEARCH.

Terminal / exception states (may be entered from in-progress states per rules below):

| State | Meaning |
|---|---|
| **PARTIAL** | Useful intelligence produced, but material gaps remain; Opportunity Score may be emitted only with explicit gaps and typically depressed Assessment Confidence — never by treating missing evidence as negative evidence. **PARTIAL Assessments appear in the Sales Reviewer queue** (same as READY_FOR_REVIEW) so humans can decide pursue / enrich / discard. |
| **FAILED** | Unrecoverable failure after retries (e.g. repeated LLM/tool failure); no trustworthy completed score/draft package. Not reviewable as a scored package. |
| **CANCELLED** | Operator or system cancelled the Assessment before completion. |

Review terminal states **APPROVED / REJECTED / IRRELEVANT** apply after READY_FOR_REVIEW (and may also be applied from PARTIAL after human review).

**CRM Sync Status** (orthogonal): `CRM_SYNC_PENDING` | `CRM_SYNC_SUCCEEDED` | `CRM_SYNC_FAILED`. An Assessment may be READY_FOR_REVIEW (or APPROVED, etc.) while CRM sync is pending/failed.

#### Partial / failure rules (normative)

| Situation | Expected outcome |
|---|---|
| Website unavailable, but reliable company information exists elsewhere | May continue as **PARTIAL** (or proceed) using alternate authorized sources; Signals for web-only facts → **UNKNOWN** where unsupported. |
| Insufficient evidence for major Signals | **PARTIAL**; major Signals **UNKNOWN**; do not invent FALSE; Qualification typically fails or is held for low Assessment Confidence. |
| Recoverable LLM/tool failure | Retry per FR-17; exhausted retries → **FAILED**. |
| Contact not found | Assessment may still reach READY_FOR_REVIEW; contactability Signal reflects UNKNOWN/absence; Outreach Draft may be persona-level. |
| CRM unavailable | Assessment intelligence may still complete; CRM Sync Status = FAILED/PENDING; **do not** re-run research solely because CRM failed. |

**Absence of evidence must not automatically become negative evidence.** UNKNOWN ≠ FALSE.

**Functional Requirements:**

#### FR-2: Assess company by domain

Operator can start an Assessment for a company domain under a Campaign (CLI: `acquisition assess --domain <domain> --campaign <id>`; API: `POST /api/v1/assessments`). Realizes UJ-1.

**Consequences (testable):**
- Same application service serves CLI and API.
- Lifecycle states above are recorded on the Assessment.
- Completed intelligence package includes Company, Evidence, Observations, typed Signals, Opportunity Score + explanation, Assessment Confidence, Qualification, Contact Candidates (if any), Outreach Draft, Execution Trace, and decision-reproducibility metadata.
- Unreachable/invalid primary site does not invent a high-confidence qualified score from empty evidence.

#### FR-25: Decision-path reproducibility

Each Assessment records sufficient version information and source references to reconstruct how Signals, Opportunity Score, Assessment Confidence, Qualification, and Outreach Draft were produced (Campaign/config version, Scoring Profile version, agent/prompt/model versions, Evidence references). Not a requirement for byte-identical LLM reproduction.

**Consequences (testable):**
- Given an Assessment record, an engineer can identify the config/versions/sources that produced each material output.

### 5.3 Company Identity, Digital Twin, and Discovery

**Description:** Stable identity; evolving twin; discovery tiers. Realizes UJ-1, UJ-1b.

**Functional Requirements:**

#### FR-3: Company discovery — manual seed (V0.1A)

Platform accepts manual seed / domain input and creates or matches a Company. Maps source FR-01 (seed path).

**Consequences (testable):**
- Domain input creates/matches Company and can start Assessment.
- V0.1A acceptance does **not** require automated connectors.

#### FR-4: Identity resolution

Platform normalizes and deduplicates Companies using deterministic identifiers first, confidence-based matching second. Maps FR-02.

**Consequences (testable):**
- Re-assessing the same domain updates the same Digital Twin.

#### FR-5: Digital Twin with freshness

Platform maintains an evolving Company representation across Assessments. Evidence, Observations, Contact Candidates, and derived Signals retain observation/verification timestamps so stale intelligence can be identified and refreshed. V0.1 requires at least **observed_at** (or equivalent) on material Evidence/Observations/Signals; **last_verified_at** and/or **stale_after** (or Campaign-defined freshness policy) must be representable. Maps FR-05 + freshness amendment.

**Consequences (testable):**
- Subsequent Assessments enrich the same Company with attributable history.
- Stale items can be detected for refresh without full archaeological guesswork.

#### FR-24: Basic automated discovery (V0.1B)

After V0.1A acceptance, V0.1 includes at least **2–3 authorized Chilean discovery connectors** that automatically seed Companies into the Assessment pipeline for a Campaign. Realizes UJ-1b. Maps source FR-01 (connector path).

**Consequences (testable):**
- Discovery run produces Company seeds and enqueued Assessments without per-company manual domain entry.
- Connectors are allowlisted; terms/authorization verified before coding.
- V0.1B is **gated** on V0.1A acceptance (no parallel scope that blocks the vertical slice).

#### FR-26: Large-scale / continuous discovery (deferred)

Large-scale continuous market crawling, hundreds of connectors, and always-on market coverage remain **deferred** past V0.1.

### 5.4 Research and Intelligence

**Functional Requirements:**

#### FR-6: Company intelligence

Platform analyzes websites and authorized public information to produce structured Observations (business model, data intensity, geography, technologies, customer interaction, privacy/compliance signals, organizational characteristics). Maps FR-03.

**Consequences (testable):**
- Assessment includes a company profile suitable for Sales Reviewer display.
- Research uses only public/authorized/user-provided/contractual sources.

### 5.5 Evidence and Provenance

**Functional Requirements:**

#### FR-7: Evidence and provenance

Every **materially important** acquisition Observation stores Evidence: source, timestamps (per FR-5), extractor/version, confidence, and content fingerprint or stable source reference. Maps FR-04.

**Definition — materially important Observation:** any Observation that (a) supports a Signal referenced by the Campaign Scoring Profile, (b) supports a claim used in the Outreach Draft, or (c) is shown on the Sales Reviewer company profile as a decision-relevant fact. Non-material debug/telemetry notes are exempt from the 100% Evidence gate.

**Consequences (testable):**
- **100%** of materially important Observations have Evidence/provenance.
- Reviewer can navigate Score → Signal → Observation → Evidence → Source.

### 5.6 Signals, Dual Scores, and Qualification

**Description:** Typed Signals; Opportunity Score ≠ Assessment Confidence. Realizes UJ-1, UJ-2. See ADR-021.

**Functional Requirements:**

#### FR-8: Typed signal extraction

Platform converts Observations into normalized Signals with a typed value and confidence. Conceptual value space includes at least: **TRUE | FALSE | UNKNOWN | LIKELY | UNLIKELY** (or equivalent typed value + confidence). Absence of evidence → **UNKNOWN**, not FALSE. Maps FR-06 + signal amendment.

**Consequences (testable):**
- Signals list value + confidence and supporting Observations/Evidence.
- Scoring Profile defines how UNKNOWN/LIKELY/UNLIKELY affect Opportunity Score and Assessment Confidence — uncertainty is not silently coerced to FALSE.

#### FR-9: Deterministic Opportunity Score

Platform computes **Opportunity Score** (prospect attractiveness) via Scoring Profile over Signals; AI does not perform hidden score arithmetic. Maps FR-07.

**Consequences (testable):**
- **100%** of Opportunity Scores identify contributing Signals and Scoring Profile version.
- Thin evidence does **not** automatically force a low Opportunity Score solely because crawlers found little; low evidence sufficiency is expressed as Assessment Confidence (FR-9b).

#### FR-9b: Assessment Confidence

Platform computes and stores **Assessment Confidence** as a separate dimension from Opportunity Score (evidence sufficiency/reliability).

**V0.1A product policy (bounds for architecture — not LLM vibes):** Assessment Confidence is a 0–100 (or 0–1) measure derived deterministically from at least:
1. **Coverage** — fraction of Scoring Profile–required Signals that are not UNKNOWN.
2. **Uncertainty mix** — share of material Signals that are LIKELY/UNLIKELY vs TRUE/FALSE.
3. **Evidence strength** — presence of Evidence on materially important Observations (FR-7) and source-class weighting if Campaign defines source tiers.
4. **Freshness** — penalty when material items exceed Campaign `stale_after` / freshness policy (FR-5).

Exact weights/formula are an architecture deliverable inside these bounds; must be versioned with the Scoring Profile or Campaign. LLM self-reported confidence may be an input feature only if explicitly mapped by that versioned formula — never the sole score.

**Consequences (testable):**
- Reviewer UI and CLI summary show both Opportunity Score and Assessment Confidence.
- Re-running with identical Evidence/Signals/config yields the same Assessment Confidence (deterministic given inputs).
- Example interpretation: Opportunity Score 88 with Assessment Confidence 61% ≠ Opportunity Score 61.

#### FR-10: Qualification

Platform marks Qualification using Campaign rules over Opportunity Score (and optionally minimum Assessment Confidence).

**Consequences (testable):**
- Threshold/config changes alter Qualification on re-run without code change.
- Low Assessment Confidence can block or band Qualification even when Opportunity Score is high. `[ASSUMPTION: Auda Campaign will set a minimum confidence once calibrated; until then confidence is displayed and logged.]`

### 5.7 Contacts and Outreach Draft

**Functional Requirements:**

#### FR-11: Contact discovery

Platform identifies likely buyer personas and, where legitimate sources allow, named decision makers / business contact points with source and verification state. Maps FR-08. Runs in CONTACT_RESEARCH before SCORING in the canonical lifecycle.

**Consequences (testable):**
- Missing named contacts does not force FAILED; Signals reflect UNKNOWN/absence as appropriate.
- Contact Candidates show verification state.

#### FR-12: Outreach generation

Platform produces a structured, evidence-backed personalized Outreach Draft in the Campaign language (Spanish for Auda Chile reference). Maps FR-09.

**Consequences (testable):**
- Draft personalization references observable Signals/Evidence; unsupported legal/compliance conclusions prohibited.
- Distinguishes evidence-backed fact vs inference vs recommendation where claims policy applies.
- `[ASSUMPTION: unsupported material claims rate < 2% under human review.]`

### 5.8 CRM Synchronization

**Description:** Commercially useful persistence; independently retryable. See ADR-022.

**Functional Requirements:**

#### FR-13: CRM synchronization independent of Assessment completion

Platform synchronizes Company, people/Contact Candidates, activities, opportunity/assessment state through a CRM adapter. **Failure to synchronize must not invalidate an otherwise completed Assessment.** CRM Sync Status is independent and retryable without re-running research. Maps FR-14 (V0.1 subset).

**Consequences (testable):**
- Assessment may be READY_FOR_REVIEW with CRM_SYNC_FAILED or CRM_SYNC_PENDING.
- Retry sync does not require a new research run.
- Provider replaceable via adapter (vendor in addendum).

### 5.9 Sales Reviewer and Approval (no send)

**Functional Requirements:**

#### FR-14: Sales Reviewer views Assessment

Sales Reviewer can view Company, profile, Opportunity Score, Assessment Confidence, explanations, Signals (typed), Evidence, Contact Candidates, Outreach Draft, Lifecycle State, CRM Sync Status, and useful Execution Trace fields. Realizes UJ-2.

**Consequences (testable):**
- All listed fields available for Assessments in **READY_FOR_REVIEW** and **PARTIAL**, plus review terminals (APPROVED / REJECTED / IRRELEVANT).

#### FR-15: Approval actions without send

Sales Reviewer can edit draft, approve, reject, mark company irrelevant, and re-run Assessment. Approval records the decision; **V0.1 does not send email**. Maps FR-10 (V0.1 subset).

**Consequences (testable):**
- Approval store includes requested action, payload/hash, reviewer, decision, edits, timestamp, policy/campaign version, agent/version, evidence references.
- Material post-approval payload change invalidates prior Approval.
- Approve does not trigger provider send in V0.1.

### 5.10 Traceability, Cost, and Reliability

**Functional Requirements:**

#### FR-16: Execution tracing and AI cost

Platform records Execution Trace for agent runs: agent version, model/provider, prompt/config version, correlation ID, status, estimated AI usage/cost; cost attribution by campaign/company/agent/model.

**Consequences (testable):**
- **100%** of agent executions carry the trace fields above.

#### FR-17: Error/retry handling

Platform applies basic error/retry for recoverable failures without corrupting Company identity or inventing scores; exhausted retries → FAILED (or PARTIAL when partial package is trustworthy).

**Consequences (testable):**
- Failed steps visible in Execution Trace; lifecycle state explicit.
- `[ASSUMPTION: ≥ 95% of Assessments for reachable, valid company websites reach READY_FOR_REVIEW or intentional PARTIAL — not FAILED.]`

#### FR-18: Auditability of consequential actions

Platform records who/what caused each externally consequential action, model/tool use, policy result, Approval, event chain, and outcome.

**Consequences (testable):**
- CRM Sync and future sends attributable via correlation ID.
- **Duplicate external actions: 0** for idempotent externally consequential operations.

### 5.11 Autonomy and Governance (modeled; MANUAL in V0.1)

**Functional Requirements:**

#### FR-19: Autonomy modes and kill switch

Platform supports MANUAL | ASSISTED | AUTONOMOUS, action-specific policies, and emergency **STOP AUTOMATED EXTERNAL ACTIONS**. V0.1 operates in **MANUAL**; autonomous external actions disabled by default. Maps FR-15.

**Consequences (testable):**
- V0.1 Campaign defaults to MANUAL; auto-send disabled.
- Kill-switch testable even if ASSISTED/AUTONOMOUS unused.

#### FR-20: Policy hierarchy and prompt-injection boundary

Most restrictive policy wins across Global → Tenant → Campaign → Action → Execution context. Untrusted external content cannot modify instructions, enable autonomy, select credentials, expand tools, bypass policy, or write externally. Secrets never in prompts/ordinary logs/source control.

**Consequences (testable):**
- Injection-style website content cannot cause an External Action in V0.1.
- Secrets absent from prompt/log test fixtures.

### 5.12 Deferred communication loop

| ID | Capability | Stance |
|---|---|---|
| FR-21 | Send approved email via provider abstraction | **Deferred** — model only; no send |
| FR-22 | Reply ingest/classify/escalate | **Deferred** |
| FR-23 | Durable follow-up execution | **Deferred** — config may exist |
| FR-26 | Large-scale continuous discovery | **Deferred** (see FR-24 for V0.1B basic discovery) |

## 6. Cross-Cutting NFRs

- **Evidence-first explainability** with typed UNKNOWN-capable Signals.
- **Dual scoring dimensions:** Opportunity Score vs Assessment Confidence.
- **Decision reproducibility** (FR-25) in addition to Execution Trace.
- **Idempotent externally consequential actions.**
- **Replaceable providers** behind platform interfaces.
- **Durable Assessment lifecycle state** distinct from CRM Sync Status.
- **Intelligence freshness** timestamps on material twin data.
- **Internationalization-ready** Campaign language (Spanish first for reference).
- **Single-operator simplicity in V0.1**; preserve multi-tenant boundaries without building SaaS now.
- **Conservative rate/cost controls.**

## 7. Constraints and Guardrails

- Human-in-the-loop default; no unrestricted autonomous sales.
- No unsupported legal/compliance conclusions in Outreach Drafts.
- No dependence on unauthorized scraping of restricted platforms.
- No agent→agent direct provider spaghetti with hidden LLM state.
- Vertical slice (V0.1A) before platform abstraction and before V0.1B discovery expansion; harden SDKs after ~**10–20** materially different Chilean Assessments. `[ASSUMPTION: 10–20 is hardening trigger, not contractual SLA.]`

## 8. Non-Goals (Explicit)

- General agent marketplace; visual workflow/agent designer; hundreds of connectors.
- Kubernetes / graph DB / microservice-per-agent / proprietary LLM framework for V0.1.
- Automated legal conclusions; automatic contract negotiation.
- Production-grade multi-tenant SaaS in V0.1.
- Optimizing V0.1 for email/reply benchmarks (no send).
- Campaign Admin UI in V0.1.
- Treating missing evidence as FALSE / negative evidence.
- Collapsing Opportunity Score and Assessment Confidence into one number.

## 9. MVP Scope

### 9.1 V0.1A — Assessment vertical slice (first acceptance gate)

- Campaign YAML for Auda Chile reference.
- CLI + API assess.
- Canonical Company / Digital Twin with freshness fields.
- Website/public-source research; Evidence; typed Signals; CONTACT_RESEARCH → deterministic Opportunity Score + Assessment Confidence; Qualification; personas/contacts where legitimate; Spanish Outreach Draft.
- Assessment lifecycle + partial/failure rules.
- Decision reproducibility metadata; Execution Trace; AI cost; error/retry; versioning.
- CRM Sync **attempted**; retryable; failure does not invalidate Assessment.
- Minimal Sales Reviewer UI after CLI/API works (no send).
- Domain models anticipating email/replies/follow-up/autonomy.

**V0.1A acceptance gate:**

> Given a Chilean company domain and Campaign, the system produces a persisted Assessment that reaches READY_FOR_REVIEW (or an explicit PARTIAL with stated gaps): canonical Company, evidence-backed profile, typed acquisition Signals (UNKNOWN where unsupported), Opportunity Score + explanation, Assessment Confidence, likely personas, Contact Candidates where legitimate, personalized Spanish Outreach Draft, and decision-reproducibility metadata. CRM synchronization is attempted; sync success is expected for the demo path but CRM failure must not require re-research. **No email send.**

### 9.2 V0.1B — Basic automated discovery (gated on V0.1A)

- At least 2–3 authorized Chilean discovery connectors seeding Companies into the Assessment pipeline.
- Same assess pipeline as V0.1A.

### 9.3 Out of Scope for V0.1

- Email send, reply ingestion, automated follow-up execution.
- Autonomous External Actions.
- Large-scale continuous discovery (FR-26).
- Full workflow designer; Campaign Admin UI.
- Production multi-tenancy / external customer onboarding.

## 10. Success Metrics

### Primary (V0.1 engineering/quality)

- **SM-1:** ≥ **95%** of Assessments for reachable, valid company websites reach READY_FOR_REVIEW or intentional PARTIAL (not FAILED). `[ASSUMPTION]` Validates FR-2, FR-17.
- **SM-2:** Evidence coverage **100%** of materially important Observations. Validates FR-7.
- **SM-3:** **100%** of Opportunity Scores identify contributing Signals + Scoring Profile version. Validates FR-9.
- **SM-3b:** **100%** of completed Assessments expose Assessment Confidence alongside Opportunity Score. Validates FR-9b.
- **SM-4:** Traceability **100%** of agent executions. Validates FR-16.
- **SM-4b:** Decision reproducibility metadata present on **100%** of completed Assessments. Validates FR-25.
- **SM-5:** Duplicate externally consequential actions = **0**. Validates FR-18.
- **SM-6:** Unsupported material claims **< 2%** in reviewed Assessments. `[ASSUMPTION]` Validates FR-12.
- **SM-7 (V0.1B):** Discovery connectors seed ≥ N Companies into Assessments without manual domain entry per company. `[ASSUMPTION: N set when connectors chosen.]`

### Secondary (measure before hard business targets)

Cost per researched company; AI cost per company; human review minutes; % qualifying; valid decision-maker/contact rates; draft approval rate; % drafts needing substantial edits; qualified opportunities; cost per qualified opportunity; distribution of Assessment Confidence vs Opportunity Score.

### Deferred (post-email)

Delivery, reply, meeting/demo/proposal conversion, win rate, CAC, revenue/MRR.

### Counter-metrics

- **SM-C1:** Raw Assessments / emails sent — not a substitute for qualified opportunities or evidence quality.
- **SM-C2:** Opportunity Score inflation without calibration.
- **SM-C3:** Collapsing confidence into score to “look decisive.”

## 11. Integration and Dependencies (product-level)

- CRM via adapter (sync required as capability; success not required to complete Assessment).
- AI via gateway abstraction.
- Email via abstraction (**interface only** in V0.1).
- Authorized/public web + V0.1B Chilean discovery sources.
- Local operator environment for CLI-driven development.

Vendors: `addendum.md`.

## 12. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| Hallucinated compliance claims | Evidence-first; UNKNOWN; claims policy; Approval before send |
| Discovery deferred forever | Explicit V0.1B gated on V0.1A |
| V0.1B scope blocks slice | Hard gate: no discovery work until V0.1A acceptance |
| Missing evidence → false negatives | Typed Signals; dual scores; ADR-021 |
| CRM outage causes re-research | ADR-022; independent sync status |
| Premature platform abstraction | Vertical slice first; harden after 10–20 Assessments |
| Restricted-source scraping | Allowlist; ADR-018 |
| Reviewer UI scope creep | UI after CLI/API; minimal field set |

## 13. Open Questions

*Non-blockers for starting architecture on V0.1A unless marked. Owner + revisit condition.*

1. Which 2–3 Chilean sources are terms-cleared for V0.1B connectors? **Owner:** Campaign Owner + Platform Engineer. **Revisit:** before V0.1B epic start (hard gate).
2. Minimal auth model for Sales Reviewer UI in V0.1? **Owner:** Platform Engineer. **Revisit:** before Reviewer UI epic. Default assumption: shared local auth.
3. CRM object/stage mapping for READY_FOR_REVIEW / PARTIAL / APPROVED / REJECTED / IRRELEVANT / sync failure? **Owner:** Platform Engineer + Sales Reviewer. **Revisit:** during architecture CRM adapter design (does not block assess core).
4. Who owns Scoring Profile + confidence calibration after first 10–20 companies? **Owner:** Auda sales leadership. **Revisit:** after V0.1A acceptance telemetry.
5. Retention periods for Evidence raw content vs derived Observations? **Owner:** Platform Engineer + legal advisor. **Revisit:** before production GCP deploy.
6. Exact Assessment Confidence weights/formula within FR-9b bounds? **Owner:** Architecture (proposal) → Campaign Owner (accept). **Revisit:** architecture spike in V0.1A; must land before Scoring Profile freeze.
7. Authoritative Chilean citations for Law 21.719 timing in DOC-006? **Owner:** Campaign Owner. **Revisit:** before external-facing Auda messaging; not a Platform blocker.
8. Contact-level do-not-contact / suppress verbs vs company IRRELEVANT only? **Owner:** Sales Reviewer. **Revisit:** before email send epic (FR-21); model may reserve fields earlier.

## 14. Assumptions Index

- Commercialization is post–V0.1; no external-customer UX in MVP.
- Camila / Rodrigo / Elena are working persona names (roles retained).
- Single-user / shared local auth acceptable for V0.1 Reviewer UI.
- Assessment Confidence is evidence-derived per FR-9b bounds (architecture owns exact weights).
- Auda may set minimum Assessment Confidence for Qualification later; until then display/log only.
- Large-scale continuous discovery deferred past V0.1; basic discovery is V0.1B.
- ≥ 95% reachable-site Assessments reach READY_FOR_REVIEW or intentional PARTIAL.
- Unsupported material claims < 2% under review.
- 10–20 Chilean companies is the SDK/platform hardening trigger.
- Numeric business targets deferred until telemetry exists.
- Auda provisional Opportunity Score threshold 75/100 remains a configurable hypothesis.
- V0.1B connector count target “2–3” pending source clearance (Open Question 1).
