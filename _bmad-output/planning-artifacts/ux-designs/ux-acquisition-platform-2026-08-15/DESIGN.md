---
name: acquisition-platform Reviewer
description: Visual identity for the V0.1 Minimal Sales Reviewer UI — an internal, dense review tool. Not a marketing site. Not Campaign Admin.
status: final
updated: 2026-08-15
colors:
  surface-base: '#F4F5F7'
  surface-raised: '#FFFFFF'
  surface-sunken: '#ECEEF1'
  ink-primary: '#1B1F24'
  ink-secondary: '#5C6570'
  ink-disabled: '#8B939C'
  border: '#D8DDE3'
  action: '#1F4B8F'
  action-foreground: '#FFFFFF'
  action-muted: '#E8EEF7'
  danger: '#B42318'
  danger-foreground: '#FFFFFF'
  danger-muted: '#FEE4E2'
  warning: '#B54708'
  warning-foreground: '#7A2E05'
  warning-muted: '#FFF4E5'
  success: '#027A48'
  success-muted: '#E6F4EE'
  unknown: '#5C6570'
  unknown-muted: '#F3F4F6'
  false: '#7A271A'
  false-muted: '#FEE4E2'
  likely: '#175CD3'
  likely-muted: '#E0EFFF'
  focus-ring: '#1F4B8F'
typography:
  title:
    fontFamily: 'ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif'
    fontSize: 20px
    fontWeight: '600'
    lineHeight: '1.3'
    letterSpacing: -0.01em
  body:
    fontFamily: 'ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif'
    fontSize: 14px
    fontWeight: '400'
    lineHeight: '1.45'
  label:
    fontFamily: 'ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif'
    fontSize: 12px
    fontWeight: '600'
    lineHeight: '1.3'
    letterSpacing: 0.02em
  meta:
    fontFamily: 'ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif'
    fontSize: 12px
    fontWeight: '400'
    lineHeight: '1.4'
  mono:
    fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace'
    fontSize: 13px
    fontWeight: '500'
    lineHeight: '1.35'
rounded:
  sm: 4px
  md: 6px
  lg: 8px
  full: 9999px
spacing:
  '1': 4px
  '2': 8px
  '3': 12px
  '4': 16px
  '5': 24px
  '6': 32px
  gutter: 24px
  page-margin: 24px
  score-gap: 16px
components:
  AppShell:
    background: '{colors.surface-base}'
    foreground: '{colors.ink-primary}'
    header-height: 48px
  QueueRow:
    background: '{colors.surface-raised}'
    border: '{colors.border}'
    radius: '{rounded.md}'
  DualScorePair:
    numeral: '{typography.mono}'
    label: '{typography.label}'
    gap: '{spacing.score-gap}'
  ScoreExplanation:
    body: '{typography.body}'
    meta: '{typography.meta}'
  SignalRow:
    radius: '{rounded.sm}'
  EvidenceChain:
    background: '{colors.surface-raised}'
    border: '{colors.border}'
  CompanyProfile:
    background: '{colors.surface-raised}'
    title: '{typography.title}'
  ContactCandidateRow:
    background: '{colors.surface-raised}'
    meta: '{typography.meta}'
  OutreachDraftEditor:
    background: '{colors.surface-raised}'
    radius: '{rounded.md}'
    border: '{colors.border}'
  StatusPair:
    radius: '{rounded.full}'
    label: '{typography.label}'
  ActionBar:
    background: '{colors.surface-raised}'
    border: '{colors.border}'
  ConfirmDialog:
    background: '{colors.surface-raised}'
    radius: '{rounded.lg}'
  AssessmentAlert:
    radius: '{rounded.md}'
  ExecutionTrace:
    background: '{colors.surface-sunken}'
    meta: '{typography.meta}'
    mono: '{typography.mono}'
---

## Brand & Style

This is the **Minimal Sales Reviewer UI** for the Auda AI Customer Acquisition Platform — an internal workstation tool Rodrigo uses to decide whether a Company is worth pursuing. It is not a product brand, not a marketing site, and not Campaign Admin.

The posture is **inspectable operations**: dense, calm, high-contrast chrome that makes *why* visible (evidence → signals → scores → draft). Visual personality is deliberately thin. Hierarchy comes from layout and type, not decoration.

`[ASSUMPTION]` No named component library is required. Tokens are complete enough to implement in `apps/reviewer-web/` with system fonts. A later shadcn/Tailwind build may map these tokens; it must not invent a second visual language.

## Colors

Neutral canvas. One action blue. Semantic colors are reserved for **state that must not be confused**.

- **Surface Base (`{colors.surface-base}`)** — app canvas behind the queue and detail.
- **Surface Raised (`{colors.surface-raised}`)** — queue rows, detail panels, dialogs.
- **Ink Primary / Secondary (`{colors.ink-primary}`, `{colors.ink-secondary}`)** — body and meta. Scores use ink, not semantic color, so a high Opportunity Score cannot read as “go.”
- **Action (`{colors.action}`)** — Approve and text links only. Contrast vs `{colors.action-foreground}` ≥ 4.5:1.
- **Danger (`{colors.danger}`)** — Reject and Mark company irrelevant. Never used for UNKNOWN Signals or CRM failure-as-intelligence-failure.
- **Warning (`{colors.warning}`)** — PARTIAL, AssessmentAlert (“needs more research”), stale `observed_at`. Contrast of `{colors.warning-foreground}` on `{colors.warning-muted}` ≥ 4.5:1.
- **Success (`{colors.success}`)** — READY_FOR_REVIEW and CRM_SYNC_SUCCEEDED badges only. Not a score color.
- **Unknown (`{colors.unknown}`)** — Signal value UNKNOWN. Must stay muted gray. **Must not** use `{colors.danger}` or `{colors.false}`.
- **False (`{colors.false}`)** — Signal value FALSE only. Distinct from UNKNOWN.
- **Likely (`{colors.likely}`)** — Signal value LIKELY. UNLIKELY uses `{colors.warning}` (uncertain, not negative evidence).

Avoid: gradients, brand illustrations, coloring Opportunity Score green/red, treating CRM_SYNC_FAILED as Assessment FAILED.

## Typography

System UI stack on every role. No display serif.

| Role | Use |
|---|---|
| `{typography.title}` | Company name on Assessment Detail; page title “Review queue” |
| `{typography.body}` | Profile facts, Signal names, draft body, explanations |
| `{typography.label}` | Field labels, badge text, DualScorePair captions |
| `{typography.meta}` | Domain, timestamps, verification_state, CRM hint |
| `{typography.mono}` | Opportunity Score, Assessment Confidence, correlation ID, versions |

Draft body (Spanish for Campaign `auda-chile-21719`) stays `{typography.body}` — do not switch typeface for language.

## Layout & Spacing

4 / 8 / 12 / 16 / 24 / 32 scale. `{spacing.gutter}` between major panels. `{spacing.page-margin}` at the viewport edge.

Desktop-first. Max content width 1280px, centered. Review Queue is a single reading column. Assessment Detail is a **2-column** layout on ≥1280px: left = Company + scores + Signals + Evidence; right = contacts + Outreach Draft + ActionBar. Below 1280px, columns stack (draft and ActionBar remain last so decisions stay reachable).

→ Composition reference: `mockups/review-queue.html`, `mockups/assessment-detail.html`. Spine wins on conflict.

`{spacing.score-gap}` is the only required gap inside DualScorePair — the two scores sit as siblings, never nested.

## Elevation & Depth

No drop shadows as hierarchy. Raised surfaces use `{colors.surface-raised}` on `{colors.surface-base}` plus a 1px `{colors.border}`. ConfirmDialog may use a 40% ink scrim; the dialog itself is a bordered raised surface, not a floating card with glow.

## Shapes

`{rounded.sm}` inputs and Signal value chips. `{rounded.md}` rows, panels, editor. `{rounded.lg}` ConfirmDialog. `{rounded.full}` StatusPair badges only. No decorative pills on scores.

## Components

- **AppShell** — 48px header: product name “Reviewer”, Campaign id (read-only), local operator string. No nav to Campaign Admin. No Send. Background `{colors.surface-base}`.
- **QueueRow** — One Assessment. Company name `{typography.body}` semibold, domain `{typography.meta}`, DualScorePair compact, StatusPair, one-line gap or draft excerpt. Entire row is the hit target.
- **DualScorePair** — Two equal columns: **Opportunity Score** and **Assessment Confidence**. Numerals in `{typography.mono}` + `{colors.ink-primary}`. Labels in `{typography.label}` + `{colors.ink-secondary}`. Optional muted track uses `{colors.surface-sunken}` fill only — **no semantic bar color**. Always render both; never collapse.
- **ScoreExplanation** — Contributing Signals + Scoring Profile version under DualScorePair. Body `{typography.body}`; version `{typography.mono}`.
- **SignalRow** — Name, typed value chip, optional `signal_confidence`. Value chip colors: TRUE → `{colors.success}` on `{colors.success-muted}`; FALSE → `{colors.false}` on `{colors.false-muted}`; UNKNOWN → `{colors.unknown}` on `{colors.unknown-muted}`; LIKELY → `{colors.likely}` on `{colors.likely-muted}`; UNLIKELY → `{colors.warning-foreground}` on `{colors.warning-muted}`. Chip text is the enum string.
- **EvidenceChain** — Nested list Score → Signal → Observation → Evidence → Source. Source is a text link (`{colors.action}`). Timestamps `{typography.meta}`. Stale items (past Campaign `stale_after`) get a `{colors.warning-muted}` marker, not a red badge.
- **CompanyProfile** — Company name as `{typography.title}`; domain and identifiers in `{typography.meta}`; decision-relevant facts as `{typography.body}` definition list (business model, geography, technologies, and other FR-6 facts present on the Assessment).
- **ContactCandidateRow** — Persona and/or name, `source`, `verification_state` in `{typography.meta}`. Missing named person is an empty name + persona — not an error color.
- **OutreachDraftEditor** — Bordered textarea, `{colors.surface-raised}`, Campaign-language body. Header label “Outreach Draft” + “Not sent”. No send icon.
- **StatusPair** — Two badges: Assessment Lifecycle State and CRM Sync Status. Lifecycle: READY_FOR_REVIEW → `{colors.success-muted}`; PARTIAL → `{colors.warning-muted}`; APPROVED → `{colors.action-muted}`; REJECTED / IRRELEVANT → `{colors.surface-sunken}`; in-progress (post re-run) → `{colors.surface-sunken}`. CRM: CRM_SYNC_SUCCEEDED → `{colors.success-muted}`; CRM_SYNC_PENDING → `{colors.surface-sunken}`; CRM_SYNC_FAILED → `{colors.warning-muted}` (warning, not danger — intelligence is still reviewable).
- **ActionBar** — Sticky footer of Assessment Detail. Primary: Approve (`{colors.action}` fill). Secondary outline: Reject, Mark company irrelevant (`{colors.danger}` text, not fill unless ConfirmDialog). Tertiary: Re-run Assessment, Edit draft (if editor collapsed). On CRM_SYNC_FAILED only: Retry CRM sync (outline, `{colors.ink-primary}`). **No Send control exists.**
- **ConfirmDialog** — Title + one consequence sentence + confirm/cancel. Reject / Irrelevant / Re-run require this. Approve does not (MANUAL, no send).
- **AssessmentAlert** — Full-width callout. “Needs more research” uses `{colors.warning-muted}`. PARTIAL gap list uses the same surface. Never uses `{colors.danger}`.
- **ExecutionTrace** — Collapsed by default. Useful fields only: agent version, model/provider, prompt/config version, correlation ID, status, estimated AI usage/cost, plus Campaign id/version, Scoring Profile version, `confidence_formula_version`, Qualification (metadata). `{typography.mono}` for IDs and versions.

## Do's and Don'ts

| Do | Don't |
|---|---|
| Always pair Opportunity Score with Assessment Confidence in DualScorePair | Collapse the two scores, or color a high Opportunity Score as “qualified” |
| Render UNKNOWN as muted gray | Style UNKNOWN like FALSE or use a red X |
| Show PARTIAL in the same queue as READY_FOR_REVIEW | Hide PARTIAL, or style it as FAILED |
| Keep CRM Sync Status visually orthogonal to Lifecycle State | Turn the whole Assessment red when CRM_SYNC_FAILED |
| Label Approve as recording a decision | Add a Send button, paper-plane icon, or “send email” copy |
| Use system UI type and dense spacing | Invent a marketing brand, hero illustration, or Campaign Admin chrome |
