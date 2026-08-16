# DOC-010 - Implementation and Validation Roadmap

> **Phase order superseded.** Canonical: Epic 1 local platform (no bundled Twenty) → Epic 2 V0.1A `assess_company` (contacts before score; no send) → Epic 3 Reviewer → Epic 4 V0.1B discovery (hard gate). Email send is **after** V0.1, not before discovery. See `docs/SOURCE-OF-TRUTH.md` and `epics.md`.

## Phase 0 - Repository and local platform

Deliver: - create separate Git monorepo - Cursor CLI workflow - Python
project structure - Docker Compose - PostgreSQL - Twenty CRM -
configuration/secrets pattern - CI baseline - docs/ADR directories

Exit: developer can start entire local stack reproducibly.

## Phase 1 - One-company intelligence vertical slice

Deliver: - canonical Company/Evidence/Observation/Signal/Score models -
website fetch/research tooling - WebsiteResearchAgent - deterministic
scoring service - Auda Chile score profile - CRM company
synchronization - CLI/API command: assess company domain

Exit: one Chilean domain produces evidence-backed Auda opportunity
assessment and CRM record.

## Phase 2 - Contact and outreach preparation

Deliver: - persona model - ContactResearchAgent - contact
provenance/verification - OutreachAgent - approval queue - Spanish
messaging policy

Exit: qualified company produces reviewable contact + personalized
draft.

## Phase 3 - Email integration

Deliver: - Gmail EmailProvider - OAuth/credential handling - send
approval workflow - message/thread persistence - reply ingestion -
suppression - ReplyClassificationAgent

Exit: reviewer can approve a draft, send it, receive reply state, and
see CRM updated.

## Phase 4 - Durable follow-up

Deliver: - persisted workflow state - scheduled waits - follow-up
generation - cancellation on reply - retry/dead-letter -
correlation/replay

Exit: approved campaign can run multi-day follow-up safely without a
continuously running process.

## Phase 5 - Automated discovery

Deliver: - 2-3 verified Chilean discovery connectors - identity
resolution/deduplication - scheduled discovery - batch ranking

Exit: platform continuously creates a ranked Auda prospect queue.

## Phase 6 - Assisted autonomy

Deliver: - global/campaign/action autonomy switches - confidence/risk
thresholds - rate limits - kill switch - policy dashboard - audit
reports

Exit: selected low-risk actions can execute automatically while external
communication remains controllable.

## Phase 7 - Calibration and productization

Deliver: - conversion outcome capture - scoring calibration - cost
dashboards - connector SDK hardening - agent SDK hardening -
multi-tenant boundaries - packaging assessment

Exit: evidence exists to decide whether to commercialize the acquisition
platform independently.

## Recommended first coding task

Implement `assess_company(domain, campaign)` end to end before building
automated discovery.
