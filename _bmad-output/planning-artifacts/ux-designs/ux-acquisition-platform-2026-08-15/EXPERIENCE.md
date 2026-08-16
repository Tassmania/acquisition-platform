---
name: acquisition-platform Reviewer
status: final
sources:
  - {planning_artifacts}/prds/prd-acquisition-platform-2026-08-15/prd.md
  - {planning_artifacts}/prds/prd-acquisition-platform-2026-08-15/addendum.md
  - {planning_artifacts}/architecture/architecture-acquisition-platform-2026-08-15/ARCHITECTURE-SPINE.md
  - {planning_artifacts}/architecture/architecture-acquisition-platform-2026-08-15/.memlog.md
updated: 2026-08-15
---

# acquisition-platform — Experience Spine

V0.1 Minimal Sales Reviewer UI. Peer to `DESIGN.md` (visual identity). Token references use `{path.to.token}`. Spines win on conflict with any mock.

## Foundation

Desktop-first web in `apps/reviewer-web/`. Single operator, single logical tenant. `[ASSUMPTION]` No login screen — shared local / single-user auth (PRD OQ2 default; architecture: “single-operator local auth sufficient until Reviewer UI epic”). Reviewer identity on Approval is the local operator string from workstation config.

No named UI kit. `DESIGN.md` is the visual contract. CLI and Control API are out of UX scope. **Campaign Admin is not a surface.** Email send is not a control.

Chrome language: English. Outreach Draft body: Campaign language (Spanish for `auda-chile-21719`).

## Information Architecture

| Surface | Reached from | Purpose |
|---|---|---|
| Review Queue | App open | Work READY_FOR_REVIEW and PARTIAL Assessments. Default filter **Reviewable**. Filter **Decided** shows APPROVED / REJECTED / IRRELEVANT. |
| Assessment Detail | QueueRow | Inspect Company, dual scores, Signals, Evidence, contacts, draft; decide. |
| ConfirmDialog | ActionBar | Confirm Reject, Mark company irrelevant, or Re-run Assessment. |

No other routes. EvidenceChain, OutreachDraftEditor, ExecutionTrace, and ActionBar live on Assessment Detail. Failed, cancelled, and in-progress Assessments are not in Reviewable.

→ Composition reference: `mockups/review-queue.html`, `mockups/assessment-detail.html`. Spine wins on conflict.

## Voice and Tone

Microcopy. Brand posture lives in `DESIGN.md`.

| Do | Don't |
|---|---|
| “Review queue” | “Your prospects await!” |
| “Needs more research” (UJ-2 edge) | “Low score” when Assessment Confidence is the weak dimension |
| “Approve records the decision. Email is not sent.” | “Approve & send” |
| “PARTIAL — useful intelligence, material gaps.” | “Incomplete / error” |
| “UNKNOWN — no evidence, not false.” | “Missing = no” |
| “CRM sync failed. Assessment is still reviewable.” | “Assessment failed” because CRM_SYNC_FAILED |
| “Retry CRM sync” | “Re-run assessment to fix CRM” |
| Signal enums as stored: TRUE, FALSE, UNKNOWN, LIKELY, UNLIKELY | Yes/No, “N/A”, red X for UNKNOWN |
| Lifecycle and CRM enums as stored | Friendly synonyms that hide the state machine |

## Review Semantics

Load-bearing rules the UI must not invert.

| Rule | UI consequence |
|---|---|
| Opportunity Score ≠ Assessment Confidence (FR-9, FR-9b, AD-5) | DualScorePair always shows both. High Opportunity Score + low Assessment Confidence → AssessmentAlert “needs more research,” not automatic pursuit. |
| UNKNOWN ≠ FALSE (FR-8, AD-5) | SignalRow treats UNKNOWN as absence, never as negative evidence. |
| PARTIAL is reviewable (PRD §5.2, AD-3) | Same queue as READY_FOR_REVIEW. Review terminals may be applied from PARTIAL. |
| FAILED is not a scored package | Not in Reviewable. No fake scores. |
| Lifecycle ⊥ CRM Sync Status (FR-13, AD-4) | StatusPair is two badges. CRM_SYNC_FAILED does not restyle the Assessment as FAILED. |
| Approval does not send (FR-15, AD-11) | No Send control. Approve copy states the decision is recorded only. |
| Material post-approval payload change invalidates Approval (FR-15, AD-13) | Editing a draft after APPROVED returns lifecycle to READY_FOR_REVIEW and shows AssessmentAlert that the prior Approval is invalid. |
| CRM sync does not require Approval (AD-13) | CRM may be PENDING/SUCCEEDED/FAILED while still reviewable. |
| Retry CRM ≠ re-run research (FR-13, AD-9) | Retry CRM sync is a separate control, visible only when CRM_SYNC_FAILED. |
| Qualification is not a third score | Shown inside ExecutionTrace only. `[ASSUMPTION]` If Campaign `minimum_assessment_confidence` is unset, confidence is display/log only (AD-5). |
| Autonomy Mode = MANUAL | No auto-approve, no auto-send. |

`[ASSUMPTION]` AssessmentAlert “needs more research” fires when Opportunity Score ≥ Campaign `qualification_threshold` and Assessment Confidence < Campaign `minimum_assessment_confidence`, or < 70 if that minimum is unset.

## Component Patterns

Behavioral. Visual specs live in `DESIGN.md.Components`.

| Component | Use | Behavioral rules |
|---|---|---|
| AppShell | All surfaces | Header shows “Reviewer”, read-only Campaign id, local operator. No Campaign Admin link. No Send. |
| QueueRow | Review Queue | Click / Enter opens Assessment Detail. Shows Company, DualScorePair (compact), StatusPair, and either a PARTIAL gap one-liner or the first draft line. |
| DualScorePair | Queue (compact), Detail (full) | Always both numbers. Compact hides ScoreExplanation. Full shows ScoreExplanation (contributing Signals + Scoring Profile version). Clicking a contributing Signal scrolls to that SignalRow. |
| ScoreExplanation | Assessment Detail under DualScorePair | Lists contributing Signals. Does not re-rank or hide UNKNOWN contributors. |
| SignalRow | Assessment Detail | Shows typed value + optional `signal_confidence`. Click expands EvidenceChain for that Signal. UNKNOWN copy: “no evidence, not false.” |
| EvidenceChain | Assessment Detail | Navigation Score → Signal → Observation → Evidence → Source (FR-7). Source opens in a new browser tab. Shows `observed_at` / `last_verified_at`; stale vs Campaign `stale_after` is marked, not deleted. |
| CompanyProfile | Assessment Detail | Company identity + FR-6 profile facts present on the Assessment. Facts shown here are materially important Observations (FR-7) and must be expandable to Evidence. |
| ContactCandidateRow | Assessment Detail | Persona and/or named person, `source`, `verification_state`. Empty named-person is valid; Outreach Draft may stay persona-level. No contact-level suppress verb in V0.1 (PRD OQ8). |
| OutreachDraftEditor | Assessment Detail | Always editable on READY_FOR_REVIEW, PARTIAL, and after invalidation. Header: “Outreach Draft” + “Not sent.” Dirty state enables Approve against the edited payload. Claims that look like legal/compliance conclusions are the reviewer’s problem to edit — UI does not auto-rewrite. |
| StatusPair | Queue + Detail | Two independent badges: `lifecycle_state` and `crm_sync_status`. Enum strings as stored. |
| ActionBar | Assessment Detail | Visible actions: Edit draft (focuses editor), Approve, Reject, Mark company irrelevant, Re-run Assessment. Secondary: Retry CRM sync iff CRM_SYNC_FAILED. Hidden: Send. Disabled while lifecycle is in-progress after re-run. Approve disabled when draft is empty. |
| ConfirmDialog | Overlay | Required for Reject, Mark company irrelevant, Re-run Assessment. One level deep. Esc / Cancel dismisses. Approve skips confirm. |
| AssessmentAlert | Assessment Detail | “Needs more research” when dual-score rule fires. PARTIAL lists explicit gaps. Invalidated Approval states the prior decision is no longer valid. |
| ExecutionTrace | Assessment Detail | Collapsed. Useful fields (FR-16): agent version, model/provider, prompt/config version, correlation ID, status, estimated AI usage/cost. Also Campaign id/version, Scoring Profile version, `confidence_formula_version`, Qualification. Failed steps listed when present (FR-17). Not a raw event dump. |

## State Patterns

| State | Surface | Treatment |
|---|---|---|
| Cold load | Review Queue | Skeleton QueueRows (6) matching expected layout. |
| Empty Reviewable | Review Queue | “No Assessments ready for review.” No CTA to Campaign Admin. `[ASSUMPTION]` Optional one-line: assessments are created from CLI/API. |
| Empty Decided | Review Queue | “No decided Assessments.” |
| Queue populated | Review Queue | Reviewable = READY_FOR_REVIEW + PARTIAL only. PARTIAL rows show AssessmentAlert-colored StatusPair + gap one-liner. |
| High OS + low AC | Queue + Detail | DualScorePair unchanged (ink numerals). Detail shows AssessmentAlert “Needs more research.” Queue does not auto-sort these to the top unless Rodrigo sorts by Assessment Confidence. `[ASSUMPTION]` Default sort: newest ready first. |
| PARTIAL | Detail | AssessmentAlert lists explicit gaps. ActionBar still offers Approve / Reject / Irrelevant / Re-run. |
| READY_FOR_REVIEW | Detail | Full package. ActionBar enabled. |
| APPROVED / REJECTED / IRRELEVANT | Detail via Decided | ActionBar: Re-run available; Approve/Reject/Irrelevant disabled unless a material edit invalidates Approval. Banner states the recorded decision. |
| Approval invalidated | Detail | Lifecycle returns to READY_FOR_REVIEW. AssessmentAlert: prior Approval invalid. ActionBar re-enables. |
| Re-run in progress | Detail | Lifecycle shows RESEARCHING (or later in-progress state). ActionBar disabled except a link back to Review Queue. No fabricated scores. |
| CRM_SYNC_PENDING | Queue + Detail | StatusPair CRM badge pending. Review proceeds. |
| CRM_SYNC_FAILED | Detail | StatusPair warning treatment. AssessmentAlert: “CRM sync failed. Assessment is still reviewable.” Retry CRM sync visible. Re-run Assessment is not implied. |
| CRM_SYNC_SUCCEEDED | Queue + Detail | Success badge only. |
| No Contact Candidates | Detail | “No named Contact Candidates. Draft may be persona-level.” Not an error. |
| Empty / persona draft | OutreachDraftEditor | Editor still required for Approve. Placeholder: “Persona-level draft — edit before approve.” |
| Draft dirty | ActionBar | Approve uses current editor payload. |
| Source link failed | EvidenceChain | Stay on Detail. Meta: “Source could not be opened.” Evidence text remains. |
| Control API unreachable | Both | Banner: “Cannot reach the API.” Queue shows last known rows if cached; otherwise empty + retry. No invented Assessments. |
| FAILED Assessment | — | Not shown in Reviewable. `[ASSUMPTION]` Not in Decided. No V0.1 Failed inbox. |

## Interaction Primitives

- Click / Enter on QueueRow → Assessment Detail.
- `j` / `k` move selection in Review Queue. `[ASSUMPTION]` Keyboard convenience for a single operator; mouse is sufficient.
- `/` focuses queue filter (Reviewable / Decided).
- `e` focuses OutreachDraftEditor.
- `Esc` closes ConfirmDialog; from Detail with no dialog, returns to Review Queue.
- ActionBar buttons are always visible at ≥1280px (sticky). No hover-only actions.
- EvidenceChain expand/collapse per Signal; do not open a second route.
- ConfirmDialog stacks one level deep, never two.
- **Banned:** Send / share-to-email, Campaign Admin entry points, drag-and-drop ranking, infinite scroll (page the queue), collapsing DualScorePair, treating UNKNOWN as a toggleable FALSE, contact-level do-not-contact (OQ8 deferred).

## Accessibility Floor

Behavioral. Contrast lives in `DESIGN.md`.

- WCAG 2.2 AA on the desktop web surface. Load-bearing pairs: `{colors.ink-primary}` on `{colors.surface-raised}`; `{colors.action-foreground}` on `{colors.action}`; `{colors.warning-foreground}` on `{colors.warning-muted}`; `{colors.unknown}` on `{colors.unknown-muted}` must remain distinguishable from `{colors.false}` on `{colors.false-muted}` by text, not color alone (enum string is required).
- QueueRow and ActionBar controls are named buttons/links, not clickable divs. DualScorePair announces “Opportunity Score {n}. Assessment Confidence {n}.”
- StatusPair announces both dimensions: “Lifecycle {state}. CRM sync {status}.”
- SignalRow announces “{name}, {enum}, {confidence if present}.”
- ConfirmDialog uses `role="dialog"` and returns focus to the invoking ActionBar control.
- Focus ring `{colors.focus-ring}` visible on all interactive elements. Tab order: header → filter → queue/detail content → ActionBar.
- Reduce Motion: skip expand animations; EvidenceChain and ExecutionTrace toggle instantly.
- Target size ≥ 24px on dense rows; ActionBar buttons ≥ 32px.

## Responsive & Platform

| Breakpoint | Behavior |
|---|---|
| ≥1280px | Assessment Detail 2-column; ActionBar sticky at bottom of the right column. |
| 768–1279px | Columns stack. ActionBar sticky to the viewport bottom. DualScorePair stays side-by-side. |
| <768px | Usable but not a design target. ActionBar stacks buttons. No separate mobile app. |

Workstation browser is the product. No offline-first: Control API unreachable uses the banner in State Patterns.

## Inspiration & Anti-patterns

- **Lifted from code-review tools (GitHub PR, Linear issue):** a queue of inspectable units, a sticky decision bar, evidence that is a few clicks deep — not a dashboard of vanity charts.
- **Lifted from underwriting / case-review UIs:** two independent scores on one case; a gap list that does not block reading the rest of the file.
- **Rejected — marketing site / hero product UI:** this is an internal tool.
- **Rejected — Campaign Admin:** Elena configures YAML; no settings IA in V0.1 (addendum §9).
- **Rejected — Send / outreach sequencer:** FR-21 deferred; UJ-2 climax is “no email sent.”
- **Rejected — single composite score:** collapsing Opportunity Score and Assessment Confidence (PRD §8, SM-C3).
- **Rejected — UNKNOWN as FALSE:** red X, “does not have X,” or auto-fail chips.
- **Rejected — CRM failure as Assessment failure:** one red banner that blocks review.

## Key Flows

### Flow 1 — UJ-2. Rodrigo reviews and approves (no send)

1. Rodrigo opens Reviewer on the workstation. AppShell shows Campaign `auda-chile-21719` and the local operator string.
2. Review Queue lists Reviewable Assessments (READY_FOR_REVIEW and PARTIAL).
3. He opens Comercial Andina SpA. CompanyProfile, DualScorePair, Signals, EvidenceChain, Contact Candidates, and Outreach Draft are visible.
4. He reads Opportunity Score 82 and Assessment Confidence 84 with ScoreExplanation. Typed Signals include a TRUE data-intensity Signal backed by Evidence.
5. He edits two sentences in the Spanish OutreachDraftEditor.
6. He presses Approve. No ConfirmDialog. No email is sent.
7. **Climax:** Approval is recorded against the exact edited draft payload. Lifecycle becomes APPROVED. CRM Sync Status updates when available. The item leaves Reviewable and appears under Decided.

Failure: API write fails → toast/banner “Could not record Approval.” Editor contents retained; Approve retries. Still no send.

### Flow 2 — High Opportunity Score, low Assessment Confidence (UJ-2 edge)

1. Rodrigo opens an Assessment: Opportunity Score 88, Assessment Confidence 61 (FR-9b example).
2. DualScorePair shows both numbers in ink. AssessmentAlert: “Needs more research.”
3. SignalRows show several UNKNOWN values — not FALSE.
4. He expands EvidenceChain; coverage is thin; `observed_at` on a material Observation is stale.
5. He does **not** Approve. He presses Re-run Assessment, confirms in ConfirmDialog.
6. **Climax:** He treats the case as research-needed, not automatic pursuit. Detail switches to re-run in progress; ActionBar disables. Queue no longer shows a scored package for this run until READY_FOR_REVIEW or PARTIAL returns.

Failure: Re-run enqueue fails → stay on Detail with the existing package; banner “Could not re-run.” Scores unchanged.

### Flow 3 — PARTIAL: pursue / enrich / discard

1. Rodrigo sees a PARTIAL row in Reviewable — same queue as READY_FOR_REVIEW.
2. Detail AssessmentAlert lists gaps (e.g. website unreachable; privacy Signal UNKNOWN; no named Contact Candidate).
3. Opportunity Score may be present with explicit gaps; Assessment Confidence is typically depressed.
4. He chooses among: Approve (pursue with known gaps), Re-run Assessment (enrich), or Mark company irrelevant / Reject (discard).
5. **Climax:** A human decision is recorded from PARTIAL. The UI does not invent FALSE Signals to “complete” the file.

Failure: He almost Re-runs because CRM_SYNC_FAILED. StatusPair and AssessmentAlert state CRM is independent; Retry CRM sync is the correct control.

### Flow 4 — CRM failed, intelligence still reviewable

1. Assessment is READY_FOR_REVIEW with CRM_SYNC_FAILED.
2. Rodrigo reviews and Approves. Approval succeeds.
3. He presses Retry CRM sync.
4. **Climax:** CRM retry does not re-run research. Lifecycle stays APPROVED (or READY_FOR_REVIEW if he retries before deciding). CRM badge moves to PENDING then SUCCEEDED or stays FAILED.

Failure: Retry fails again → CRM_SYNC_FAILED remains; Assessment stays reviewable/decided.

### Flow 5 — Approval invalidated by a later edit (FR-15 / AD-13)

1. Rodrigo opens a Decided Assessment in APPROVED.
2. He edits the Outreach Draft (material payload change).
3. **Climax:** Prior Approval is invalid (`valid=false`). Lifecycle returns to READY_FOR_REVIEW. AssessmentAlert says the prior Approval is no longer valid. Approve is available again. Still no send.
